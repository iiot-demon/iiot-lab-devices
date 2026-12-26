"""Virtual process: reads physical actuator state and updates virtual sensors."""
import argparse
import logging
import os
import time

from sim_http import request_json, simulation_token
from physics import Tank

LOG = logging.getLogger("plant")


def management_host(host):
    return host + os.getenv("SIM_HOST_SUFFIX", "") + ":8000"


def actuator_enabled(host: str) -> bool:
    result = request_json(management_host(host), "/physical",
                          token=simulation_token())
    return bool(result["enabled"])


def send_measurement(host: str, value: float):
    request_json(management_host(host), "/value", {"value": value},
                 token=simulation_token())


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
