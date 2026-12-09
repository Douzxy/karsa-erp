#!/usr/bin/env bash
set -euo pipefail

DB_NAME="${1:-karsa_prod}"
BACKUP_ROOT="${2:-./backups}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="${BACKUP_ROOT}/${DB_NAME}_${TIMESTAMP}"

mkdir -p "${OUT_DIR}"

echo "[1/3] Dumping PostgreSQL database '${DB_NAME}'..."
docker compose exec -T db pg_dump -U "${POSTGRES_USER:-karsa}" -Fc "${DB_NAME}" > "${OUT_DIR}/db.dump"

echo "[2/3] Archiving Odoo filestore for '${DB_NAME}' (if present)..."
if docker compose exec -T odoo test -d "/var/lib/odoo/filestore/${DB_NAME}"; then
    docker compose exec -T odoo tar -czf - -C /var/lib/odoo/filestore "${DB_NAME}" > "${OUT_DIR}/filestore.tar.gz"
else
    echo "      No filestore directory yet; skipping filestore archive."
fi

echo "[3/3] Generating SHA256SUMS..."
(cd "${OUT_DIR}" && sha256sum * > SHA256SUMS)

echo "Backup completed: ${OUT_DIR}"
