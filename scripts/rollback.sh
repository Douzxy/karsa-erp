#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
    echo "Usage: $0 <backup_dir> [db_name]"
    exit 1
fi

BACKUP_DIR="$1"
DB_NAME="${2:-karsa_prod}"
DB_USER="${POSTGRES_USER:-karsa}"

if [ ! -f "${BACKUP_DIR}/db.dump" ]; then
    echo "Error: ${BACKUP_DIR}/db.dump not found."
    exit 1
fi

if [ -f "${BACKUP_DIR}/SHA256SUMS" ]; then
    echo "[1/5] Verifying backup checksums..."
    (cd "${BACKUP_DIR}" && sha256sum -c SHA256SUMS)
fi

echo "[2/5] Stopping Odoo container for safe rollback..."
docker compose stop odoo

echo "[3/5] Recreating database '${DB_NAME}'..."
docker compose exec -T db psql -U "${DB_USER}" -d postgres -c \
    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${DB_NAME}' AND pid <> pg_backend_pid();" >/dev/null
docker compose exec -T db dropdb -U "${DB_USER}" --if-exists "${DB_NAME}"
docker compose exec -T db createdb -U "${DB_USER}" "${DB_NAME}"

echo "[4/5] Restoring PostgreSQL dump & filestore..."
docker compose exec -T db pg_restore -U "${DB_USER}" -d "${DB_NAME}" --no-owner --role="${DB_USER}" < "${BACKUP_DIR}/db.dump"

if [ -f "${BACKUP_DIR}/filestore.tar.gz" ]; then
    docker compose run --rm --no-deps -T odoo bash -c \
        "rm -rf /var/lib/odoo/filestore/${DB_NAME} && mkdir -p /var/lib/odoo/filestore && tar -xzf - -C /var/lib/odoo/filestore" \
        < "${BACKUP_DIR}/filestore.tar.gz"
fi

echo "[5/5] Starting Odoo container..."
docker compose up -d odoo

echo "Rollback of '${DB_NAME}' from '${BACKUP_DIR}' completed."
