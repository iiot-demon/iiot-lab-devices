"""Camera, environment/ventilation and energy endpoints; one process per device."""
import argparse
import logging
import os
import threading
import time
from dataclasses import asdict
from sim_http import start_http, request_json, management_guard, simulation_token
from telemetry import Publisher
from world import Camera, Environment, Energy

LOG = logging.getLogger("iot-device")


def physical(name, token):
    return request_json(name + os.getenv("SIM_HOST_SUFFIX", "") + ":8000",
                        "/physical", token=token, timeout=0.7)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("camera", "environment", "energy"))
    parser.add_argument("--device-id")
    parser.add_argument("--period", type=float, default=2.0)
    parser.add_argument("--http-port", type=int, default=8000)
    args = parser.parse_args()
    if not 0.2 <= args.period <= 60:
        parser.error("period must be between 0.2 and 60 seconds")
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    token = simulation_token()
    kind = args.kind
    name = args.device_id or kind + "-01"
    model = {"camera": Camera, "environment": Environment, "energy": Energy}[kind]()
    lock = threading.RLock()
    publisher = Publisher(name, kind)
    observed = {}
    actual_inputs = {"heater": False, "fan": 0.45, "inputs_valid": False}

    def dispatch(method, path, body, headers):
        with lock:
            if path in ("/truth", "/fault", "/physical") and not management_guard(headers, token):
                return 403, {"error": "management authentication required"}
            if method == "GET" and path == "/health":
                return 200, {"name": name, "status": "ok"}
            if method == "GET" and path == "/truth":
                return 200, {"name": name, **asdict(model), "last_observation": observed}
            if method == "GET" and path == "/physical":
                if kind == "camera":
                    return 200, {"people": model.people}
                if kind == "environment":
                    return 200, {"fan": model.fan}
                return 404, {"error": "no physical endpoint"}
            if method == "POST" and path == "/fault":
                model.configure(body)
                return 200, {"ok": True, **asdict(model)}
            return 404, {"error": "not found"}

    server = start_http(args.http_port, dispatch)
    try:
        while True:
            started = time.monotonic()
            if kind == "environment":
                try:
                    people = physical("camera", token)["people"]
                    valid = True
                except Exception:
                    people, valid = None, False
                with lock:
                    if valid:
                        model.people = people
                    model.people_valid = valid
                    model.step(args.period)
                    observed = model.observe()
            elif kind == "energy":
                try:
                    heater = bool(physical("heater", token)["enabled"])
                    fan = float(physical("environment", token)["fan"])
                    actual_inputs = {"heater": heater, "fan": fan, "inputs_valid": True}
                except Exception:
                    actual_inputs["inputs_valid"] = False
                with lock:
                    observed = model.step(args.period, actual_inputs["heater"], actual_inputs["fan"])
                    observed["inputs_valid"] = actual_inputs["inputs_valid"]
            else:
                with lock:
                    observed = model.observe()
            with lock:
                publisher.emit(observed, online=model.mode != "offline",
                               frozen=model.mode == "frozen")
            time.sleep(max(0, args.period - (time.monotonic() - started)))
    finally:
        publisher.close()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
