import argparse
import json
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from run_live_campaign import build_spec


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def command(value: str) -> list[str]:
    return shlex.split(value)


def worker_faults(kubectl: str) -> dict[str, list[dict]]:
    base = command(kubectl)
    pods = subprocess.run(
        base + ["get", "pods", "-n", "chaos-system", "-l", "app=chaos-worker", "-o", "name"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    result = {}
    for pod in pods:
        output = subprocess.run(
            base
            + [
                "exec",
                "-n",
                "chaos-system",
                pod,
                "--",
                "curl",
                "-fsS",
                "http://127.0.0.1:8081/faults",
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        result[pod] = json.loads(output)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure fail-safe cleanup after controller deletion")
    parser.add_argument("--controller-url", required=True)
    parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout", type=float, default=10)
    args = parser.parse_args()

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    spec = build_spec("clock_skew", "controller-failure-proof", 30, 1)
    response = requests.post(
        f"{args.controller_url.rstrip('/')}/api/experiments", json=spec, timeout=5
    )
    response.raise_for_status()
    initial = response.json()
    experiment_id = initial["id"]
    (output / "request.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
    (output / "initial.json").write_text(json.dumps(initial, indent=2), encoding="utf-8")

    deadline = time.monotonic() + 10
    active = None
    while time.monotonic() < deadline:
        active = worker_faults(args.kubectl)
        if any(active.values()):
            break
        time.sleep(0.1)
    if not active or not any(active.values()):
        raise SystemExit("fault never became active")

    deletion_wall = now()
    deletion_clock = time.monotonic()
    subprocess.run(
        command(args.kubectl)
        + ["delete", "pod", "-n", "chaos-system", "-l", "app=chaos-controller", "--wait=false"],
        check=True,
    )

    timeline = [{"at": deletion_wall, "elapsed_seconds": 0, "faults": active}]
    cleanup_elapsed = None
    while time.monotonic() - deletion_clock <= args.timeout:
        current = worker_faults(args.kubectl)
        elapsed = time.monotonic() - deletion_clock
        timeline.append({"at": now(), "elapsed_seconds": elapsed, "faults": current})
        if not any(current.values()):
            cleanup_elapsed = elapsed
            break
        time.sleep(0.1)

    result = {
        "experiment_id": experiment_id,
        "controller_deleted_at": deletion_wall,
        "cleanup_elapsed_seconds": cleanup_elapsed,
        "target_seconds": args.timeout,
        "passed": cleanup_elapsed is not None and cleanup_elapsed <= args.timeout,
        "timeline": timeline,
    }
    (output / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit("cleanup target was not met")


if __name__ == "__main__":
    main()

