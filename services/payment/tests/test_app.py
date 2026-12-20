import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import PaymentHandler


class PaymentHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), PaymentHandler)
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
            self.assertEqual(json.load(response)["service"], "payment")

    def test_demo_ui(self):
        with urlopen(self.base_url) as response:
            page = response.read()
            self.assertIn(b"PAYMENT SANDBOX", page)
            self.assertIn(b"No card or bank details requested", page)

    def test_payment_is_simulated(self):
        request = Request(
            f"{self.base_url}/api/payments",
            data=json.dumps({"orderId": "DEMO-ORDER-001", "amount": 12.5}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            payload = json.load(response)
            self.assertEqual(response.status, 200)
            self.assertEqual(payload["status"], "approved_demo")
            self.assertFalse(payload["realTransaction"])
            self.assertEqual(payload["amount"], 12.5)

    def test_invalid_amount_is_rejected(self):
        request = Request(
            f"{self.base_url}/api/payments",
            data=json.dumps({"orderId": "DEMO-1", "amount": -1}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
