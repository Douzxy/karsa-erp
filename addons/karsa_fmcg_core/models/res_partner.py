from odoo import api, fields, models


class ResPartnerKarsa(models.Model):
    _inherit = "res.partner"

    karsa_channel = fields.Selection(
        selection=[
            ("gt_distributor", "General Trade / Distributor"),
            ("mt_modern_trade", "Modern Trade (Minimarket / Supermarket)"),
            ("ecommerce", "E-Commerce Marketplace"),
            ("reseller", "Reseller / Agent"),
            ("direct", "Direct B2C"),
        ],
        string="Sales Channel",
        default="gt_distributor",
    )
    karsa_credit_limit = fields.Float(
        string="Karsa Credit Limit (IDR)",
        default=0.0,
    )
    karsa_npwp = fields.Char(string="NPWP")
    karsa_confirmed_so_count = fields.Integer(
        string="Confirmed Orders",
        compute="_compute_karsa_confirmed_so_count",
    )

    @api.depends("sale_order_ids.state")
    def _compute_karsa_confirmed_so_count(self):
        for partner in self:
            partner.karsa_confirmed_so_count = len(
                partner.sale_order_ids.filtered(lambda o: o.state == "sale")
            )
