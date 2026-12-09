{
    "name": "Karsa ERP - Executive Dashboard",
    "version": "18.0.1.0.0",
    "summary": "Real-time OWL 2 Executive Operations Dashboard for Revenue, Approvals, FEFO Batch Expiry, and Omnichannel Sync",
    "author": "Karsa ERP Engineering",
    "category": "Productivity",
    "license": "LGPL-3",
    "depends": [
        "web",
        "sale_management",
        "purchase",
        "stock",
        "product_expiry",
        "karsa_fmcg_core",
        "karsa_omnichannel_connector",
    ],
    "data": [
        "views/dashboard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "karsa_executive_dashboard/static/src/scss/dashboard.scss",
            "karsa_executive_dashboard/static/src/js/dashboard.js",
            "karsa_executive_dashboard/static/src/xml/dashboard.xml",
        ],
    },
    "post_init_hook": "post_init_set_home_dashboard",
    "application": True,
    "installable": True,
}
