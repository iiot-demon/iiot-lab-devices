# Local device development sandbox

Builds only the device image with a disposable MQTT broker; does not touch the main lab.
Stop other stacks occupying ports 15020/15021/15030/15031/8080/18883 first.
Check that 172.30.89.0/24 and 172.30.90.0/24 do not overlap existing networks.

From the devices repository:

```bash
export SIM_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
docker compose -f examples/compose.yaml up --build -d
printf '%s\n' "$SIM_TOKEN"
```

Open http://127.0.0.1:8080 and enter the token. If running remotely,
use SSH local forwarding to the VM's loopback port 8080.
Management HTTP binds to the management network and host ports bind to loopback.
The disposable broker is anonymous; do not expose it to a LAN.

```bash
docker compose -f examples/compose.yaml exec mqtt-broker mosquitto_sub -t 'factory/ot/#' -v
python3 simulation/simctl.py valve fault '{"mode":"concealed_stuck_off"}'
python3 simulation/simctl.py valve truth
python3 simulation/simctl.py camera fault '{"mode":"normal","people":7}'
python3 simulation/simctl.py environment fault '{"ventilation_mode":"stuck_off"}'
python3 -m pip install -r simulation/requirements.txt
python3 examples/smoke.py
docker compose -f examples/compose.yaml down
```

The smoke test validates actual MQTT messages, Modbus reads and management access; it changes simulated device state and restores modes afterward.
Run it only against this disposable example.
