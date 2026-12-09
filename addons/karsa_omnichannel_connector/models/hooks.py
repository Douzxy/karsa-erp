import json

from odoo import fields, models


class SaleOrderOmnichannel(models.Model):
    _inherit = "sale.order"

    karsa_external_order_id = fields.Char(
        string="External Order ID",
        index=True,
        copy=False,
    )
    karsa_external_channel = fields.Char(
        string="External Channel",
        copy=False,
    )

    _sql_constraints = [
        (
            "karsa_external_order_id_unique",
            "unique(karsa_external_order_id)",
            "External Order ID must be unique.",
        ),
    ]

    def action_confirm(self):
        res = super().action_confirm()
        endpoints = self.env["karsa.integration.endpoint"].sudo().search(
            [("active", "=", True), ("system_type", "in", ("wms", "erp_external"))]
        )
        if endpoints:
            SyncJob = self.env["karsa.sync.job"].sudo()
            for order in self:
                payload = {
                    "order_name": order.name,
                    "external_order_id": order.karsa_external_order_id or False,
                    "partner_name": order.partner_id.name,
                    "amount_total": order.amount_total,
                    "lines": [
                        {
                            "sku": line.product_id.default_code or "",
                            "product_name": line.product_id.display_name,
                            "qty": line.product_uom_qty,
                            "price_unit": line.price_unit,
                        }
                        for line in order.order_line
                        if not line.display_type
                    ],
                }
                for endpoint in endpoints:
                    SyncJob.create(
                        {
                            "name": f"SO Confirm: {order.name} -> {endpoint.code}",
                            "endpoint_id": endpoint.id,
                            "model_name": "sale.order",
                            "res_id": order.id,
                            "event_type": "sale_confirmed",
                            "payload_json": json.dumps(payload),
                        }
                    )
        return res


class StockPickingOmnichannel(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        res = super().button_validate()
        endpoints = self.env["karsa.integration.endpoint"].sudo().search(
            [("active", "=", True), ("system_type", "=", "marketplace")]
        )
        if endpoints:
            SyncJob = self.env["karsa.sync.job"].sudo()
            for picking in self:
                if picking.state == "done" and picking.sale_id and picking.sale_id.karsa_external_order_id:
                    payload = {
                        "external_order_id": picking.sale_id.karsa_external_order_id,
                        "picking_name": picking.name,
                        "courier": picking.karsa_courier or "",
                        "awb_number": picking.karsa_awb_number or "",
                    }
                    for endpoint in endpoints:
                        SyncJob.create(
                            {
                                "name": f"Delivery Done: {picking.name} -> {endpoint.code}",
                                "endpoint_id": endpoint.id,
                                "model_name": "stock.picking",
                                "res_id": picking.id,
                                "event_type": "delivery_done",
                                "payload_json": json.dumps(payload),
                            }
                        )
        return res
