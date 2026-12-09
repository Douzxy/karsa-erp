from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestKarsaFmcgCore(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "PT Distribusi Test",
                "karsa_channel": "mt_modern_trade",
                "karsa_credit_limit": 100000000.0,
            }
        )
        cls.vendor = cls.env["res.partner"].create(
            {"name": "PT Bahan Baku Test", "supplier_rank": 1}
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Karsa Test Baby Wash 200ml",
                "default_code": "KRS-TEST-WASH",
                "type": "consu",
                "is_storable": True,
                "tracking": "lot",
                "use_expiration_date": True,
                "list_price": 10000000.0,
                "karsa_brand_line": "baby_care",
            }
        )

    def test_01_high_value_sale_requires_approval(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 3.0,
                            "price_unit": 10000000.0,
                        },
                    )
                ],
            }
        )
        self.assertTrue(order.karsa_require_approval)
        self.assertFalse(order.karsa_is_approved)

        with self.assertRaises(UserError):
            order.action_confirm()

        order.action_approve_order()
        self.assertTrue(order.karsa_is_approved)
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_02_purchase_urgency_and_faktur_pajak_constraint(self):
        po = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "karsa_urgency": "critical",
                "karsa_receiving_note": "Gate 2 Urgent",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_qty": 10.0,
                            "price_unit": 5000000.0,
                        },
                    )
                ],
            }
        )
        self.assertEqual(po.karsa_urgency, "critical")

        with self.assertRaises(ValidationError):
            self.env["account.move"].create(
                {
                    "move_type": "out_invoice",
                    "partner_id": self.partner.id,
                    "karsa_faktur_pajak": "12345",
                }
            )

        move = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "karsa_faktur_pajak": "010.000-26.98765432",
            }
        )
        self.assertEqual(move.karsa_faktur_pajak, "010.000-26.98765432")

    def test_03_warehouse_qc_and_fefo_expired_lot_block(self):
        now = fields.Datetime.now()
        expired_lot = self.env["stock.lot"].create(
            {
                "name": "LOT-TEST-EXP",
                "product_id": self.product.id,
                "company_id": self.env.company.id,
                "karsa_bpom_no": "NA1824000001",
                "expiration_date": now - timedelta(days=3),
            }
        )
        fresh_lot = self.env["stock.lot"].create(
            {
                "name": "LOT-TEST-OK",
                "product_id": self.product.id,
                "company_id": self.env.company.id,
                "karsa_bpom_no": "NA1824000001",
                "expiration_date": now + timedelta(days=120),
            }
        )
        self.assertTrue(expired_lot.karsa_is_expired)
        self.assertFalse(fresh_lot.karsa_is_expired)

        picking_type = self.env["stock.picking.type"].search(
            [("code", "=", "outgoing"), ("company_id", "=", self.env.company.id)],
            limit=1,
        )
        picking = self.env["stock.picking"].create(
            {
                "partner_id": self.partner.id,
                "picking_type_id": picking_type.id,
                "location_id": picking_type.default_location_src_id.id,
                "location_dest_id": picking_type.default_location_dest_id.id,
                "karsa_courier": "sicepat",
                "karsa_awb_number": "SC-112233",
                "karsa_require_qc": True,
                "karsa_qc_passed": False,
                "move_ids": [
                    (
                        0,
                        0,
                        {
                            "name": self.product.name,
                            "product_id": self.product.id,
                            "product_uom_qty": 1.0,
                            "product_uom": self.product.uom_id.id,
                            "location_id": picking_type.default_location_src_id.id,
                            "location_dest_id": picking_type.default_location_dest_id.id,
                        },
                    )
                ],
            }
        )
        picking.action_confirm()
        move = picking.move_ids[0]
        self.env["stock.move.line"].create(
            {
                "move_id": move.id,
                "picking_id": picking.id,
                "product_id": self.product.id,
                "product_uom_id": self.product.uom_id.id,
                "location_id": picking.location_id.id,
                "location_dest_id": picking.location_dest_id.id,
                "lot_id": expired_lot.id,
                "quantity": 1.0,
            }
        )

        # QC gate blocks first
        with self.assertRaises(UserError):
            picking.button_validate()

        # QC passed, but expired lot blocks
        picking.karsa_qc_passed = True
        with self.assertRaises(UserError):
            picking.button_validate()

        # Switch to fresh lot -> validates cleanly
        picking.move_line_ids[0].lot_id = fresh_lot.id
        picking.button_validate()
        self.assertEqual(picking.state, "done")

    def test_04_rbac_only_sale_manager_can_approve(self):
        salesperson = self.env["res.users"].create(
            {
                "name": "Regular Sales Rep",
                "login": "karsa_sales_rep",
                "email": "salesrep@karsaniaga.co.id",
                "groups_id": [(6, 0, [self.env.ref("sales_team.group_sale_salesman").id])],
            }
        )
        manager = self.env["res.users"].create(
            {
                "name": "Sales Manager",
                "login": "karsa_sales_mgr",
                "email": "manager@karsaniaga.co.id",
                "groups_id": [(6, 0, [self.env.ref("sales_team.group_sale_manager").id])],
            }
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 3.0,
                            "price_unit": 10000000.0,
                        },
                    )
                ],
            }
        )
        with self.assertRaises(AccessError):
            order.with_user(salesperson).action_approve_order()

        order.with_user(manager).action_approve_order()
        self.assertTrue(order.karsa_is_approved)
        self.assertEqual(order.karsa_approved_by_id, manager)
