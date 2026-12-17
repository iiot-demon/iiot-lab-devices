"""Research-only console. Never publish this service on an operational network."""
import logging
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from sim_http import start_http, management_guard, request_json

DEVICES = ("temperature", "level", "heater", "valve", "camera", "environment", "energy")
LOG = logging.getLogger("management")


def main():
    logging.basicConfig(level=logging.INFO)
    token = os.getenv("SIM_TOKEN", "")
    if not token and os.getenv("SIM_LOCAL_UNAUTHENTICATED") != "1":
        raise SystemExit("SIM_TOKEN is required outside local unauthenticated mode")
    suffix = os.getenv("SIM_HOST_SUFFIX", "")
    html = Path(__file__).with_name("dashboard.html").read_text()
    if not token:
        html = html.replace('<label for="token">Management token</label><input id="token" type="password" autocomplete="off">', "")

    def dispatch(method, path, body, headers):
        if method == "GET" and path == "/":
            return 200, html
        if not management_guard(headers, token):
            return 403, {"error": "management authentication required"}
        parts = path.strip("/").split("/")
        if len(parts) != 3 or parts[0] != "api" or parts[1] not in DEVICES:
            return 404, {"error": "unknown device"}
        name, action = parts[1:]
        host = name + suffix + ":8000"
        try:
            if method == "GET" and action == "truth":
                return 200, request_json(host, "/truth", token=token)
            if method == "POST" and action == "fault":
                result = request_json(host, "/fault", body, token=token)
                LOG.info("experiment_event device=%s requested=%s", name, body)
                return 200, result
        except HTTPError as exc:
            return exc.code, {"error": "device rejected request"}
        except (URLError, TimeoutError, OSError):
            return 503, {"error": "device unavailable"}
        return 404, {"error": "not found"}

    server = start_http(int(os.getenv("MANAGEMENT_PORT", "8080")), dispatch,
                        bind=os.getenv("MANAGEMENT_BIND", "127.0.0.1"))
    try:
        threading_event = __import__("threading").Event()
        threading_event.wait()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
