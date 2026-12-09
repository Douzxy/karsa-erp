import base64

from odoo.tools import file_open

from . import models


def post_init_apply_branding(env):
    company = env.ref("base.main_company", raise_if_not_found=False)
    if not company:
        return

    with file_open("karsa_branding/static/img/logo.png", "rb") as logo_file:
        logo_b64 = base64.b64encode(logo_file.read())

    vals = {
        "name": "PT Karsa Niaga Nusantara",
        "street": "Jl. Jend. Sudirman Kav. 52-53, SCBD",
        "city": "Jakarta Selatan",
        "zip": "12190",
        "phone": "+62 21 5091 8800",
        "email": "erp@karsaniaga.co.id",
        "website": "https://karsaniaga.co.id",
        "vat": "01.234.567.8-012.000",
        "logo": logo_b64,
    }

    indonesia = env.ref("base.id", raise_if_not_found=False)
    if indonesia:
        vals["country_id"] = indonesia.id

    idr = env.ref("base.IDR", raise_if_not_found=False)
    if idr:
        if not idr.active:
            idr.active = True
        has_moves = (
            "account.move" in env
            and env["account.move"].sudo().search_count([]) > 0
        )
        if not has_moves:
            vals["currency_id"] = idr.id

    company.sudo().write(vals)
