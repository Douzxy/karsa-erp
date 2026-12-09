from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestKarsaDashboardService(TransactionCase):
    def test_01_dashboard_data_structure_and_seeded_kpis(self):
        data = self.env["karsa.dashboard.service"].get_dashboard_data()
        self.assertEqual(data["company_name"], "PT Karsa Niaga Nusantara")
        self.assertEqual(data["currency_symbol"], "Rp")

        kpis = data["kpis"]
        self.assertGreaterEqual(kpis["confirmed_so_count"], 2)
        self.assertGreater(kpis["confirmed_revenue"], 0)
        self.assertGreaterEqual(kpis["pending_approval_count"], 1)
        self.assertGreaterEqual(kpis["expired_lot_count"], 1)
        self.assertGreaterEqual(kpis["expiring_soon_lot_count"], 1)
        self.assertGreaterEqual(kpis["sync_success_count"], 2)

        self.assertTrue(len(data["recent_orders"]) >= 3)
        self.assertTrue(len(data["expiry_watchlist"]) >= 2)
        self.assertTrue(len(data["recent_logs"]) >= 2)

        charts = data["charts"]
        rev_chart = charts["revenue_by_channel"]
        self.assertTrue(len(rev_chart["labels"]) >= 3)
        self.assertEqual(len(rev_chart["labels"]), len(rev_chart["confirmed"]))
        self.assertEqual(len(rev_chart["labels"]), len(rev_chart["pending"]))

        batch_chart = charts["batch_health"]
        self.assertEqual(len(batch_chart["labels"]), 3)
        self.assertEqual(len(batch_chart["values"]), 3)
