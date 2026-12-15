import unittest
from fastapi.testclient import TestClient

from main import app


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_home_serves_game_html(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))
        self.assertIn("Word Galaxy", response.text)

    def test_main_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("ok"), True)

    def test_bridge_health(self):
        response = self.client.get("/bridge/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("ok"), True)


if __name__ == "__main__":
    unittest.main()
