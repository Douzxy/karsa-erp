import hashlib
import hmac
import json

from odoo import http
from odoo.http import request


class KarsaApiV1Controller(http.Controller):
    def _authenticate_endpoint(self, api_key):
        if not api_key:
            return None
        endpoints = (
            request.env["karsa.integration.endpoint"]
            .sudo()
            .search([("active", "=", True)])
        )
        for ep in endpoints:
            if ep.api_key and hmac.compare_digest(ep.api_key, api_key):
                return ep
        return None

    def _verify_hmac(self, raw_body, signature_header, secret):
        if not signature_header or not secret:
            return False
        sig = signature_header.strip()
        if sig.startswith("sha256="):
            sig = sig[len("sha256="):]
        expected = hmac.new(
            secret.encode("utf-8"), raw_body, hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, sig)

    def _log_inbound(
        self,
        endpoint,
        reference,
        http_method,
        http_status,
        state,
        req_payload,
        resp_payload,
        error_msg=False,
    ):
        request.env["karsa.integration.log"].sudo().create(
            {
                "endpoint_id": endpoint.id if endpoint else False,
                "direction": "inbound",
                "reference": reference,
                "http_method": http_method,
                "http_status": http_status,
                "state": state,
                "request_payload": req_payload,
                "response_payload": json.dumps(resp_payload),
                "error_message": error_msg,
            }
        )

    @http.route(
        "/api/v1/karsa/health",
        type="http",
        auth="public",
        methods=["GET"],
        csrf=False,
    )
    def health(self, **kwargs):
        return request.make_json_response(
            {"status": "ok", "product": "Karsa ERP", "version": "18.0.1.0.0"},
            status=200,
        )

    @http.route(
        "/api/v1/karsa/inventory/stock",
        type="http",
        auth="public",
        methods=["GET"],
        csrf=False,
    )
    def get_stock(self, **kwargs):
        api_key = request.httprequest.headers.get("X-API-Key")
        endpoint = self._authenticate_endpoint(api_key)
        if not endpoint:
            return request.make_json_response(
                {"error": "Unauthorized: invalid or missing X-API-Key"},
                status=401,
            )

        domain = [("default_code", "!=", False)]
        sku = kwargs.get("sku")
        if sku:
            domain = [("default_code", "=", sku)]

        products = (
            request.env["product.product"]
            .sudo()
            .search(domain, limit=100, order="id asc")
        )
        items = [
            {
                "sku": p.default_code,
                "name": p.display_name,
                "qty_available": p.qty_available,
                "virtual_available": p.virtual_available,
            }
            for p in products
        ]
        return request.make_json_response(
            {"count": len(items), "items": items},
            status=200,
        )

    @http.route(
        "/api/v1/karsa/webhooks/orders",
        type="http",
        auth="public",
        methods=["POST"],
        csrf=False,
    )
    def webhook_orders(self, **kwargs):
        raw_body = request.httprequest.get_data() or b""
        raw_text = raw_body.decode("utf-8", errors="replace")

        api_key = request.httprequest.headers.get("X-API-Key")
        endpoint = self._authenticate_endpoint(api_key)
        if not endpoint:
            return request.make_json_response(
                {"error": "Unauthorized: invalid or missing X-API-Key"},
                status=401,
            )

        if endpoint.webhook_secret:
            sig = request.httprequest.headers.get("X-Signature")
            if not self._verify_hmac(raw_body, sig, endpoint.webhook_secret):
                resp = {"error": "Unauthorized: invalid HMAC X-Signature"}
                self._log_inbound(
                    endpoint,
                    "webhooks/orders",
                    "POST",
                    401,
                    "failed",
                    raw_text,
                    resp,
                    "Invalid HMAC signature",
                )
                return request.make_json_response(resp, status=401)

        try:
            data = json.loads(raw_text)
        except (ValueError, TypeError):
            resp = {"error": "Bad Request: invalid JSON payload"}
            self._log_inbound(
                endpoint,
                "webhooks/orders",
                "POST",
                400,
                "failed",
                raw_text,
                resp,
                "Invalid JSON",
            )
            return request.make_json_response(resp, status=400)

        ext_order_id = (data.get("external_order_id") or "").strip()
        customer_name = (data.get("customer_name") or "").strip()
        lines_data = data.get("lines")

        if (
            not ext_order_id
            or not customer_name
            or not isinstance(lines_data, list)
            or not lines_data
        ):
            resp = {
                "error": "Bad Request: external_order_id, customer_name, and non-empty lines are required"
            }
            self._log_inbound(
                endpoint,
                ext_order_id or "webhooks/orders",
                "POST",
                400,
                "failed",
                raw_text,
                resp,
                "Missing required fields",
            )
            return request.make_json_response(resp, status=400)

        SaleOrder = request.env["sale.order"].sudo()
        existing = SaleOrder.search(
            [("karsa_external_order_id", "=", ext_order_id)], limit=1
        )
        if existing:
            resp = {
                "status": "duplicate",
                "sale_order_id": existing.id,
                "sale_order_name": existing.name,
            }
            self._log_inbound(
                endpoint,
                ext_order_id,
                "POST",
                200,
                "duplicate",
                raw_text,
                resp,
            )
            return request.make_json_response(resp, status=200)

        Product = request.env["product.product"].sudo()
        order_lines = []
        for item in lines_data:
            sku = (item.get("sku") or "").strip()
            qty = item.get("qty", 1.0)
            price_unit = item.get("price_unit")
            if not sku or not isinstance(qty, (int, float)) or qty <= 0:
                resp = {
                    "error": "Bad Request: each line must have valid sku and positive qty"
                }
                self._log_inbound(
                    endpoint,
                    ext_order_id,
                    "POST",
                    400,
                    "failed",
                    raw_text,
                    resp,
                    "Invalid line payload",
                )
                return request.make_json_response(resp, status=400)

            product = Product.search([("default_code", "=", sku)], limit=1)
            if not product:
                resp = {"error": f"Unknown SKU: {sku}"}
                self._log_inbound(
                    endpoint,
                    ext_order_id,
                    "POST",
                    422,
                    "failed",
                    raw_text,
                    resp,
                    f"Unknown SKU: {sku}",
                )
                return request.make_json_response(resp, status=422)

            line_vals = {
                "product_id": product.id,
                "product_uom_qty": float(qty),
            }
            if price_unit is not None:
                line_vals["price_unit"] = float(price_unit)
            order_lines.append((0, 0, line_vals))

        Partner = request.env["res.partner"].sudo()
        customer_email = (data.get("customer_email") or "").strip()
        partner = False
        if customer_email:
            partner = Partner.search([("email", "=", customer_email)], limit=1)
        if not partner:
            partner = Partner.search([("name", "=", customer_name)], limit=1)
        if not partner:
            partner = Partner.create(
                {
                    "name": customer_name,
                    "email": customer_email or False,
                    "karsa_channel": "ecommerce",
                }
            )

        order = SaleOrder.create(
            {
                "partner_id": partner.id,
                "karsa_external_order_id": ext_order_id,
                "karsa_external_channel": data.get("channel") or endpoint.code,
                "order_line": order_lines,
            }
        )
        resp = {
            "status": "created",
            "sale_order_id": order.id,
            "sale_order_name": order.name,
        }
        self._log_inbound(
            endpoint,
            ext_order_id,
            "POST",
            201,
            "success",
            raw_text,
            resp,
        )
        return request.make_json_response(resp, status=201)
