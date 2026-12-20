"""Small standard-library-only demo shop HTTP service."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

HOST = "0.0.0.0"
PORT = 8080
PRODUCTS = [
    {"id": "mug", "name": "Platform mug", "price": 12.50, "emoji": "☕"},
    {"id": "hoodie", "name": "GitOps hoodie", "price": 42.00, "emoji": "🧥"},
    {"id": "sticker", "name": "Ship-it stickers", "price": 4.00, "emoji": "🚀"},
]

PAGE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cloudy Shop · Demo Store</title>
  <style>
    :root{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:#14251f;background:#f5f7f3}
    *{box-sizing:border-box}body{margin:0}header{padding:24px max(24px,calc((100vw - 1080px)/2));display:flex;justify-content:space-between;align-items:center;background:#fff;border-bottom:1px solid #e6ebe4}
    .brand{font-weight:800;font-size:20px;letter-spacing:-.04em}.brand span{color:#16845b}.badge{font-size:12px;color:#08734d;background:#e4f6ed;padding:7px 11px;border-radius:20px;font-weight:700}
    main{max-width:1080px;margin:auto;padding:62px 24px}.eyebrow{text-transform:uppercase;letter-spacing:.16em;color:#16845b;font-weight:800;font-size:12px}.hero{display:flex;align-items:end;justify-content:space-between;gap:24px;margin-bottom:32px}h1{font-size:clamp(38px,7vw,68px);letter-spacing:-.065em;line-height:.98;margin:14px 0}.hero p{color:#66746d;max-width:420px;line-height:1.6;margin:0 0 5px}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:18px}.card{background:#fff;border:1px solid #e6ebe4;border-radius:20px;padding:22px;box-shadow:0 12px 30px #15291a08}.art{height:150px;display:grid;place-items:center;background:linear-gradient(140deg,#e7f6ec,#f7f1df);border-radius:14px;font-size:64px}.card h2{font-size:18px;margin:18px 0 5px}.card p{color:#758179;margin:0}.row{display:flex;justify-content:space-between;align-items:center;margin-top:22px}.price{font-weight:800;font-size:20px}button{border:0;border-radius:11px;background:#145d42;color:#fff;padding:11px 15px;font-weight:750;cursor:pointer}button:hover{background:#0d4932}#notice{min-height:26px;margin-top:24px;color:#16845b;font-weight:650}.note{font-size:13px;color:#77827c;margin-top:30px}
    @media(max-width:650px){main{padding-top:40px}.hero{display:block}.hero p{margin-top:12px}}
  </style>
</head>
<body>
  <header><div class="brand">cloudy<span>shop</span></div><div class="badge">DEMO STORE · NO REAL ORDERS</div></header>
  <main><div class="hero"><div><div class="eyebrow">A tiny store, running on Kubernetes</div><h1>Good things.<br>Simple checkout.</h1></div><p>A friendly storefront demo for the platform GitOps project. Add a sample item to preview the order flow.</p></div>
    <section class="grid" id="products" aria-label="Products"></section>
    <div id="notice" role="status" aria-live="polite"></div>
    <p class="note">Demo only: orders are simulated in memory. No real payment or personal data is collected.</p>
  </main>
<script>
async function loadProducts(){
  const response=await fetch('/api/products');
  const products=await response.json();
  document.querySelector('#products').innerHTML=products.map(item=>`<article class="card"><div class="art" aria-hidden="true">${item.emoji}</div><h2>${item.name}</h2><p>Platform team favourite</p><div class="row"><span class="price">$${item.price.toFixed(2)}</span><button onclick="order('${item.id}')">Add to demo order</button></div></article>`).join('');
}
async function order(productId){
  const notice=document.querySelector('#notice');notice.textContent='Placing demo order…';
  const response=await fetch('/api/orders',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({productId})});
  const result=await response.json();notice.textContent=response.ok?`Order ${result.orderId} confirmed — ${result.product} · $${result.total.toFixed(2)} (simulated)`:result.error;
}
loadProducts().catch(()=>document.querySelector('#notice').textContent='The demo shop is starting up. Refresh in a moment.');
</script>
</body></html>"""


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class ShopHandler(BaseHTTPRequestHandler):
    server_version = "CloudyShop/1.0"

    def do_GET(self) -> None:  # noqa: N802 - standard library handler API
        if self.path == "/healthz":
            json_response(self, 200, {"status": "ok", "service": "shop"})
        elif self.path == "/api/products":
            json_response(self, 200, PRODUCTS)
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
        if self.path != "/api/orders":
            json_response(self, 404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                raise ValueError("Invalid request size")
            request = json.loads(self.rfile.read(length))
            product = next((item for item in PRODUCTS if item["id"] == request.get("productId")), None)
            if product is None:
                raise ValueError("Choose a valid demo product")
        except (ValueError, json.JSONDecodeError, AttributeError):
            json_response(self, 400, {"error": "Invalid demo order"})
            return
        json_response(self, 201, {
            "orderId": "DEMO-" + product["id"].upper(),
            "product": product["name"],
            "total": product["price"],
            "status": "simulated",
        })

    def log_message(self, _format: str, *_args: object) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), ShopHandler)
    print(f"Shop demo listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
