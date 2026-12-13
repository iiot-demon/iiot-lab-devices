"""Generic virtual Modbus TCP device (PyModbus 3.11.x).

Sensors expose input register 0 (FC04). The plant simulator updates the
read-only sensor measurement using a private HTTP POST /value endpoint.
Actuators accept coil 0 writes (FC05) and expose it for reads (FC01).
"""

import argparse
import json
import logging
import math
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pymodbus.datastore import (
    ModbusDeviceContext, ModbusSequentialDataBlock, ModbusServerContext
)
from pymodbus.server import StartTcpServer

LOG = logging.getLogger("device")


def encode_signed(value: float, scale: int) -> int:
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError("value must be finite")
    raw = round(numeric * scale)
    if raw < -32768 or raw > 32767:
        raise ValueError("scaled value outside signed 16-bit range")
    return raw & 0xFFFF


def parse_args():
    parser = argparse.ArgumentParser(description="Simulated Modbus TCP device")
    parser.add_argument("--kind", choices=("sensor", "actuator"), required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--scale", type=int, default=100)
    parser.add_argument("--initial", type=float, default=0)
    parser.add_argument("--modbus-port", type=int, default=5020)
    parser.add_argument("--http-port", type=int, default=8000)
    args = parser.parse_args()
    if args.scale < 1:
        parser.error("--scale must be positive")
    return args


def main():
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    args = parse_args()

    # Keep all four Modbus tables allocated; only FC04 is meaningful for a
    # sensor, and FC01/FC05 are meaningful for an actuator.
    store = ModbusDeviceContext(
        co=ModbusSequentialDataBlock(0, [0] * 16),
        di=ModbusSequentialDataBlock(0, [0] * 16),
        hr=ModbusSequentialDataBlock(0, [0] * 16),
        ir=ModbusSequentialDataBlock(0, [0] * 16),
    )
    context = ModbusServerContext(devices=store, single=True)
    if args.kind == "sensor":
        store.setValues(4, 0, [encode_signed(args.initial, args.scale)])

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, obj):
            payload = json.dumps(obj).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.path == "/health":
                self.reply(200, {"status": "ok", "name": args.name, "kind": args.kind})
            elif self.path == "/state":
                if args.kind == "sensor":
                    word = store.getValues(4, 0, 1)[0]
                    signed = word - 65536 if word >= 32768 else word
                    self.reply(200, {"name": args.name, "value": signed / args.scale})
                else:
                    self.reply(200, {"name": args.name, "enabled": bool(store.getValues(1, 0, 1)[0])})
            else:
                self.reply(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/value" or args.kind != "sensor":
                self.reply(404, {"error": "not found"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not (0 < size <= 1024):
                    raise ValueError("invalid content length")
                body = json.loads(self.rfile.read(size))
                word = encode_signed(body["value"], args.scale)
            except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                self.reply(400, {"error": str(exc)})
                return
            store.setValues(4, 0, [word])
            LOG.debug("%s sensor updated: %.2f", args.name, float(body["value"]))
            self.reply(200, {"ok": True})

        def log_message(self, fmt, *args_):
            LOG.debug("http %s %s", self.address_string(), fmt % args_)

    http = ThreadingHTTPServer(("0.0.0.0", args.http_port), Handler)
    threading.Thread(target=http.serve_forever, name="control-http", daemon=True).start()
    LOG.info("%s (%s): Modbus TCP :%s; control HTTP :%s",
             args.name, args.kind, args.modbus_port, args.http_port)
    try:
        StartTcpServer(context=context, address=("0.0.0.0", args.modbus_port))
    finally:
        http.shutdown()
        http.server_close()


if __name__ == "__main__":
    main()
