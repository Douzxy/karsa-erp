from odoo.tests.common import HttpCase, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestKarsaBranding(TransactionCase):
    def test_01_company_branding_and_currency(self):
        company = self.env.ref("base.main_company")
        self.assertEqual(company.name, "PT Karsa Niaga Nusantara")
        self.assertEqual(company.currency_id.name, "IDR")
        self.assertTrue(company.logo)


@tagged("post_install", "-at_install")
class TestKarsaLoginPage(HttpCase):
    def test_01_login_page_branded(self):
        resp = self.url_open("/web/login")
        self.assertEqual(resp.status_code, 200)
        html = resp.text
        self.assertIn("<title>Karsa ERP</title>", html)
        self.assertIn("PT Karsa Niaga Nusantara", html)
        self.assertIn("/karsa_branding/static/img/favicon.ico", html)
