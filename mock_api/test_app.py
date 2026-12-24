import os
import unittest
from unittest.mock import patch

from app import app


class APITests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"MOCK_API_TOKEN": ""})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client = app.test_client()

    def test_health(self):
        self.assertEqual(self.client.get("/health").json["total_items"], 150)

    def test_pagination_filters(self):
        query = "/sites/MLA/search?q=Samsung+Galaxy+S25&condition=new&category=MLA1055&limit=50"
        seen = []
        for offset, size in [(0, 50), (50, 50), (100, 25), (150, 0)]:
            response = self.client.get(f"{query}&offset={offset}")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["X-Data-Source"], "mock-synthetic")
            self.assertEqual(response.json["paging"]["total"], 125)
            results = response.json["results"]
            self.assertEqual(len(results), size)
            self.assertTrue(all(x["condition"] == "new" for x in results))
            seen.extend(x["id"] for x in results)
        self.assertEqual(len(set(seen)), 125)

    def test_item_detail(self):
        result = self.client.get("/items/MLA-MOCK-0002")
        self.assertEqual(result.status_code, 200)
        self.assertIn("seller_id", result.json)
        self.assertIn("sold_quantity", result.json)
        self.assertIn("logistic_type", result.json["shipping"])
        self.assertEqual(self.client.get("/items/missing").status_code, 404)

    def test_currency(self):
        self.assertEqual(len(self.client.get("/currencies").json), 2)
        rate = self.client.get("/currency_conversions/search?from=ARS&to=USD")
        self.assertEqual(rate.json["rate"], 0.0008)
        self.assertEqual(self.client.get("/currency_conversions/search?from=ARS&to=BRL").status_code, 400)

    def test_invalid_pagination(self):
        for query in ["limit=51", "limit=0", "offset=-1", "limit=abc"]:
            self.assertEqual(self.client.get(f"/sites/MLA/search?{query}").status_code, 400)

    def test_optional_bearer(self):
        with patch.dict(os.environ, {"MOCK_API_TOKEN": "local-test"}):
            self.assertEqual(self.client.get("/currencies").status_code, 401)
            self.assertEqual(self.client.get("/currencies", headers={"Authorization": "Bearer local-test"}).status_code, 200)


if __name__ == "__main__":
    unittest.main()
