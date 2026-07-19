# GEÇİCİ DOSYA — Faz 4'te (Backend Temeli) gerçek FastAPI uygulaması ile değiştirilecek ve silinecek.
# Bkz. CLAUDE.md "Docker Kuralı". Sadece Faz 3 Docker altyapısının ayakta olduğunu doğrulamak içindir.
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = json.dumps({"status": "ok", "phase": 3}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), HealthCheckHandler).serve_forever()
