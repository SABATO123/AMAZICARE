"""A small, privacy-conscious clinic appointment availability demo."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_NAME = os.environ.get("APP_NAME", "AmaziCare")
PORT = int(os.environ.get("PORT", "8080"))
ROOT = Path(__file__).resolve().parent
SLOTS = [
    {"clinic": "Riverside Community Clinic", "service": "General check-up",
     "date": "2026-12-07", "time": "09:30", "availability": "available"},
    {"clinic": "Riverside Community Clinic", "service": "Vaccination",
     "date": "2026-12-07", "time": "11:00", "availability": "available"},
    {"clinic": "Hillview Health Centre", "service": "General check-up",
     "date": "2026-12-08", "time": "14:15", "availability": "limited"},
]


class AmaziCareHandler(BaseHTTPRequestHandler):
    server_version = "AmaziCare/1.0"
    sys_version = ""

    def _send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "object-src 'none'; base-uri 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/health":
            body = json.dumps({
                "status": "ok",
                "service": APP_NAME,
                "demo_data": True,
            }).encode()
            self._send(200, "application/json; charset=utf-8", body)
        elif self.path == "/api/appointments":
            self._send(
                200,
                "application/json; charset=utf-8",
                json.dumps({"appointments": SLOTS}).encode(),
            )
        elif self.path in {"/", "/styles.css", "/app.js"}:
            asset = {
                "/": "index.html",
                "/styles.css": "styles.css",
                "/app.js": "app.js",
            }[self.path]
            content_type = {
                "/": "text/html; charset=utf-8",
                "/styles.css": "text/css; charset=utf-8",
                "/app.js": "text/javascript; charset=utf-8",
            }[self.path]
            self._send(
                200,
                content_type,
                (ROOT / asset).read_bytes(),
            )
        else:
            self._send(404, "application/json; charset=utf-8",
                       b'{"error":"not found"}')

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


def create_server(address=("0.0.0.0", PORT)):
    return ThreadingHTTPServer(address, AmaziCareHandler)


def main():
    server = create_server()
    print("%s listening on %s:%s" % (APP_NAME, *server.server_address), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down AmaziCare", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
