"""Virtual Modbus device; existing FC04/FC01/FC05 contracts are unchanged."""
import argparse
import logging
import math
import os
import threading

from pymodbus.datastore import (
    ModbusDeviceContext, ModbusSequentialDataBlock, ModbusServerContext
)
from pymodbus.server import StartTcpServer, StartTlsServer
from transport_tls import required_path, server_context
from faults import Sensor, Actuator
from sim_http import start_http, management_guard, simulation_token

LOG = logging.getLogger("device")


def encode_signed(value: float, scale: int) -> int:
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError("value must be finite")
    raw = round(numeric * scale)
    if raw < -32768 or raw > 32767:
        raise ValueError("scaled value outside signed 16-bit range")
    return raw & 0xFFFF


class DeviceStore(ModbusDeviceContext):
    """Keep the commanded coil in the datastore; FC01 reports observed state."""
    def __init__(self, actuator=None):
        self.lock = threading.RLock()
        self.actuator = actuator
        super().__init__(co=ModbusSequentialDataBlock(0, [0] * 16),
                         di=ModbusSequentialDataBlock(0, [0] * 16),
                         hr=ModbusSequentialDataBlock(0, [0] * 16),
                         ir=ModbusSequentialDataBlock(0, [0] * 16))

    def command(self):
        return bool(super().getValues(1, 0, 1)[0])

    def getValues(self, func_code, address, count=1):
        with self.lock:
            values = super().getValues(func_code, address, count)
            if self.actuator is not None and func_code == 1 and address == 0 and isinstance(values, list):
                values[0] = self.actuator.state(self.command())["reported"]
            return values

    def setValues(self, func_code, address, values):
        with self.lock:
            return super().setValues(func_code, address, values)


def main():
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
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    token = simulation_token()
    sensor = Sensor(args.initial) if args.kind == "sensor" else None
    actuator = Actuator() if sensor is None else None
    store = DeviceStore(actuator)
    context = ModbusServerContext(devices=store, single=True)

    def sync_sensor():
        # Saturation avoids invalid Modbus words when injecting a measurement bias.
        low, high = -32768 / args.scale, 32767 / args.scale
        store.setValues(4, 0, [encode_signed(max(low, min(high, sensor.reported)), args.scale)])

    if sensor is not None:
        encode_signed(args.initial, args.scale)
        sync_sensor()

    def truth():
        if sensor is not None:
            word = store.getValues(4, 0, 1)[0]
            reported = (word - 65536 if word >= 32768 else word) / args.scale
            return {"actual": sensor.actual, "reported": reported, "mode": sensor.mode,
                    "bias": sensor.bias}
        return actuator.state(store.command())

    def dispatch(method, path, body, headers):
        with store.lock:
            allowed = management_guard(headers, token)
            if path in ("/fault", "/truth") and not allowed:
                return 403, {"error": "management authentication required"}
            # Legacy plant traffic remains compatible when no token is configured.
            if path in ("/physical", "/value") and token and not allowed:
                return 403, {"error": "management authentication required"}
            if method == "GET" and path == "/health":
                return 200, {"status": "ok", "name": args.name, "kind": args.kind}
            if method == "GET" and path == "/state":
                state = truth()
                return 200, {"name": args.name, **({"value": state["reported"]} if sensor else
                                                  {"enabled": state["reported"]})}
            if method == "GET" and path == "/truth":
                return 200, {"name": args.name, **truth()}
            if method == "GET" and path == "/physical" and actuator:
                return 200, {"enabled": truth()["actual"]}
            if method == "POST" and path == "/value" and sensor:
                value = float(body["value"])
                encode_signed(value, args.scale)
                sensor.update(value)
                sync_sensor()
                return 200, {"ok": True}
            if method == "POST" and path == "/fault":
                (sensor or actuator).configure(body)
                if sensor:
                    sync_sensor()
                return 200, truth()
            return 404, {"error": "not found"}

    http = start_http(args.http_port, dispatch)
    try:
        directory = required_path("MODBUS_TLS_DIR")
        address = (os.getenv("MODBUS_BIND", "0.0.0.0"), args.modbus_port)
        if directory:
            StartTlsServer(context=context, address=address, sslctx=server_context(directory))
        else:
            StartTcpServer(context=context, address=address)
    finally:
        http.shutdown()
        http.server_close()


if __name__ == "__main__":
    main()
