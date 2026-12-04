import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from app.server import create_server


class AmaziCareHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(("127.0.0.1", 0))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_health_is_healthy_and_identifies_demo_data(self):
        with urlopen(self.base_url + "/api/health") as response:
            body = json.load(response)
            self.assertEqual(response.status, 200)
            self.assertEqual(body["status"], "ok")
            self.assertTrue(body["demo_data"])
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_appointments_are_synthetic_and_have_expected_fields(self):
        with urlopen(self.base_url + "/api/appointments") as response:
            slots = json.load(response)["appointments"]
        self.assertEqual(len(slots), 3)
        self.assertEqual(
            set(slots[0]),
            {"clinic", "service", "date", "time", "availability"},
        )

    def test_homepage_is_served(self):
        with urlopen(self.base_url + "/") as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"AmaziCare", response.read())
            self.assertIn("script-src 'self'", response.headers["Content-Security-Policy"])

    def test_static_assets_have_correct_content_types(self):
        for path, content_type in [
            ("/styles.css", "text/css"),
            ("/app.js", "text/javascript"),
        ]:
            with self.subTest(path=path), urlopen(self.base_url + path) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(content_type, response.headers["Content-Type"])

    def test_unknown_path_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/missing")
        self.assertEqual(error.exception.code, 404)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
