{
    "name": "Karsa ERP - Corporate Branding & Identity",
    "version": "18.0.1.0.0",
    "summary": "Custom geometric vector branding, PT Karsa Niaga Nusantara company setup, IDR currency, and branded login UI",
    "author": "Karsa ERP Engineering",
    "category": "Hidden/Tools",
    "license": "LGPL-3",
    "depends": ["base", "web"],
    "data": [
        "views/webclient_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "karsa_branding/static/src/scss/branding.scss",
        ],
        "web.assets_frontend": [
            "karsa_branding/static/src/scss/branding.scss",
        ],
    },
    "post_init_hook": "post_init_apply_branding",
    "installable": True,
    "application": False,
}
