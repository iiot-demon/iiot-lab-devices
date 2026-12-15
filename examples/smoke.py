"""Live management contract checks against the disposable example."""
import json
import os
import sys
import time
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

    try:
        try:
            request_json(host, "/api/valve/truth")
        except HTTPError as exc:
            assert exc.code == 403
        else:
            raise AssertionError("unauthenticated truth request accepted")
        api("valve", "fault", {"mode": "concealed_stuck_off"})
        state = api("valve", "truth")
        assert state["actual"] is False
        assert state["reported"] == state["commanded"]
        api("camera", "fault", {"mode": "normal", "people": 7})
        api("environment", "fault", {"ventilation_mode": "stuck_off"})
        time.sleep(5)
        camera = api("camera", "truth")
        env = api("environment", "truth")
        assert camera["last_observation"]["person_count"] == 7
        assert env["people"] == 7 and env["people_valid"]
        assert env["last_observation"]["ventilation_speed_pct"] == 0
        api("camera", "fault", {"mode": "obstructed"})
        time.sleep(3)
        assert api("camera", "truth")["last_observation"]["person_count"] is None
        print(json.dumps({"passed": True, "valve": state, "camera": camera, "environment": env}, indent=2))
    finally:
        for name, body in (("valve", {"mode": "normal"}),
                           ("camera", {"mode": "normal", "people": 1}),
                           ("environment", {"mode": "normal", "ventilation_mode": "normal"})):
            try:
                api(name, "fault", body)
            except Exception as exc:
                print(f"Restore {name} failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
