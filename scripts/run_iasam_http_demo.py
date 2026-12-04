"""Actual loopback sockets: independent worker, manager, DERMS processes."""

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--motor", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "data/runtime/iasam_http")
    parser.add_argument("--keep-running", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--authenticated",
        action="store_true",
        help="Keep native manager/worker authentication enabled with ephemeral credentials",
    )
    parser.add_argument("--shutdown-file", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(
        PYTHONPATH=os.pathsep.join((str(ROOT), str(args.motor.resolve()))),
        PYTHONUTF8="1",
        AUTH_ENABLED="false",
        RATE_LIMIT_ENABLED="false",
        WORKER_SHARED_TOKEN="isolated-research-fixture",
        EXECUTION_BACKEND="worker_http",
        SIMULATION_WORKER_URL="http://127.0.0.1:19100",
        RESEARCH_MOTOR_URL="http://127.0.0.1:19101",
        RESEARCH_STORE=str((args.output / "store.sqlite").resolve()),
        DERMS_APP_TOKEN="",
    )
    for key in ("WORKER_SHARED_TOKEN_FILE", "JWT_SECRET_FILE", "AUTH_USERS_FILE"):
        env.pop(key, None)
    for port in (19100, 19101, 19102):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError as exc:
                raise RuntimeError(
                    f"Port {port} is busy; stop only your own lab before retrying"
                ) from exc
    if args.authenticated:
        from pwdlib import PasswordHash

        password = secrets.token_urlsafe(24)
        env.update(
            AUTH_ENABLED="true",
            RATE_LIMIT_ENABLED="true",
            JWT_SECRET=secrets.token_urlsafe(48),
            WORKER_SHARED_TOKEN=secrets.token_urlsafe(32),
            AUTH_USERS_JSON=json.dumps(
                {
                    "review_operator": {
                        "username": "review_operator",
                        "role": "admin",
                        "password_hash": PasswordHash.recommended().hash(password),
                    }
                }
            ),
            RESEARCH_AUTHENTICATED="true",
            RESEARCH_REVIEW_USERNAME="review_operator",
            RESEARCH_REVIEW_PASSWORD=password,
        )
        for key in ("AUTH_USERS_JSON_FILE", "JWT_SECRET_FILE", "WORKER_SHARED_TOKEN_FILE"):
            env.pop(key, None)
        # Private, ignored, ephemeral access for explicit manual native API checks.
        (args.output / "review_access.local.json").write_text(
            json.dumps(
                {
                    "base_url": env["RESEARCH_MOTOR_URL"],
                    "username": "review_operator",
                    "password": password,
                }
            ),
            encoding="utf8",
        )
    processes = []
    handles = []

    def get(url):
        with urllib.request.urlopen(url, timeout=2) as response:
            return json.load(response)

    try:
        for role, port in (("worker", 19100), ("manager", 19101), ("derms", 19102)):
            child_env = {**env, "RESEARCH_SMOKE_ROLE": role}
            log = (args.output / (role + ".log")).open("w", encoding="utf8")
            handles.append(log)
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.app.research_smoke:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                ],
                cwd=args.motor if role != "derms" else ROOT,
                env=child_env,
                stdout=log,
                stderr=log,
            )
            processes.append(process)
            deadline = time.monotonic() + 30
            path = "/internal/health" if role == "worker" else "/health"
            while True:
                if process.poll() is not None:
                    raise RuntimeError(role + " process exited; inspect local log")
                try:
                    get(f"http://127.0.0.1:{port}" + path)
                    break
                except (OSError, urllib.error.URLError):
                    if time.monotonic() > deadline:
                        raise TimeoutError(role + " readiness")
                    time.sleep(0.1)
        payload = {
            "request_id": str(uuid4()),
            "start": "2025-01-01T00:00:00-05:00",
            "hours": 24,
            "step_minutes": 30,
            "load_multiplier": 0.6,
            "critical_asset": "Transformer.xfm1",
            "voltage_max_pu": 1.06,
            "controls": ["B0", "B1", "B2"] if not args.quick else ["B2"],
            "static_unavailable": ["Storage.central"],
            "events": [
                {
                    "element": "Storage.area_b",
                    "start": "2025-01-01T17:00:00-05:00",
                    "end": "2025-01-01T20:00:00-05:00",
                    "available": False,
                }
            ],
        }
        request = urllib.request.Request(
            "http://127.0.0.1:19102/api/research/v1/portfolios",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        begin = time.perf_counter()
        with urllib.request.urlopen(request, timeout=600) as response:
            result = json.load(response)
        for control in result["controls"]:
            group = [c for c in result["candidates"] if c["control"] == control]
            assert sum(c["assessment"]["status"] == "FEASIBLE_OBSERVED" for c in group) >= 2
            assert any(c["assessment"]["status"] == "REJECTED" for c in group)
            for candidate in group:
                if candidate.get("native"):
                    assert candidate["native"]["reliability"]["status"] == "ZONE_ONLY"
                    assert candidate["native"]["converged_steps"] == 48
                    assert [
                        (s["element"], s["soc_kwh"]) for s in candidate["native"]["initial_storage"]
                    ] == [(s["element"], s["soc_kwh"]) for s in result["preflight"]["storage"]]
        if not args.quick:
            baseline = next(c for c in result["candidates"] if c["candidate_id"] == "B0-all")
            temporal = next(c for c in result["candidates"] if c["candidate_id"] == "B2-all")
            b0 = next(p for p in baseline["plans"] if p["element"].lower() == "storage.area_b")[
                "kw"
            ]
            b2 = next(p for p in temporal["plans"] if p["element"].lower() == "storage.area_b")[
                "kw"
            ]
            assert b0 != b2 and all(abs(v) < 1e-6 for v in b2[34:40])
            assert baseline["assessment"]["values"] != temporal["assessment"]["values"]
        (args.output / "controlled_results.json").write_text(
            json.dumps(result, indent=2), encoding="utf8"
        )
        summary = {
            "status": result["status"],
            "controls": result["controls"],
            "wall_seconds": time.perf_counter() - begin,
            "processes": 3,
            "transport": "REAL_LOOPBACK_HTTP",
            "authentication_scope": "NATIVE_MANAGER_JWT_AND_WORKER_BEARER_EPHEMERAL"
            if args.authenticated
            else "AUTH_DISABLED_TEST_MANAGER; worker Bearer fixture",
            "ollama": "NOT_RUN",
            "aws": "NOT_RUN",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        (args.output / "http_summary.json").write_text(
            json.dumps(summary, indent=2), encoding="utf8"
        )
        print(json.dumps(summary), flush=True)
        if args.keep_running:
            print(
                "Local study UI available at http://127.0.0.1:19102; Ctrl+C closes all three test processes",
                flush=True,
            )
            while args.shutdown_file is None or not args.shutdown_file.exists():
                time.sleep(0.2)
    finally:
        for process in reversed(processes):
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        for handle in handles:
            handle.close()


if __name__ == "__main__":
    main()
