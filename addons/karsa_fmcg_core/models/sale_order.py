from odoo import api, fields, models
from odoo.exceptions import UserError


class SaleOrderKarsa(models.Model):
    _inherit = "sale.order"

    karsa_channel = fields.Selection(
        related="partner_id.karsa_channel",
        string="Channel",
        readonly=True,
    )
    karsa_approval_threshold = fields.Float(
        string="Approval Threshold",
        default=25000000.0,
    )
    karsa_force_approval = fields.Boolean(
        string="Force Manager Approval",
        default=False,
    )
    karsa_require_approval = fields.Boolean(
        string="Requires Manager Approval",
        compute="_compute_karsa_require_approval",
        store=True,
    )
    karsa_is_approved = fields.Boolean(
        string="Manager Approved",
        default=False,
        copy=False,
        tracking=True,
    )
    karsa_approved_by_id = fields.Many2one(
        comodel_name="res.users",
        string="Approved By",
        readonly=True,
        copy=False,
    )

    @api.depends("amount_total", "karsa_approval_threshold", "karsa_force_approval")
    def _compute_karsa_require_approval(self):
        for order in self:
            over_limit = (
                order.karsa_approval_threshold > 0
                and order.amount_total >= order.karsa_approval_threshold
            )
            order.karsa_require_approval = bool(order.karsa_force_approval or over_limit)

    def action_approve_order(self):
        for order in self:
            order.write(
                {
                    "karsa_is_approved": True,
                    "karsa_approved_by_id": self.env.user.id,
                }
            )
            order.message_post(
                body=f"Order approved for confirmation by {self.env.user.name}."
            )

    def action_confirm(self):
        for order in self:
            if order.karsa_require_approval and not order.karsa_is_approved:
                raise UserError(
                    f"Order {order.name} requires Manager Approval "
                    f"(total exceeds threshold or forced approval is enabled). "
                    "Please click 'Approve Order' first."
                )
        return super().action_confirm()
