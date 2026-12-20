import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import ShopHandler


class ShopHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), ShopHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health_endpoint(self):
        with urlopen(f"{self.base_url}/healthz") as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(json.load(response)["service"], "shop")

    def test_demo_ui_and_products(self):
        with urlopen(self.base_url) as response:
            self.assertIn(b"DEMO STORE", response.read())
        with urlopen(f"{self.base_url}/api/products") as response:
            self.assertEqual(len(json.load(response)), 3)

    def test_order_is_simulated(self):
        request = Request(
            f"{self.base_url}/api/orders",
            data=json.dumps({"productId": "mug"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            payload = json.load(response)
            self.assertEqual(response.status, 201)
            self.assertEqual(payload["status"], "simulated")
            self.assertEqual(payload["total"], 12.5)

    def test_unknown_product_is_rejected(self):
        request = Request(
            f"{self.base_url}/api/orders",
            data=json.dumps({"productId": "not-a-product"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
