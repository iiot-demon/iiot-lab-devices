# IIoT Lab Devices

Industrial device **implementations** for the IIoT cybersecurity laboratory. This repository is extracted from the provided `iiot-ot-lab.tar(1).gz` archive. It preserves the Python Modbus simulation and demo controller, publishes one reusable Docker image, and documents device protocol contracts.

This repository does **not** deploy the Debian VM, network links, Raspberry Pi gateway, Mosquitto, Node-RED or the cloud SIEM. Deployment is owned by [iiot-lab-infra](https://github.com/iiot-demon/iiot-lab-infra).

## Structure

- `simulation/`: `device.py`, `plant.py`, `physics.py`, `demo_controller.py`, Dockerfile.
- `plc/CONTROL_EXAMPLE.st`: example OpenPLC structured text logic (needs manual OpenPLC editor/Modbus master mapping).
- `contracts/`: Modbus unit/register and UDP accelerometer specifications.
- `tests/`: behavioral/unit tests.
- `android/`: reserved for native Android source, **not included in the original uploaded archive**.
- `.github/workflows/`: test simulation and publish `ghcr.io/iiot-demon/iiot-lab-devices` after tests pass.

## Device behavior

| Service | Protocol | Address | Data |
| --- | --- | --- | --- |
| `temperature` | Modbus FC04 | input register 0 | int16 °C × 100 |
| `level` | Modbus FC04 | input register 0 | int16 % × 100 |
| `heater` | Modbus FC01/FC05 | coil 0 | on/off |
| `valve` | Modbus FC01/FC05 | coil 0 | on/off |
| `plant` | Modbus reads + HTTP control | internal only | models tank and temperature |
| `demo-controller` | Modbus reads/writes | internal only | stand-in until real PLC master configured |

Internal Modbus TCP port **5020**, Unit ID **1**. Host ports 15020/15021/15030/15031 are defined by `iiot-lab-infra`.

## Tests

```bash
python3 -m pip install -r simulation/requirements.txt
python3 -m unittest discover -s tests -v
```

## Build

```bash
docker build -t iiot-lab/devices:local ./simulation
```

To run one device directly:

```bash
docker run --rm -p 127.0.0.1:15020:5020 iiot-lab/devices:local \
  python device.py --kind sensor --name temperature --initial 20
```

For the complete industrial environment, use `iiot-lab-infra`.

## Publishing

A successful push to `main` triggers GitHub Actions to publish `ghcr.io/iiot-demon/iiot-lab-devices:main`. Git tags `v0.1.0` etc. additionally produce version tags. **The image is available only after the publishing workflow succeeds.** You may need to make the GHCR package public or authenticate Docker. For reproducible deployments pin the image digest instead of mutable `main`.

## Scope

This is a deliberately simplified educational OT model; it is not safety-certified. Modbus traffic is unencrypted and unauthenticated in the insecure baseline. Use on an isolated laboratory network only.
