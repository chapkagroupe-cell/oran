"""
Mezos Academy - landing page server.

- Serves index.html and logo.jpg
- Receives the form on POST /api/register and forwards it to a Telegram bot
- Uses only the Python standard library (no pip install needed)

Run:  python server.py
Open: http://localhost:8000
"""

import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

# ====================== FILL THESE TWO VALUES ======================
BOT_TOKEN = "PUT_YOUR_BOT_TOKEN_HERE"
CHAT_ID = "PUT_YOUR_CHAT_ID_HERE"
# ===================================================================

PORT = int(os.environ.get("PORT", 8000))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Only these files can be downloaded from the server
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/logo.jpg": ("logo.jpg", "image/jpeg"),
}


def send_to_telegram(text):
    """Send a plain text message to the configured chat."""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = json.dumps({"chat_id": CHAT_ID, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status == 200


def clean(value, limit=100):
    """Convert to a short single-line string."""
    return str(value or "").replace("\n", " ").strip()[:limit]


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        # Allows the page to call this server even if it is hosted on another domain
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

    def _json(self, code, body):
        raw = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        entry = STATIC_FILES.get(self.path.split("?")[0])
        if not entry:
            self.send_error(404)
            return
        filename, mime = entry
        try:
            with open(os.path.join(BASE_DIR, filename), "rb") as f:
                content = f.read()
        except FileNotFoundError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if self.path != "/api/register":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 10_000:
                raise ValueError("payload too large")
            data = json.loads(self.rfile.read(length))
        except Exception:
            self._json(400, {"ok": False, "error": "bad request"})
            return

        nom = clean(data.get("nom"))
        prenom = clean(data.get("prenom"))
        tel = clean(data.get("tel"), 20)
        bac = clean(data.get("bac"), 10)
        formation = clean(data.get("formation"))

        # Basic server-side check (the page already validates too)
        if not (nom and prenom and tel and bac and formation):
            self._json(400, {"ok": False, "error": "missing fields"})
            return

        message = (
            "Nouvelle inscription - Mezos Academy\n\n"
            f"Nom: {nom}\n"
            f"Prenom: {prenom}\n"
            f"Telephone: {tel}\n"
            f"Baccalaureat: {bac}\n"
            f"Formation: {formation}"
        )

        try:
            send_to_telegram(message)
        except Exception as exc:
            print("Telegram error:", exc)
            self._json(502, {"ok": False, "error": "telegram failed"})
            return

        self._json(200, {"ok": True})


if __name__ == "__main__":
    print(f"Server running on http://localhost:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
