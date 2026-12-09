from datetime import timedelta

from odoo import fields


def post_init_seed_fmcg_data(env):
    """Seed realistic Indonesian FMCG master data and operational records (idempotent)."""
    Product = env["product.template"].sudo()
    if Product.search([("default_code", "=", "KRS-CALM-50")], limit=1):
        return

    company = env.ref("base.main_company")
    idr = env.ref("base.IDR", raise_if_not_found=False)
    if idr:
        if not idr.active:
            idr.active = True
        if company.currency_id != idr and not env["account.move"].sudo().search_count([]):
            company.sudo().write({"currency_id": idr.id})

    Partner = env["res.partner"].sudo()
    indonesia = env.ref("base.id", raise_if_not_found=False)
    country_id = indonesia.id if indonesia else False

    mt_indomaret = Partner.create(
        {
            "name": "PT Indomarco Prismatama (Indomaret DC)",
            "is_company": True,
            "karsa_channel": "mt_modern_trade",
            "karsa_credit_limit": 250000000.0,
            "karsa_npwp": "01.337.994.6-092.000",
            "city": "Jakarta Utara",
            "country_id": country_id,
            "email": "procurement@indomaret.example.co.id",
        }
    )
    mt_alfamart = Partner.create(
        {
            "name": "PT Sumber Alfaria Trijaya Tbk (Alfamart DC)",
            "is_company": True,
            "karsa_channel": "mt_modern_trade",
            "karsa_credit_limit": 300000000.0,
            "karsa_npwp": "01.336.238.9-054.000",
            "city": "Tangerang",
            "country_id": country_id,
            "email": "supply@alfamart.example.co.id",
        }
    )
    gt_mitra = Partner.create(
        {
            "name": "CV Mitra Bayi Nusantara (Distributor Jawa Barat)",
            "is_company": True,
            "karsa_channel": "gt_distributor",
            "karsa_credit_limit": 100000000.0,
            "karsa_npwp": "02.456.789.1-422.000",
            "city": "Bandung",
            "country_id": country_id,
            "email": "order@mitrabayi.example.co.id",
        }
    )
    vendor_maklon = Partner.create(
        {
            "name": "PT Kosmetika Karya Mandiri (Pabrik Maklon)",
            "is_company": True,
            "supplier_rank": 1,
            "karsa_channel": "direct",
            "karsa_npwp": "01.889.120.4-411.000",
            "city": "Bekasi",
            "country_id": country_id,
            "email": "ppic@kosmetikakarya.example.co.id",
        }
    )

    sku_specs = [
        ("KRS-CALM-50", "Karsa Baby Calming Cream 50g", "baby_care", 68000.0, 31000.0, "NA18240108412", 180),
        ("KRS-WASH-250", "Karsa Gentle Head-to-Toe Wash 250ml", "baby_care", 59000.0, 26000.0, "NA18240701129", 240),
        ("KRS-OAT-200", "Karsa Kids Oat & Honey Cereal 200g", "nutrition", 48000.0, 22000.0, "MD26220901488", 120),
        ("KRS-OIL-100", "Karsa Telon Lavender Comfort Oil 100ml", "baby_care", 42000.0, 18500.0, "TR246019881", 18),
        ("KRS-LOTION-150", "Karsa Daily Barrier Lotion 150ml", "personal_care", 74000.0, 34000.0, "NA18240109921", -12),
    ]

    warehouse = env["stock.warehouse"].sudo().search(
        [("company_id", "=", company.id)], limit=1
    )
    stock_location = warehouse.lot_stock_id if warehouse else False
    Lot = env["stock.lot"].sudo()
    Quant = env["stock.quant"].sudo()
    now = fields.Datetime.now()

    products = {}
    for code, name, brand_line, price, cost, bpom, exp_days in sku_specs:
        tmpl = Product.create(
            {
                "name": name,
                "default_code": code,
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "use_expiration_date": True,
                "expiration_time": 365,
                "list_price": price,
                "standard_price": cost,
                "karsa_brand_line": brand_line,
                "karsa_min_margin_pct": 20.0,
                "karsa_bpom_category": bpom[:2],
            }
        )
        prod = tmpl.product_variant_id
        products[code] = prod

        lot = Lot.create(
            {
                "name": f"BATCH-{code.split('-')[1]}-2601",
                "product_id": prod.id,
                "company_id": company.id,
                "karsa_bpom_no": bpom,
                "expiration_date": now + timedelta(days=exp_days),
            }
        )
        if stock_location:
            qty = 40.0 if exp_days < 0 else 450.0
            Quant._update_available_quantity(prod, stock_location, qty, lot_id=lot)

        if exp_days < 0:
            # Also stock a fresh batch for KRS-LOTION-150 so FEFO demo has both expired & fresh
            fresh_lot = Lot.create(
                {
                    "name": "BATCH-LOTION-2609",
                    "product_id": prod.id,
                    "company_id": company.id,
                    "karsa_bpom_no": bpom,
                    "expiration_date": now + timedelta(days=270),
                }
            )
            if stock_location:
                Quant._update_available_quantity(prod, stock_location, 320.0, lot_id=fresh_lot)

    SaleOrder = env["sale.order"].sudo()

    so1 = SaleOrder.create(
        {
            "partner_id": gt_mitra.id,
            "karsa_is_approved": True,
            "order_line": [
                (0, 0, {"product_id": products["KRS-CALM-50"].id, "product_uom_qty": 120.0, "price_unit": 68000.0}),
                (0, 0, {"product_id": products["KRS-WASH-250"].id, "product_uom_qty": 100.0, "price_unit": 59000.0}),
            ],
        }
    )
    so1.action_confirm()
    if so1.picking_ids:
        so1.picking_ids[0].write(
            {
                "karsa_courier": "jne_cargo",
                "karsa_awb_number": "JNE-KRS-2026001",
                "karsa_require_qc": True,
                "karsa_qc_passed": True,
            }
        )

    so2 = SaleOrder.create(
        {
            "partner_id": mt_alfamart.id,
            "karsa_is_approved": True,
            "order_line": [
                (0, 0, {"product_id": products["KRS-OAT-200"].id, "product_uom_qty": 200.0, "price_unit": 48000.0}),
            ],
        }
    )
    so2.action_confirm()

    # High-value SO (> Rp 25M) awaiting Manager Approval
    SaleOrder.create(
        {
            "partner_id": mt_indomaret.id,
            "order_line": [
                (0, 0, {"product_id": products["KRS-CALM-50"].id, "product_uom_qty": 300.0, "price_unit": 68000.0}),
                (0, 0, {"product_id": products["KRS-WASH-250"].id, "product_uom_qty": 200.0, "price_unit": 59000.0}),
            ],
        }
    )

    PurchaseOrder = env["purchase.order"].sudo()
    po1 = PurchaseOrder.create(
        {
            "partner_id": vendor_maklon.id,
            "karsa_urgency": "urgent",
            "karsa_receiving_note": "Dock A - Cold/Dry QA Check",
            "order_line": [
                (0, 0, {"product_id": products["KRS-OIL-100"].id, "product_qty": 600.0, "price_unit": 18500.0}),
            ],
        }
    )
    po1.button_confirm()

    PurchaseOrder.create(
        {
            "partner_id": vendor_maklon.id,
            "karsa_urgency": "normal",
            "karsa_receiving_note": "Standard Restock Q4",
            "order_line": [
                (0, 0, {"product_id": products["KRS-CALM-50"].id, "product_qty": 500.0, "price_unit": 31000.0}),
            ],
        }
    )

    sale_journal = env["account.journal"].sudo().search(
        [("type", "=", "sale"), ("company_id", "=", company.id)], limit=1
    )
    if sale_journal:
        env["account.move"].sudo().create(
            {
                "move_type": "out_invoice",
                "partner_id": gt_mitra.id,
                "journal_id": sale_journal.id,
                "karsa_faktur_pajak": "010.000-26.00018492",
            }
        )
