from datetime import timedelta
import json
import requests

from odoo import api, fields, models


class KarsaIntegrationEndpoint(models.Model):
    _name = "karsa.integration.endpoint"
    _description = "Karsa External Integration Endpoint"
    _order = "name asc"

    name = fields.Char(string="Endpoint Name", required=True)
    code = fields.Char(string="Code", required=True)
    system_type = fields.Selection(
        selection=[
            ("marketplace", "Marketplace (Shopee / Tokopedia / TikTok)"),
            ("wms", "Warehouse Management System (WMS)"),
            ("erp_external", "External ERP (Qianyi / SAP)"),
            ("payment", "Payment Gateway"),
            ("logistics", "Logistics / 3PL"),
        ],
        string="System Type",
        required=True,
        default="marketplace",
    )
    base_url = fields.Char(
        string="Base URL",
        required=True,
        help="Use mock://ok or mock://fail for deterministic sandbox testing, or a live https:// endpoint.",
    )
    api_key = fields.Char(string="API Key")
    webhook_secret = fields.Char(string="Webhook HMAC Secret")
    timeout_seconds = fields.Integer(string="Timeout (s)", default=15)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "unique(code)", "Endpoint code must be unique."),
    ]


class KarsaIntegrationLog(models.Model):
    _name = "karsa.integration.log"
    _description = "Karsa Integration Audit Log"
    _order = "id desc"

    name = fields.Char(
        string="Log Reference",
        required=True,
        copy=False,
        readonly=True,
        default="New",
    )
    endpoint_id = fields.Many2one(
        comodel_name="karsa.integration.endpoint",
        string="Endpoint",
        ondelete="set null",
    )
    direction = fields.Selection(
        selection=[
            ("inbound", "Inbound"),
            ("outbound", "Outbound"),
        ],
        string="Direction",
        required=True,
        default="inbound",
    )
    reference = fields.Char(string="Reference")
    http_method = fields.Char(string="HTTP Method", default="POST")
    http_status = fields.Integer(string="HTTP Status")
    state = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("success", "Success"),
            ("failed", "Failed"),
            ("duplicate", "Duplicate"),
        ],
        string="Status",
        required=True,
        default="pending",
    )
    request_payload = fields.Text(string="Request Payload")
    response_payload = fields.Text(string="Response Payload")
    error_message = fields.Text(string="Error Message")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("karsa.integration.log")
                    or "New"
                )
        return super().create(vals_list)


class KarsaSyncJob(models.Model):
    _name = "karsa.sync.job"
    _description = "Karsa Outbound Sync Job"
    _order = "id desc"

    name = fields.Char(string="Job Name", required=True)
    endpoint_id = fields.Many2one(
        comodel_name="karsa.integration.endpoint",
        string="Target Endpoint",
        required=True,
        ondelete="cascade",
    )
    model_name = fields.Char(string="Source Model", required=True)
    res_id = fields.Integer(string="Record ID", required=True)
    event_type = fields.Selection(
        selection=[
            ("sale_confirmed", "Sales Order Confirmed"),
            ("delivery_done", "Delivery Validated"),
            ("stock_update", "Stock Snapshot Push"),
        ],
        string="Event Type",
        required=True,
    )
    payload_json = fields.Text(string="JSON Payload", required=True)
    state = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("done", "Done"),
            ("failed", "Failed"),
        ],
        string="Status",
        default="pending",
        required=True,
    )
    retry_count = fields.Integer(string="Retry Count", default=0)
    max_retries = fields.Integer(string="Max Retries", default=3)
    next_retry_at = fields.Datetime(string="Next Retry At")
    last_error = fields.Text(string="Last Error")

    def action_process_job(self):
        for job in self:
            if job.state == "done":
                continue
            job.state = "processing"
            endpoint = job.endpoint_id
            url = (endpoint.base_url or "").strip()
            http_status = 0
            response_text = ""
            error_msg = ""
            succeeded = False

            try:
                if url.startswith("mock://ok"):
                    http_status = 200
                    response_text = json.dumps({"mock": True, "status": "accepted"})
                    succeeded = True
                elif url.startswith("mock://fail"):
                    http_status = 503
                    response_text = json.dumps(
                        {"mock": True, "error": "Service Unavailable"}
                    )
                    error_msg = "Simulated 503 Service Unavailable from mock://fail"
                else:
                    headers = {"Content-Type": "application/json"}
                    if endpoint.api_key:
                        headers["X-API-Key"] = endpoint.api_key
                    resp = requests.post(
                        url,
                        data=job.payload_json or "{}",
                        headers=headers,
                        timeout=endpoint.timeout_seconds or 15,
                    )
                    http_status = resp.status_code
                    response_text = resp.text[:4000]
                    if 200 <= resp.status_code < 300:
                        succeeded = True
                    else:
                        error_msg = f"HTTP {resp.status_code}: {resp.text[:500]}"
            except Exception as exc:
                error_msg = str(exc)

            self.env["karsa.integration.log"].sudo().create(
                {
                    "endpoint_id": endpoint.id,
                    "direction": "outbound",
                    "reference": job.name,
                    "http_method": "POST",
                    "http_status": http_status,
                    "state": "success" if succeeded else "failed",
                    "request_payload": job.payload_json,
                    "response_payload": response_text,
                    "error_message": error_msg or False,
                }
            )

            if succeeded:
                job.write(
                    {
                        "state": "done",
                        "last_error": False,
                        "next_retry_at": False,
                    }
                )
            else:
                new_retry = job.retry_count + 1
                if new_retry >= job.max_retries:
                    job.write(
                        {
                            "state": "failed",
                            "retry_count": new_retry,
                            "last_error": error_msg,
                            "next_retry_at": False,
                        }
                    )
                else:
                    backoff = fields.Datetime.now() + timedelta(minutes=5 * new_retry)
                    job.write(
                        {
                            "state": "pending",
                            "retry_count": new_retry,
                            "last_error": error_msg,
                            "next_retry_at": backoff,
                        }
                    )

    @api.model
    def _cron_process_pending_jobs(self, limit=50):
        now = fields.Datetime.now()
        jobs = self.search(
            [
                ("state", "=", "pending"),
                "|",
                ("next_retry_at", "=", False),
                ("next_retry_at", "<=", now),
            ],
            limit=limit,
            order="id asc",
        )
        jobs.action_process_job()


def post_init_seed_omnichannel(env):
    """Seed production-style marketplace & WMS integration endpoints and sample logs."""
    Endpoint = env["karsa.integration.endpoint"].sudo()
    if Endpoint.search([("code", "=", "SHOPEE_ID")], limit=1):
        return

    shopee = Endpoint.create(
        {
            "name": "Shopee Indonesia Official Store",
            "code": "SHOPEE_ID",
            "system_type": "marketplace",
            "base_url": "mock://ok",
            "api_key": "karsa-shopee-dev-key",
            "webhook_secret": "karsa-shopee-hmac-secret",
        }
    )
    Endpoint.create(
        {
            "name": "Tokopedia Official Store",
            "code": "TOKOPEDIA_OS",
            "system_type": "marketplace",
            "base_url": "mock://ok",
            "api_key": "karsa-tokped-dev-key",
            "webhook_secret": "karsa-tokped-hmac-secret",
        }
    )
    wms = Endpoint.create(
        {
            "name": "Qianyi Warehouse Sync (WMS)",
            "code": "QIANYI_WMS",
            "system_type": "wms",
            "base_url": "mock://ok",
            "api_key": "karsa-wms-dev-key",
        }
    )

    Log = env["karsa.integration.log"].sudo()
    Log.create(
        {
            "endpoint_id": shopee.id,
            "direction": "inbound",
            "reference": "SHP-2026-990124",
            "http_method": "POST",
            "http_status": 201,
            "state": "success",
            "request_payload": json.dumps({"external_order_id": "SHP-2026-990124", "sku": "KRS-CALM-50", "qty": 4}),
            "response_payload": json.dumps({"status": "created"}),
        }
    )
    Log.create(
        {
            "endpoint_id": wms.id,
            "direction": "outbound",
            "reference": "SO Confirm -> QIANYI_WMS",
            "http_method": "POST",
            "http_status": 200,
            "state": "success",
            "request_payload": json.dumps({"event": "sale_confirmed", "warehouse": "DC-JKT"}),
            "response_payload": json.dumps({"mock": True, "status": "accepted"}),
        }
    )
