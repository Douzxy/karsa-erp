<p align="center">
  <img src="branding/karsa-logo-horizontal.svg" alt="Karsa ERP" width="380"/>
</p>

<h3 align="center">Omnichannel FMCG &amp; Distribution ERP Platform</h3>
<p align="center">
  Built on Odoo 18 Community Edition &bull; Indonesian B2B/Modern Trade, FEFO Batch Compliance, HMAC Marketplace Webhooks, Async WMS Sync Queue &amp; Live OWL Executive Dashboard
</p>

---

## Overview

**Karsa ERP** is a production-oriented ERP suite tailored for Indonesian FMCG & consumer goods distribution (**PT Karsa Niaga Nusantara**). It replaces generic ERP defaults with real-world operational guardrails, automated omnichannel integrations, and a live Executive Command Center right after login.

### Core Modules (`addons/`)

| Module | Purpose |
|---|---|
| **[karsa_branding](addons/karsa_branding)** | Deterministic geometric vector brand identity (`branding/`), PT Karsa Niaga Nusantara company profile, IDR currency setup, custom favicon/title, and branded login UI. |
| **[karsa_fmcg_core](addons/karsa_fmcg_core)** | B2B/Modern Trade channels & credit limits, Rp 25M Sales Manager approval gate (`action_confirm`), Procurement urgency, Warehouse QC & FEFO expired-batch block (`button_validate`), Faktur Pajak digit constraint, QWeb PDF **Surat Jalan**, and realistic FMCG seed data. |
| **[karsa_omnichannel_connector](addons/karsa_omnichannel_connector)** | REST API & HMAC-SHA256 webhook controller (`/api/v1/karsa/...`) with `X-API-Key` auth & idempotency (`karsa_external_order_id`), outbound async sync queue (`karsa.sync.job`), `ir.cron` retry backoff, and full audit logs (`karsa.integration.log`). |
| **[karsa_executive_dashboard](addons/karsa_executive_dashboard)** | Live Odoo 18 OWL 2 Executive Command Center set as the default home view after login — real-time revenue, pending approvals, FEFO/BPOM expiry watchlist, and omnichannel sync status with drill-down navigation. |

---

## Brand Identity (`branding/`)

All vector brand assets (`karsa-mark.svg`, `karsa-logo-horizontal.svg`, `karsa-logo-dark.svg`, `favicon.ico`, and module app icons) are deterministically generated via [scripts/generate_brand_assets.py](scripts/generate_brand_assets.py) using geometric polygon specs and system `Noto Sans` typography (zero AI raster artifacts).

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
3. Initialize `karsa_prod` database and install all Karsa ERP modules:
   ```bash
   docker compose exec -T odoo odoo --no-http -d karsa_prod -i karsa_branding,karsa_fmcg_core,karsa_omnichannel_connector,karsa_executive_dashboard --stop-after-init --without-demo=all
   ```
4. Open **`http://localhost:8069`** (redirects straight to the Karsa ERP login page; sign in with `admin` / `admin` to open the **Karsa Executive Dashboard**).

---

## REST API & Webhook Endpoints

- `GET /api/v1/karsa/health` — Public health check (`200 OK`)
- `GET /api/v1/karsa/inventory/stock?sku=KRS-CALM-50` — Stock snapshot (`X-API-Key` required)
- `POST /api/v1/karsa/webhooks/orders` — Inbound Marketplace/WMS order webhook (`X-API-Key` + `X-Signature: sha256=<hmac>` + idempotent via `external_order_id`)

---

## Automated Tests

Run the full unit and HTTP integration test suite across all 4 Karsa ERP modules:

```bash
docker compose exec -T odoo odoo --http-port=8079 --gevent-port=8082 -d karsa_prod \
  -u karsa_branding,karsa_fmcg_core,karsa_omnichannel_connector,karsa_executive_dashboard \
  --test-tags /karsa_branding,/karsa_fmcg_core,/karsa_omnichannel_connector,/karsa_executive_dashboard \
  --stop-after-init
```

---

## Operations: Backup, Rollback & Live Demo Tunnel

- **Backup DB & Filestore (with SHA256 checksums):**
  ```bash
  ./scripts/backup.sh karsa_prod
  ```
- **Rollback from Backup Snapshot:**
  ```bash
  ./scripts/rollback.sh backups/karsa_prod_YYYYMMDD_HHMMSS karsa_prod
  ```
- **Expose Live HTTPS Demo (Cloudflare Quick Tunnel):**
  ```bash
  docker compose --profile tunnel up -d cloudflared
  docker compose logs cloudflared
  ```
