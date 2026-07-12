from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
from os import getenv
from urllib.parse import urlsplit

from dotenv import load_dotenv

load_dotenv()


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        if parsed.path != "/auth/google/callback":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not found")
            return

        frontend_url = getenv("STREAMLIT_FRONTEND_URL", "http://localhost:5173").rstrip("/")
        redirect_to = f"{frontend_url}/"
        if parsed.query:
            redirect_to = f"{redirect_to}?{parsed.query}"

        self.send_response(302)
        self.send_header("Location", redirect_to)
        self.end_headers()

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    port = int(getenv("OAUTH_CALLBACK_PORT", "4000"))
    server = HTTPServer(("localhost", port), OAuthCallbackHandler)
    print(f"OAuth callback bridge listening on http://localhost:{port}/auth/google/callback")
    server.serve_forever()


if __name__ == "__main__":
    main()
