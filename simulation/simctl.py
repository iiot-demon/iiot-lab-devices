"""CLI for the researcher-only management API."""
import argparse
import json
import os
from sim_http import request_json


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1:8080")
    p.add_argument("device", choices=("temperature", "level", "heater", "valve", "camera", "environment", "energy"))
    p.add_argument("action", choices=("truth", "fault"))
    p.add_argument("body", nargs="?")
    args = p.parse_args()
    token = os.getenv("SIM_TOKEN")
    if not token and os.getenv("SIM_LOCAL_UNAUTHENTICATED") != "1":
        p.error("SIM_TOKEN required outside local unauthenticated mode")
    if args.action == "fault" and not args.body:
        p.error("fault requires a JSON body")
    body = json.loads(args.body) if args.body else None
    print(json.dumps(request_json(args.host, f"/api/{args.device}/{args.action}", body, token), indent=2))


if __name__ == "__main__":
    main()
