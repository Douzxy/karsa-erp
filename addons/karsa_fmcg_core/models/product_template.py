from odoo import fields, models


class ProductTemplateKarsa(models.Model):
    _inherit = "product.template"

    karsa_brand_line = fields.Selection(
        selection=[
            ("baby_care", "Baby Care"),
            ("personal_care", "Personal Care"),
            ("nutrition", "Child Nutrition"),
            ("household", "Household Care"),
        ],
        string="Brand Line",
        default="baby_care",
    )
    karsa_min_margin_pct = fields.Float(
        string="Min. Margin (%)",
        default=18.0,
    )
    karsa_bpom_category = fields.Char(string="BPOM Category")
