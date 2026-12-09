{
    "name": "Karsa ERP - Omnichannel & WMS Connector",
    "version": "18.0.1.0.0",
    "summary": "REST API, HMAC-SHA256 marketplace webhook with idempotency, async outbound sync queue, and audit logs",
    "author": "Karsa ERP Engineering",
    "category": "Sales/Integration",
    "license": "LGPL-3",
    "depends": [
        "sale_management",
        "stock",
        "karsa_fmcg_core",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "data/ir_cron_data.xml",
        "views/integration_views.xml",
        "views/sale_order_views.xml",
    ],
    "post_init_hook": "post_init_seed_omnichannel",
    "application": True,
    "installable": True,
}
