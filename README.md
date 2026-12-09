<p align="center">
  <img src="./branding/karsa-logo-horizontal.svg" alt="Karsa ERP" width="380"/>
</p>

<h1 align="center">Karsa ERP — Omnichannel FMCG &amp; Distribution ERP</h1>

<p align="center">
  <a href="https://github.com/Douzxy/karsa-erp/actions/workflows/ci.yml">
    <img src="https://github.com/Douzxy/karsa-erp/actions/workflows/ci.yml/badge.svg" alt="Karsa ERP CI"/>
  </a>
</p>

<p align="center">
  Production-grade ERP platform built on <strong>Odoo 18 Community</strong>, <strong>OWL 2</strong>, <strong>Python</strong>, and <strong>PostgreSQL 16</strong> for Indonesian FMCG &amp; multi-channel distribution (<strong>PT Karsa Niaga Nusantara</strong>).
</p>

> **Local Environment &amp; Credentials**
> - **Web ERP Console:** `http://localhost:8069` (redirects directly to Karsa ERP login &amp; opens the OWL Executive Dashboard)
> - **REST API &amp; Webhooks:** `http://localhost:8069/api/v1/karsa/...`
> - **Admin Login:** `admin` / `admin` · **Database:** `karsa_prod`
> - **Live Public Demo:** Instant HTTPS via included Cloudflare Tunnel profile (`docker compose --profile tunnel up -d cloudflared`)

---

## System Architecture

```mermaid
flowchart LR
    Browser["Browser / Operators"] -->|"OWL 2 Executive Dashboard & Native Views"| Odoo["Odoo 18 Core + 4 Karsa Addons (:8069)"]
    Shopee["Marketplace Webhooks (Shopee / Tokopedia)"] -->|"POST /api/v1/karsa/webhooks/orders (X-API-Key + HMAC-SHA256)"| Odoo
    Odoo -->|"Idempotency Check & ACID Tx"| PG[("PostgreSQL 16")]
    Odoo -->|"action_confirm / button_validate"| Queue["karsa.sync.job + ir.cron"]
    Queue -->|"Async Outbound Push + Retry Backoff"| WMS["Qianyi WMS / External ERP"]
    Odoo -->|"QWeb wkhtmltopdf"| PDF["Surat Jalan PDF (BPOM & Batch)"]
```

---

## Application &amp; Report Previews

### Branded ERP Login (`/web/login`)
Minimalist corporate login screen with deterministic vector branding (`branding/`), custom favicon, PT Karsa Niaga Nusantara identity, and zero empty website landing pages.
![Karsa ERP Branded Login](./docs/screenshots/01-login-branded.png)

### Karsa Executive Command Center (`/` after login)
Real-time OWL 2 dashboard set as the default home view — live confirmed IDR revenue, orders awaiting manager approval, ready deliveries, FEFO/BPOM batch expiry alerts, Chart.js revenue-by-channel &amp; batch-health analytics, and omnichannel sync status with 1-click drill-downs.
![Karsa Executive Command Center](./docs/screenshots/02-executive-dashboard.png)

### Sales Approval Gate (`sale.order`)
Orders reaching `Rp 25.000.000` (or manually flagged) automatically require `Sales Manager` RBAC sign-off (`Approve Order`, restricted to `sales_team.group_sale_manager`) before `action_confirm()` can proceed, tracked in the Chatter audit trail.
![Karsa Sales Order Manager Approval Gate](./docs/screenshots/03-sales-approval-gate.png)

### Warehouse QC, Courier Tracking &amp; FEFO Guard (`stock.picking`)
Delivery orders enforce Warehouse QC sign-off (`karsa_require_qc` / `karsa_qc_passed`), capture courier &amp; AWB tracking, and block shipment of any expired batch/lot on `button_validate()`.
![Karsa Warehouse Delivery QC and Courier Tracking](./docs/screenshots/04-warehouse-delivery-qc.png)

<details>
<summary><strong>Omnichannel Audit Logs &amp; Automated Surat Jalan PDF Previews</strong> (API Logs, QWeb PDF)</summary>

### Omnichannel API Audit Logs (`karsa.integration.log`)
Full inbound webhook and outbound WMS sync audit trail (`KRS-INT/YYYY/00001`), HTTP status codes, and retry state.
![Karsa Omnichannel API Audit Logs](./docs/screenshots/05-omnichannel-audit-logs.png)

### Automated Surat Jalan / Delivery Note (`QWeb PDF`)
Print-ready delivery note bound to `stock.picking` showing courier, AWB number, Warehouse QC status, SKU, Lot/Batch, BPOM registration number, expiry date, and 3-party signature blocks.
![Karsa Surat Jalan PDF Report](./docs/screenshots/06-surat-jalan-pdf.png)

</details>

---

## Modules &amp; Business Controls

| Module | Key Capabilities |
|---|---|
| **[karsa_branding](addons/karsa_branding)** | Deterministic geometric vector brand assets (`branding/`), PT Karsa Niaga Nusantara company profile, IDR (`Rp`) currency setup, custom title/favicon, native Odoo 18 UI theme, and branded login layout. |
| **[karsa_fmcg_core](addons/karsa_fmcg_core)** | B2B/Modern Trade channel classification (`res.partner`), brand line &amp; BPOM category (`product.template`), `>= Rp 25M` Sales Manager RBAC approval gate (`sale.order`, restricted to `sales_team.group_sale_manager`), procurement urgency (`purchase.order`), Warehouse QC + FEFO expired-batch validation block (`stock.picking`, `stock.lot`), 13–16 digit Faktur Pajak constraint (`account.move`), QWeb PDF **Surat Jalan**, and realistic Indonesian FMCG seed data. |
| **[karsa_omnichannel_connector](addons/karsa_omnichannel_connector)** | Public REST API &amp; HMAC-SHA256 webhook controller (`api_v1.py`) with `X-API-Key` auth and idempotent order ingestion (`karsa_external_order_id`), outbound async sync queue (`karsa.sync.job`), `ir.cron` retry backoff, and full audit trail (`karsa.integration.log`). |
| **[karsa_executive_dashboard](addons/karsa_executive_dashboard)** | Native Odoo 18 OWL 2 client action (`karsa_executive_dashboard.main`) backed by `karsa.dashboard.service`, featuring interactive Chart.js analytics (`web.chartjs_lib`) and automatically assigned as `admin`'s default home view. |

---

## Tech Stack

| Layer | Technology |
|---|---|
| **ERP Framework** | Odoo 18 Community Edition (Python 3.12, XML Views, QWeb PDF) |
| **Frontend UI** | OWL 2 (Odoo Web Library), SCSS, Native Odoo 18 Theme |
| **Database** | PostgreSQL 16 (`postgres:16-alpine`) |
| **Integrations** | REST JSON HTTP Controllers, HMAC-SHA256 Verification, `ir.cron` Async Queue |
| **Brand Assets** | Deterministic Geometric SVG + 4x Supersampled Pillow PNG/ICO (`Noto Sans`) |
| **Container &amp; Ops** | Docker Compose, Bash Backup/Rollback (`pg_dump -Fc` + `SHA256SUMS`), Cloudflare Tunnel |

---

## REST API &amp; Webhook Reference

| Method &amp; Path | Auth | Behavior |
|---|---|---|
| `GET /api/v1/karsa/health` | Public | Returns `200` `{"status": "ok", "product": "Karsa ERP", "version": "18.0.1.0.0"}` |
| `GET /api/v1/karsa/inventory/stock` | `X-API-Key` | Returns live `qty_available` and `virtual_available` (supports `?sku=...`) |
| `POST /api/v1/karsa/webhooks/orders` | `X-API-Key` + `X-Signature` | Verifies HMAC-SHA256 (`sha256=<hex>`), validates SKUs (`422` if unknown), creates `sale.order` (`201`) or returns idempotent `duplicate` (`200`) |

Quick test against local container (`Shopee Indonesia Official Store` endpoint seeded automatically):

```bash
curl -s http://localhost:8069/api/v1/karsa/health
```

```bash
python3 - <<'EOF'
import hmac, hashlib, json, urllib.request

body = json.dumps({
    "external_order_id": "SHP-2026-DEMO-01",
    "customer_name": "Ibu Maya (Shopee)",
    "lines": [{"sku": "KRS-CALM-50", "qty": 2, "price_unit": 68000}]
}).encode()
sig = "sha256=" + hmac.new(b"karsa-shopee-hmac-secret", body, hashlib.sha256).hexdigest()

req = urllib.request.Request(
    "http://localhost:8069/api/v1/karsa/webhooks/orders",
    data=body,
    headers={
        "Content-Type": "application/json",
        "X-API-Key": "karsa-shopee-dev-key",
        "X-Signature": sig,
    },
    method="POST",
)
with urllib.request.urlopen(req) as resp:
    print(resp.status, resp.read().decode())
EOF
```

---

## Quick Start (Docker)

1. Copy environment template:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL 16 and Odoo 18:
   ```bash
   docker compose up -d db odoo
   ```
3. Initialize database `karsa_prod` and install all 4 Karsa ERP modules:
   ```bash
   docker compose exec -T odoo odoo --no-http -d karsa_prod -i karsa_branding,karsa_fmcg_core,karsa_omnichannel_connector,karsa_executive_dashboard --stop-after-init --without-demo=all
   ```
4. Open **`http://localhost:8069`** and log in with `admin` / `admin`.

---

## Automated Tests

All 4 modules include `TransactionCase` and `HttpCase` tests covering branding/login HTML, IDR currency, Rp 25M approval blocking, `Sales Manager` RBAC enforcement, QC &amp; expired-lot shipment guards, Faktur Pajak constraints, async retry backoff, HMAC webhook verification, idempotency, and dashboard KPI/chart aggregation:

```bash
docker compose exec -T odoo odoo --http-port=8079 --gevent-port=8082 -d karsa_prod \
  -u karsa_branding,karsa_fmcg_core,karsa_omnichannel_connector,karsa_executive_dashboard \
  --test-tags /karsa_branding,/karsa_fmcg_core,/karsa_omnichannel_connector,/karsa_executive_dashboard \
  --stop-after-init
```

Verified result: **`0 failed, 0 error(s) of 10 tests`** (22 test assertions/sub-checks across all 4 modules; automatically run in [GitHub Actions CI](.github/workflows/ci.yml)).

---

## Operations: Backup, Rollback &amp; Live Demo Tunnel

- **Backup DB &amp; Filestore (with `SHA256SUMS`):**
  ```bash
  ./scripts/backup.sh karsa_prod
  ```
- **Rollback from Snapshot:**
  ```bash
  ./scripts/rollback.sh backups/karsa_prod_YYYYMMDD_HHMMSS karsa_prod
  ```
- **Free Instant HTTPS Demo (Cloudflare Quick Tunnel):**
  ```bash
  docker compose --profile tunnel up -d cloudflared
  docker compose logs cloudflared
  ```
- **Regenerate Vector Brand Assets:**
  ```bash
  python3 scripts/generate_brand_assets.py
  ```

---

## Roadmap (Optional Production Enhancements)

- **Indonesian Tax &amp; e-Faktur CSV Export:** Pre-configured PPN 11%/12% tax presets and DJP e-Faktur export wizard.
- **Warehouse Operator vs. QA Inspector RBAC:** Separate warehouse validation and QC sign-off user groups.
- **Managed Cloud Deployment:** Deploy 24/7 to Oracle Cloud Always Free / VPS with automated SSL &amp; off-site backups.
