from datetime import timedelta

from odoo import api, fields, models


class KarsaDashboardService(models.AbstractModel):
    _name = "karsa.dashboard.service"
    _description = "Karsa Executive Dashboard Data Service"

    @api.model
    def get_dashboard_data(self):
        company = self.env.company
        now = fields.Datetime.now()
        soon_cutoff = now + timedelta(days=30)

        SaleOrder = self.env["sale.order"]
        confirmed_orders = SaleOrder.search([("state", "=", "sale")])
        confirmed_revenue = sum(confirmed_orders.mapped("amount_total"))
        pending_approval_count = SaleOrder.search_count(
            [
                ("state", "in", ("draft", "sent")),
                ("karsa_require_approval", "=", True),
                ("karsa_is_approved", "=", False),
            ]
        )

        ready_deliveries_count = self.env["stock.picking"].search_count(
            [
                ("picking_type_code", "=", "outgoing"),
                ("state", "in", ("confirmed", "assigned")),
            ]
        )

        StockLot = self.env["stock.lot"]
        expired_lot_count = StockLot.search_count(
            [("expiration_date", "!=", False), ("expiration_date", "<=", now)]
        )
        expiring_soon_lot_count = StockLot.search_count(
            [
                ("expiration_date", ">", now),
                ("expiration_date", "<=", soon_cutoff),
            ]
        )
        healthy_lot_count = StockLot.search_count(
            [("expiration_date", ">", soon_cutoff)]
        )

        open_po_count = self.env["purchase.order"].search_count(
            [("state", "in", ("draft", "sent", "to approve", "purchase"))]
        )

        SyncJob = self.env["karsa.sync.job"]
        sync_pending_count = SyncJob.search_count([("state", "=", "pending")])
        sync_failed_count = SyncJob.search_count([("state", "=", "failed")])

        Log = self.env["karsa.integration.log"]
        sync_success_count = Log.search_count([("state", "=", "success")])

        # Chart 1: Revenue & Pipeline by Channel
        channel_labels_map = [
            ("mt_modern_trade", "Modern Trade"),
            ("gt_distributor", "General Trade"),
            ("ecommerce", "E-Commerce"),
            ("reseller", "Reseller"),
            ("direct", "Direct B2C"),
        ]
        channel_totals = {
            key: {"confirmed": 0.0, "pending": 0.0} for key, _ in channel_labels_map
        }
        for order in SaleOrder.search([("state", "!=", "cancel")]):
            ch = order.karsa_external_channel or order.karsa_channel or "direct"
            if ch not in channel_totals:
                ch = "ecommerce" if ch in ("shopee", "tokopedia") else "direct"
            if order.state == "sale":
                channel_totals[ch]["confirmed"] += order.amount_total
            else:
                channel_totals[ch]["pending"] += order.amount_total

        active_channels = [
            (key, label)
            for key, label in channel_labels_map
            if channel_totals[key]["confirmed"] > 0
            or channel_totals[key]["pending"] > 0
            or key in ("mt_modern_trade", "gt_distributor", "ecommerce")
        ]
        revenue_by_channel = {
            "labels": [label for _, label in active_channels],
            "confirmed": [channel_totals[key]["confirmed"] for key, _ in active_channels],
            "pending": [channel_totals[key]["pending"] for key, _ in active_channels],
        }

        batch_health = {
            "labels": ["Healthy (>30d)", "Expiring <=30d", "Expired"],
            "values": [healthy_lot_count, expiring_soon_lot_count, expired_lot_count],
        }

        recent_orders = [
            {
                "id": o.id,
                "name": o.name,
                "partner_name": o.partner_id.name or "-",
                "channel": o.karsa_external_channel or o.karsa_channel or "direct",
                "amount_total": o.amount_total,
                "state": o.state,
                "needs_approval": bool(o.karsa_require_approval and not o.karsa_is_approved),
            }
            for o in SaleOrder.search([], order="id desc", limit=8)
        ]

        watchlist_lots = StockLot.search(
            [("expiration_date", "!=", False)],
            order="expiration_date asc",
            limit=8,
        )
        expiry_watchlist = [
            {
                "id": lot.id,
                "name": lot.name,
                "product_name": lot.product_id.display_name,
                "bpom_no": lot.karsa_bpom_no or "-",
                "expiration_date": fields.Datetime.to_string(lot.expiration_date)[:10],
                "days_left": lot.karsa_days_to_expiry,
                "is_expired": lot.karsa_is_expired,
            }
            for lot in watchlist_lots
        ]

        recent_logs = [
            {
                "id": log.id,
                "name": log.name,
                "direction": log.direction,
                "endpoint_name": log.endpoint_id.name or "-",
                "reference": log.reference or "-",
                "http_status": log.http_status or 0,
                "state": log.state,
            }
            for log in Log.search([], order="id desc", limit=8)
        ]

        return {
            "company_name": company.name,
            "currency_symbol": company.currency_id.symbol or "Rp",
            "kpis": {
                "confirmed_revenue": confirmed_revenue,
                "confirmed_so_count": len(confirmed_orders),
                "pending_approval_count": pending_approval_count,
                "ready_deliveries_count": ready_deliveries_count,
                "expired_lot_count": expired_lot_count,
                "expiring_soon_lot_count": expiring_soon_lot_count,
                "open_po_count": open_po_count,
                "sync_pending_count": sync_pending_count,
                "sync_failed_count": sync_failed_count,
                "sync_success_count": sync_success_count,
            },
            "charts": {
                "revenue_by_channel": revenue_by_channel,
                "batch_health": batch_health,
            },
            "recent_orders": recent_orders,
            "expiry_watchlist": expiry_watchlist,
            "recent_logs": recent_logs,
        }
