"""Small internal HTTP API; token checks are optional for a local lab."""
import hmac
import json
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

LOG = logging.getLogger(__name__)


def authorized(header, token):
    return bool(token) and hmac.compare_digest(
        (header or "").encode(), ("Bearer " + token).encode())


def request_json(host, path, body=None, token=None, timeout=1.5):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, allow_nan=False).encode()
    with urlopen(Request(f"http://{host}{path}", data=data, headers=headers),
                 timeout=timeout) as response:
        return json.load(response)


def start_http(port, dispatch, bind=None):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.handle_request("GET")

        def do_POST(self):
            self.handle_request("POST")

        def handle_request(self, method):
            try:
                body = {}
                if method == "POST":
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 8192:
                        raise ValueError("invalid content length")
                    body = json.loads(self.rfile.read(size))
                    if not isinstance(body, dict):
                        raise ValueError("expected JSON object")
                status, result = dispatch(method, self.path, body, self.headers)
            except (ValueError, KeyError, TypeError) as exc:
                status, result = 400, {"error": str(exc)}
            except Exception:
                LOG.exception("HTTP dispatch failed")
                status, result = 500, {"error": "internal error"}
            if isinstance(result, str):
                payload, content_type = result.encode(), "text/html; charset=utf-8"
            else:
                payload = json.dumps(result, allow_nan=False).encode()
                content_type = "application/json"
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, fmt, *args):
            LOG.debug(fmt, *args)

    server = ThreadingHTTPServer((bind or os.getenv("SIM_HTTP_BIND", "0.0.0.0"), port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def management_guard(headers, token):
    return (not token and os.getenv("SIM_LOCAL_UNAUTHENTICATED") == "1") or authorized(headers.get("Authorization"), token)
