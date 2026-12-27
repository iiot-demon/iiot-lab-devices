"""Small internal HTTP API; fault/ground-truth endpoints require a token."""
import hmac
import json
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from pathlib import Path
from transport_tls import required_path, client_context, server_context

LOG = logging.getLogger(__name__)


def simulation_token():
    path = os.getenv("SIM_TOKEN_FILE")
    if path:
        value = Path(path).read_text().strip()
        if not value:
            raise RuntimeError("Empty simulation token file")
        return value
    if os.getenv("IIOT_TLS_REQUIRED") == "1":
        raise RuntimeError("SIM_TOKEN_FILE required")
    return os.getenv("SIM_TOKEN", "")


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
    directory = required_path("SIM_TLS_DIR")
    scheme = "https" if directory else "http"
    ctx = client_context(directory) if directory else None
    with urlopen(Request(f"{scheme}://{host}{path}", data=data, headers=headers),
                 timeout=timeout, context=ctx) as response:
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
    directory = required_path("SIM_TLS_DIR")
    if directory:
        server.socket = server_context(directory).wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def management_guard(headers, token):
    return authorized(headers.get("Authorization"), token)
