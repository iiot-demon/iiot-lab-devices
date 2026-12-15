"""Live management, Modbus and MQTT checks against the disposable example."""
import json
import os
import sys
import time
import queue
import paho.mqtt.client as mqtt
from pymodbus.client import ModbusTcpClient
from pathlib import Path
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulation"))
from sim_http import request_json


def main():
    token = os.environ["SIM_TOKEN"]
    host = "127.0.0.1:8080"

    def api(name, action, body=None):
        return request_json(host, f"/api/{name}/{action}", body, token)

    for _ in range(30):
        try:
            for name in ("valve", "camera", "environment"):
                api(name, "truth")
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError("devices not ready")

    messages = queue.Queue()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            client.subscribe("factory/ot/#")
    def on_message(client, userdata, message):
        messages.put(json.loads(message.payload))
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect("127.0.0.1", 18883, 30)
    client.loop_start()

    def await_sample(category, predicate, timeout=15):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                sample = messages.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                break
            if sample["category"] == category and predicate(sample):
                assert "mode" not in sample and "actual" not in sample
                assert sample["sequence"] > 0 and sample["boot_id"]
                return sample
        raise AssertionError(f"Expected {category} telemetry not received")

    try:
        try:
            request_json(host, "/api/valve/truth")
        except HTTPError as exc:
            assert exc.code == 403
        else:
            raise AssertionError("unauthenticated truth request accepted")
        api("valve", "fault", {"mode": "stuck_off"})
        modbus = ModbusTcpClient("127.0.0.1", port=15031, timeout=2, retries=0)
        try:
            assert modbus.connect()
            response = modbus.read_coils(address=0, count=1, device_id=1)
            assert not response.isError() and not response.bits[0]
        finally:
            modbus.close()
        api("valve", "fault", {"mode": "concealed_stuck_off"})
        state = api("valve", "truth")
        assert state["actual"] is False
        assert state["reported"] == state["commanded"]
        api("camera", "fault", {"mode": "normal", "people": 7})
        api("environment", "fault", {"ventilation_mode": "stuck_off"})
        await_sample("camera", lambda s: s["person_count"] == 7)
        await_sample("environment", lambda s: s["ventilation_speed_pct"] == 0)
        await_sample("energy", lambda s: s["inputs_valid"])
        camera = api("camera", "truth")
        env = api("environment", "truth")
        assert camera["last_observation"]["person_count"] == 7
        assert env["people"] == 7 and env["people_valid"]
        assert env["last_observation"]["ventilation_speed_pct"] == 0
        api("camera", "fault", {"mode": "obstructed"})
        await_sample("camera", lambda s: s["person_count"] is None and s["visibility"] < 0.25)
        assert api("camera", "truth")["last_observation"]["person_count"] is None
        print(json.dumps({"passed": True, "valve": state, "camera": camera, "environment": env}, indent=2))
    finally:
        client.disconnect()
        client.loop_stop()
        for name, body in (("valve", {"mode": "normal"}),
                           ("camera", {"mode": "normal", "people": 1}),
                           ("environment", {"mode": "normal", "ventilation_mode": "normal"})):
            try:
                api(name, "fault", body)
            except Exception as exc:
                print(f"Restore {name} failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
