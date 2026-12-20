"""Small standard-library-only simulated payment HTTP service."""

from __future__ import annotations

import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

HOST = "0.0.0.0"
PORT = 8080
PAGE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cloudy Pay · Demo Payments</title>
  <style>
    :root{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:#17233b;background:#f4f6fb}
    *{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 75% 5%,#e0e9ff 0,transparent 36%),#f4f6fb}
    header{padding:24px max(24px,calc((100vw - 1060px)/2));display:flex;justify-content:space-between;align-items:center;background:#fff;border-bottom:1px solid #e8ebf3}.brand{font-weight:850;font-size:20px;letter-spacing:-.04em}.brand span{color:#5269da}.badge{font-size:12px;color:#4258c5;background:#edf0ff;padding:7px 11px;border-radius:20px;font-weight:750}
    main{max-width:1060px;margin:auto;padding:62px 24px;display:grid;grid-template-columns:1fr .85fr;gap:46px;align-items:center}.eyebrow{text-transform:uppercase;letter-spacing:.15em;color:#5269da;font-weight:800;font-size:12px}h1{font-size:clamp(40px,6vw,66px);letter-spacing:-.065em;line-height:1;margin:14px 0 18px}.intro{color:#69748c;line-height:1.7;max-width:460px}.points{list-style:none;padding:0;margin:30px 0}.points li{margin:14px 0;color:#43506b}.points li::before{content:'✓';color:#5269da;font-weight:900;margin-right:10px}
    .panel{background:#fff;border:1px solid #e7eaf2;border-radius:23px;padding:27px;box-shadow:0 24px 70px #1f31520f}.panel h2{margin:0 0 7px;font-size:22px;letter-spacing:-.03em}.muted{color:#7b859b;font-size:14px;margin:0 0 24px}.field{display:block;font-size:13px;font-weight:750;margin:17px 0 8px}.input{width:100%;border:1px solid #dfe4ef;border-radius:11px;padding:13px 14px;font:inherit;color:#17233b;background:#fff}.input:focus{outline:3px solid #5269da22;border-color:#5269da}button{width:100%;border:0;border-radius:11px;background:#5269da;color:white;padding:14px;font:inherit;font-weight:800;margin-top:22px;cursor:pointer}button:hover{background:#4055c1}#result{min-height:28px;margin-top:18px;font-weight:700;color:#27795a}.disclaimer{font-size:12px;color:#8992a5;line-height:1.55;margin-top:19px}.lock{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:10px;background:#edf0ff;margin-bottom:16px}
    @media(max-width:750px){main{grid-template-columns:1fr;padding-top:40px;gap:20px}}
  </style>
</head>
<body>
  <header><div class="brand">cloudy<span>pay</span></div><div class="badge">PAYMENT SANDBOX</div></header>
  <main><section><div class="eyebrow">A safe payment demo</div><h1>Checkout,<br>without the risk.</h1><p class="intro">See how a payment service fits into the platform. This sandbox simulates an approval and never processes a real transaction.</p><ul class="points"><li>No card or bank details requested</li><li>Temporary demo reference generated per request</li><li>Health and JSON APIs for service demos</li></ul></section>
    <section class="panel"><div class="lock">🔒</div><h2>Simulate a payment</h2><p class="muted">Use a demo order ID and amount only.</p><label class="field" for="order">Demo order reference</label><input class="input" id="order" value="DEMO-ORDER-001" maxlength="64"><label class="field" for="amount">Amount (USD)</label><input class="input" id="amount" type="number" min="0.01" max="100000" step="0.01" value="12.50"><button onclick="simulate()">Simulate approval</button><div id="result" role="status" aria-live="polite"></div><p class="disclaimer">Demo only. Do not enter payment credentials or real personal information. No payment network is connected.</p></section>
  </main>
<script>
async function simulate(){
  const result=document.querySelector('#result');result.textContent='Simulating…';
  const response=await fetch('/api/payments',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({orderId:document.querySelector('#order').value,amount:Number(document.querySelector('#amount').value),currency:'USD'})});
  const body=await response.json();result.textContent=response.ok?`Approved (simulated) · ${body.transactionId}`:body.error;
}
</script>
</body></html>"""


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class PaymentHandler(BaseHTTPRequestHandler):
    server_version = "CloudyPayDemo/1.0"

    def do_GET(self) -> None:  # noqa: N802 - standard library handler API
        if self.path == "/healthz":
            json_response(self, 200, {"status": "ok", "service": "payment"})
        elif self.path in {"/", "/index.html"}:
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            json_response(self, 404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802 - standard library handler API
        if self.path != "/api/payments":
            json_response(self, 404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                raise ValueError("Invalid request size")
            request = json.loads(self.rfile.read(length))
            order_id = request.get("orderId")
            amount = request.get("amount")
            currency = request.get("currency", "USD")
            if not isinstance(order_id, str) or not order_id.strip() or len(order_id) > 64:
                raise ValueError("Invalid demo order")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not 0 < amount <= 100000:
                raise ValueError("Amount must be greater than 0 and no more than 100000")
            if currency != "USD":
                raise ValueError("Only USD is supported by this demo")
        except (ValueError, json.JSONDecodeError, AttributeError):
            json_response(self, 400, {"error": "Enter a valid demo order and amount"})
            return
        json_response(self, 200, {
            "status": "approved_demo",
            "transactionId": "DEMO-" + uuid.uuid4().hex[:12].upper(),
            "orderId": order_id.strip(),
            "amount": round(float(amount), 2),
            "currency": currency,
            "realTransaction": False,
        })

    def log_message(self, _format: str, *_args: object) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), PaymentHandler)
    print(f"Payment demo listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
