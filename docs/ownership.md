# Boundaries and migration notes

## This repository (`iiot-lab-devices`)

- Source code for the simulated OT device endpoints (`device.py`), their physical environment (`plant.py`, `physics.py`), and autonomous Python process controller (`demo_controller.py`).
- Smart camera metadata, environmental/ventilation and energy models; research-only simulation console and fault injection API.
- Canonical device-side Modbus and Android sensor payload contracts.
- Eventually, the real Android Gradle project once its source becomes available.
- Builds the **same Python simulation image** for the sensors, actuators, plant and process controller.

## `iiot-lab-infra`

Owns Debian host-specific Docker Compose, fixed container IP/MAC addresses, published host Modbus ports, Ansible integration and Scenario 1/2 deployments. It references the published simulation image (no cross-repository build context).

## `iiot-lab-gateway`

Owns Raspberry Pi runtime, Modbus-to-MQTT publisher (`mqtt_publisher.py` from old bundle), Wi-Fi UDP accelerometer receiver (adapt or replace old `phone_accelerometer.py`), Mosquitto and edge security. Those Python scripts were **not** copied to the devices image, because they do not represent simulated industrial endpoints.

## `iiot-lab-cloud`

Owns Node-RED, analytics and integration with hosted Wazuh Cloud (the managed service is not deployed with Compose).

## Behavioral compatibility

The Modbus register addresses and control algorithm remain unchanged. The plant uses the private physical-state HTTP endpoint to distinguish actual behavior from reported coils. New device telemetry uses MQTT; deployment and network isolation remain the responsibility of infrastructure and gateway repositories.
