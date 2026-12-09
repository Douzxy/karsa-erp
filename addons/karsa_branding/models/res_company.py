from odoo import api, models


class ResCompanyKarsa(models.Model):
    _inherit = "res.company"

    @api.model
    def _karsa_ensure_idr_currency(self):
        company = self.env.ref("base.main_company", raise_if_not_found=False)
        idr = self.env.ref("base.IDR", raise_if_not_found=False)
        if not company or not idr:
            return
        if not idr.active:
            idr.sudo().write({"active": True})
        has_accounting = False
        if "account.move" in self.env:
            has_accounting = bool(self.env["account.move"].sudo().search_count([]))
        if not has_accounting and company.currency_id != idr:
            company.sudo().write({"currency_id": idr.id})
