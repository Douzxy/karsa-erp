import hashlib
import hmac
import json

from odoo.tests.common import HttpCase, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestKarsaOmnichannelQueue(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Mitra Online Test"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Karsa Omni Test SKU",
                "default_code": "KRS-OMNI-01",
                "type": "consu",
                "is_storable": True,
                "list_price": 50000.0,
            }
        )
        cls.wms_ok = cls.env["karsa.integration.endpoint"].create(
            {
                "name": "WMS Test OK",
                "code": "WMS_TEST_OK",
                "system_type": "wms",
                "base_url": "mock://ok",
                "api_key": "wms-test-key",
            }
        )

    def test_01_sale_confirm_enqueue_and_retry_backoff(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "karsa_external_order_id": "EXT-KRS-5001",
                "karsa_external_channel": "shopee",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 2.0,
                            "price_unit": 50000.0,
                        },
                    )
                ],
            }
        )
        order.action_confirm()

        job = self.env["karsa.sync.job"].search(
            [
                ("model_name", "=", "sale.order"),
                ("res_id", "=", order.id),
                ("endpoint_id", "=", self.wms_ok.id),
            ],
            limit=1,
        )
        self.assertTrue(job)
        self.assertEqual(job.state, "pending")

        self.env["karsa.sync.job"]._cron_process_pending_jobs()
        self.assertEqual(job.state, "done")

        wms_fail = self.env["karsa.integration.endpoint"].create(
            {
                "name": "WMS Test Fail",
                "code": "WMS_TEST_FAIL",
                "system_type": "erp_external",
                "base_url": "mock://fail",
            }
        )
        fail_job = self.env["karsa.sync.job"].create(
            {
                "name": "Fail Job Test",
                "endpoint_id": wms_fail.id,
                "model_name": "sale.order",
                "res_id": order.id,
                "event_type": "sale_confirmed",
                "payload_json": "{}",
                "max_retries": 2,
            }
        )
        fail_job.action_process_job()
        self.assertEqual(fail_job.state, "pending")
        self.assertEqual(fail_job.retry_count, 1)

        fail_job.action_process_job()
        self.assertEqual(fail_job.state, "failed")
        self.assertEqual(fail_job.retry_count, 2)


@tagged("post_install", "-at_install")
class TestKarsaOmnichannelApi(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api_key = "karsa-test-api-key"
        cls.webhook_secret = "karsa-test-hmac-secret"
        cls.endpoint = cls.env["karsa.integration.endpoint"].create(
            {
                "name": "Tokopedia Test Endpoint",
                "code": "TOKPED_TEST",
                "system_type": "marketplace",
                "base_url": "mock://ok",
                "api_key": cls.api_key,
                "webhook_secret": cls.webhook_secret,
            }
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Karsa Webhook Test Cream",
                "default_code": "KRS-WH-01",
                "type": "consu",
                "is_storable": True,
                "list_price": 75000.0,
            }
        )

    def _sign(self, raw_bytes):
        digest = hmac.new(
            self.webhook_secret.encode("utf-8"), raw_bytes, hashlib.sha256
        ).hexdigest()
        return f"sha256={digest}"

    def test_01_health_and_stock_endpoints(self):
        h = self.url_open("/api/v1/karsa/health")
        self.assertEqual(h.status_code, 200)
        self.assertEqual(h.json()["product"], "Karsa ERP")

        unauth = self.url_open("/api/v1/karsa/inventory/stock")
        self.assertEqual(unauth.status_code, 401)

        ok = self.url_open(
            "/api/v1/karsa/inventory/stock?sku=KRS-WH-01",
            headers={"X-API-Key": self.api_key},
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["count"], 1)

    def test_02_webhook_hmac_idempotency_and_sku_validation(self):
        payload = {
            "external_order_id": "TKP-2026-771122",
            "customer_name": "Ibu Nadia",
            "customer_email": "nadia@example.co.id",
            "channel": "tokopedia",
            "lines": [{"sku": "KRS-WH-01", "qty": 2, "price_unit": 75000.0}],
        }
        raw = json.dumps(payload).encode("utf-8")

        bad_sig = self.url_open(
            "/api/v1/karsa/webhooks/orders",
            data=raw,
            headers={
                "Content-Type": "application/json",
                "X-API-Key": self.api_key,
                "X-Signature": "sha256=invalid",
            },
        )
        self.assertEqual(bad_sig.status_code, 401)

        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key,
            "X-Signature": self._sign(raw),
        }
        created = self.url_open(
            "/api/v1/karsa/webhooks/orders", data=raw, headers=headers
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["status"], "created")

        dup = self.url_open(
            "/api/v1/karsa/webhooks/orders", data=raw, headers=headers
        )
        self.assertEqual(dup.status_code, 200)
        self.assertEqual(dup.json()["status"], "duplicate")
        self.assertEqual(
            self.env["sale.order"].search_count(
                [("karsa_external_order_id", "=", "TKP-2026-771122")]
            ),
            1,
        )

        unknown_raw = json.dumps(
            {
                "external_order_id": "TKP-2026-771123",
                "customer_name": "Ibu Nadia",
                "lines": [{"sku": "NO-SUCH-SKU", "qty": 1}],
            }
        ).encode("utf-8")
        unknown_resp = self.url_open(
            "/api/v1/karsa/webhooks/orders",
            data=unknown_raw,
            headers={
                "Content-Type": "application/json",
                "X-API-Key": self.api_key,
                "X-Signature": self._sign(unknown_raw),
            },
        )
        self.assertEqual(unknown_resp.status_code, 422)
