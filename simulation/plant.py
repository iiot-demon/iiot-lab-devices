"""Virtual process: reads actuator Modbus coils and updates virtual sensors."""
import argparse
import json
import logging
import os
import time
from urllib.request import Request, urlopen

from pymodbus.client import ModbusTcpClient
from physics import Tank

LOG = logging.getLogger("plant")


def actuator_enabled(host: str, port=5020) -> bool:
    # One short-lived TCP connection per cycle is simple and makes recovery
    # from restarting individual device containers predictable.
    client = ModbusTcpClient(host, port=port, timeout=0.7, retries=0)
    try:
        if not client.connect():
            raise ConnectionError(f"{host}:{port} unavailable")
        response = client.read_coils(address=0, count=1, device_id=1)
        if response.isError():
            raise RuntimeError(f"Modbus error from {host}: {response}")
        return bool(response.bits[0])
    finally:
        client.close()


def send_measurement(host: str, value: float):
    data = json.dumps({"value": value}).encode("utf-8")
    request = Request(
        f"http://{host}:8000/value", data=data,
        headers={"Content-Type": "application/json"}, method="POST"
    )
    with urlopen(request, timeout=0.7) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} from {host}")


def main():
    parser = argparse.ArgumentParser(description="Virtual water tank simulator")
    parser.add_argument("--step", type=float, default=0.5,
                        help="fixed simulated seconds per cycle")
    parser.add_argument("--temperature", type=float, default=20.0)
    parser.add_argument("--level", type=float, default=30.0)
    args = parser.parse_args()
    if args.step <= 0:
        parser.error("--step must be > 0")
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    tank = Tank(temperature_c=args.temperature, water_level_pct=args.level)

    LOG.info("Starting tank model: T=%.2fC level=%.2f%% step=%ss",
             tank.temperature_c, tank.water_level_pct, args.step)
    cycle = 0
    while True:
        started = time.monotonic()
        commands = {}
        for actuator in ("heater", "valve"):
            try:
                commands[actuator] = actuator_enabled(actuator)
            except Exception as exc:
                commands[actuator] = False  # safe fallback for lab only
                LOG.warning("Cannot read %s; using OFF: %s", actuator, exc)
        tank.step(args.step, heater=commands["heater"], inlet_valve=commands["valve"])
        for name, value in (("temperature", tank.temperature_c),
                            ("level", tank.water_level_pct)):
            try:
                send_measurement(name, value)
            except Exception as exc:
                LOG.warning("Cannot update %s sensor: %s", name, exc)
        if cycle % max(1, round(2.0 / args.step)) == 0:
            LOG.info("T=%.2fC level=%.2f%% heater=%s valve=%s",
                     tank.temperature_c, tank.water_level_pct,
                     commands["heater"], commands["valve"])
        cycle += 1
        time.sleep(max(0.0, args.step - (time.monotonic() - started)))


if __name__ == "__main__":
    main()
