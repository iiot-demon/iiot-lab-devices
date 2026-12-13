"""Temporary Python PLC stand-in: DO NOT run alongside an active OpenPLC program.

Read FC04 from sensors, write FC05 to actuators. Replace this container
with OpenPLC ST program and its Modbus master plugin configuration.
"""
import logging
import time
from pymodbus.client import ModbusTcpClient

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s demo-plc %(message)s")
LOG = logging.getLogger("demo-plc")


def read_sensor(host: str):
    client = ModbusTcpClient(host, port=5020, timeout=0.7, retries=0)
    try:
        if not client.connect():
            raise ConnectionError(f"{host} unavailable")
        response = client.read_input_registers(address=0, count=1, device_id=1)
        if response.isError():
            raise RuntimeError(str(response))
        raw = response.registers[0]
        return (raw - 65536 if raw >= 32768 else raw) / 100.0
    finally:
        client.close()


def write_actuator(host: str, on: bool):
    client = ModbusTcpClient(host, port=5020, timeout=0.7, retries=0)
    try:
        if not client.connect():
            raise ConnectionError(f"{host} unavailable")
        response = client.write_coil(address=0, value=on, device_id=1)
        if response.isError():
            raise RuntimeError(str(response))
    finally:
        client.close()


def main():
    heater, valve = False, False
    while True:
        try:
            temp = read_sensor("temperature")
            level = read_sensor("level")
            # Hysteresis prevents rapidly switching the relay near a setpoint.
            if temp < 45.0:
                heater = True
            elif temp > 50.0:
                heater = False
            if level < 30.0:
                valve = True
            elif level > 70.0:
                valve = False
            # Low level must disable the heater regardless of temperature.
            heater = heater and level > 5.0
            write_actuator("heater", heater)
            write_actuator("valve", valve)
            LOG.info("T=%.2fC L=%.2f%% -> heater=%s valve=%s",
                     temp, level, heater, valve)
        except Exception as exc:
            heater = valve = False
            LOG.warning("Communication failure: %s", exc)
            for host in ("heater", "valve"):
                try:
                    write_actuator(host, False)
                except Exception:
                    pass
        time.sleep(1.0)


if __name__ == "__main__":
    main()
