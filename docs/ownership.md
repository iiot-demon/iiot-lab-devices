# Boundaries and migration notes

## This repository (`iiot-lab-devices`)

- Source code for the simulated OT device endpoints (`device.py`), their physical environment (`plant.py`, `physics.py`), and optional Python controller (`demo_controller.py`).
- Demonstration PLC Structured Text (`plc/CONTROL_EXAMPLE.st`). The ST sketch does **not** configure OpenPLC Editor or the Modbus master plugin automatically.
- Canonical device-side Modbus and Android sensor payload contracts.
- Eventually, the real Android Gradle project once its source becomes available.
- Builds the **same Python simulation image** for the sensors, actuators, plant and demo-controller.

## `iiot-lab-infra`

Owns Debian host-specific Docker Compose, fixed container IP/MAC addresses, published host Modbus ports, Ansible integration and Scenario 1/2 deployments. It references the published simulation image (no cross-repository build context).

## `iiot-lab-gateway`

Owns Raspberry Pi runtime, Modbus-to-MQTT publisher (`mqtt_publisher.py` from old bundle), Wi-Fi UDP accelerometer receiver (adapt or replace old `phone_accelerometer.py`), Mosquitto and edge security. Those Python scripts were **not** copied to the devices image, because they do not represent simulated industrial endpoints.

## `iiot-lab-cloud`

Owns Node-RED, analytics and integration with hosted Wazuh Cloud (the managed service is not deployed with Compose).

## Behavioral compatibility

This migration intentionally copies the sensor, actuator, plant, controller and PLC sample verbatim from the source archive; only the Docker image packaging/requirements and external repository location change. The existing Modbus register addresses remain unchanged.
