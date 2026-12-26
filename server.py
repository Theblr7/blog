import hmac
import json
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_hex
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"
SESSION_SECONDS = 8 * 60 * 60


def read_env():
    values = {}
    if not ENV_PATH.exists():
        return values
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


ENV = read_env()
USERNAME = ENV.get("BLOG_ID")
PASSWORD = ENV.get("BLOG_PASSWORD")
SESSION_SECRET = PASSWORD or token_hex(32)


class BlogHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def is_authenticated(self):
        cookie = self.headers.get("Cookie", "")
        for part in cookie.split(";"):
            name, separator, value = part.strip().partition("=")
            if separator and name == "blog_session":
                try:
                    timestamp_text, nonce, signature = value.rsplit(".", 2)
                    timestamp = int(timestamp_text)
                    payload = f"{timestamp_text}.{nonce}"
                    expected = hmac.new(
                        SESSION_SECRET.encode("utf-8"),
                        payload.encode("utf-8"),
                        "sha256"
                    ).hexdigest()
                    if hmac.compare_digest(signature, expected):
                        return time.time() - timestamp < SESSION_SECONDS
                except (ValueError, TypeError):
                    return False
        return False

    def send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        path = urlparse(self.path).path

        if path == "/api/login":
            if not USERNAME or not PASSWORD:
                self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Login is not configured."})
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, ValueError):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request."})
                return

            supplied_username = str(body.get("username", ""))
            supplied_password = str(body.get("password", ""))
            username_matches = hmac.compare_digest(supplied_username, USERNAME)
            password_matches = hmac.compare_digest(supplied_password, PASSWORD)
            if not (username_matches and password_matches):
                self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Invalid credentials."})
                return

            timestamp = str(int(time.time()))
            nonce = token_hex(24)
            payload = f"{timestamp}.{nonce}"
            signature = hmac.new(
                SESSION_SECRET.encode("utf-8"),
                payload.encode("utf-8"),
                "sha256"
            ).hexdigest()
            token = f"{payload}.{signature}"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Set-Cookie", f"blog_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800")
            self.end_headers()
            self.wfile.write(b'{"admin":true}')
            return

        if path == "/api/logout":
            self.send_response(HTTPStatus.OK)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Set-Cookie", "blog_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
            self.end_headers()
            return

        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/session":
            self.send_json(HTTPStatus.OK, {"admin": self.is_authenticated()})
            return
        super().do_GET()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 3000), BlogHandler)
    print("Blog running at http://localhost:3000")
    server.serve_forever()
