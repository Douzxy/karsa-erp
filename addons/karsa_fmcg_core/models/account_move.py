import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AccountMoveKarsa(models.Model):
    _inherit = "account.move"

    karsa_faktur_pajak = fields.Char(
        string="Nomor Faktur Pajak",
        copy=False,
        help="Format example: 010.000-26.12345678",
    )

    @api.constrains("karsa_faktur_pajak")
    def _check_karsa_faktur_pajak(self):
        for move in self:
            if move.karsa_faktur_pajak:
                digits = re.sub(r"[^0-9]", "", move.karsa_faktur_pajak)
                if len(digits) < 13 or len(digits) > 16:
                    raise ValidationError(
                        "Nomor Faktur Pajak must contain between 13 and 16 digits."
                    )
