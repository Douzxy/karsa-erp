from odoo import api, fields, models
from odoo.exceptions import UserError


class StockLotKarsa(models.Model):
    _inherit = "stock.lot"

    karsa_bpom_no = fields.Char(string="BPOM Reg. No.")
    karsa_is_expired = fields.Boolean(
        string="Batch Expired",
        compute="_compute_karsa_expiry_metrics",
    )
    karsa_days_to_expiry = fields.Integer(
        string="Days to Expiry",
        compute="_compute_karsa_expiry_metrics",
    )

    @api.depends("expiration_date")
    def _compute_karsa_expiry_metrics(self):
        now = fields.Datetime.now()
        for lot in self:
            if lot.expiration_date:
                delta = lot.expiration_date - now
                lot.karsa_days_to_expiry = delta.days
                lot.karsa_is_expired = lot.expiration_date <= now
            else:
                lot.karsa_days_to_expiry = 0
                lot.karsa_is_expired = False


class StockPickingKarsa(models.Model):
    _inherit = "stock.picking"

    karsa_courier = fields.Selection(
        selection=[
            ("jne_cargo", "JNE Cargo"),
            ("sicepat", "SiCepat Ekspres"),
            ("jnt_cargo", "J&T Cargo"),
            ("anteraja", "AnterAja"),
            ("internal_fleet", "Internal Fleet"),
        ],
        string="Courier / Fleet",
    )
    karsa_awb_number = fields.Char(string="AWB / Resi No.")
    karsa_require_qc = fields.Boolean(string="Require Warehouse QC", default=False)
    karsa_qc_passed = fields.Boolean(string="QC Passed", default=False, copy=False)

    def button_validate(self):
        now = fields.Datetime.now()
        for picking in self:
            if picking.karsa_require_qc and not picking.karsa_qc_passed:
                raise UserError(
                    f"Warehouse QC is required before validating transfer {picking.name}. "
                    "Please mark 'QC Passed' first."
                )
            if picking.picking_type_code == "outgoing":
                for move_line in picking.move_line_ids:
                    lot = move_line.lot_id
                    if lot and lot.expiration_date and lot.expiration_date <= now:
                        raise UserError(
                            f"FEFO Guard: Cannot ship expired batch '{lot.name}' "
                            f"for '{move_line.product_id.display_name}' "
                            f"(Expired at {lot.expiration_date})."
                        )
        return super().button_validate()
