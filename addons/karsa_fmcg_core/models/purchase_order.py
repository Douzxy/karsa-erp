from odoo import fields, models


class PurchaseOrderKarsa(models.Model):
    _inherit = "purchase.order"

    karsa_urgency = fields.Selection(
        selection=[
            ("normal", "Normal"),
            ("urgent", "Urgent Restock"),
            ("critical", "Critical Stockout Risk"),
        ],
        string="Procurement Urgency",
        default="normal",
    )
    karsa_receiving_note = fields.Char(string="Receiving Gate / Note")
