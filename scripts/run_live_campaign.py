import argparse
import csv
import json
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests


TERMINAL_STATES = {"completed", "failed_safe", "rejected"}
NODE_WIDE_FAULTS = {"latency", "packet_loss", "dns_failure", "gray_node"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_command(command: list[str]) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def resolve_inventory_pod(kubectl: str, namespace: str) -> str:
    command = shlex.split(kubectl) + [
        "get",
        "pods",
        "-n",
        namespace,
        "-l",
        "app=inventory-service",
        "-o",
        "jsonpath={.items[0].metadata.name}",
    ]
    pod = run_command(command)
    if not pod:
        raise RuntimeError("inventory pod target could not be resolved")
    return pod


def build_spec(fault_type: str, target: str, duration: int, run_number: int) -> dict[str, Any]:
    parameters: dict[str, Any] = {}
    if fault_type == "pod_kill":
        parameters = {"namespace": "online-boutique"}
    elif fault_type == "latency":
        parameters = {"delay_ms": 250, "interface": "eth0"}
    elif fault_type == "packet_loss":
        parameters = {"percentage": 5, "interface": "eth0"}
    elif fault_type == "cpu_pressure":
        parameters = {"workers": 1}
    elif fault_type == "disk_pressure":
        parameters = {"megabytes": 64}
    elif fault_type == "clock_skew":
        parameters = {"offset_ms": 500}
    elif fault_type == "gray_node":
        parameters = {"delay_ms": 250, "interface": "eth0"}

    return {
        "name": f"campaign-{fault_type}-run-{run_number:02d}",
        "hypothesis": [
            {
                "metric": "custom-services-up",
                "comparison": "gte",
                "threshold": 1,
                "query": 'min(up{job="custom-services"})',
            }
        ],
        "blast_radius": {
            "maximum_user_percentage": 5,
            "measured_user_percentage": 5,
            "selector": {
                "chaos.epochry.io/eligible": "true",
                "chaos.epochry.io/cohort": "canary",
            },
        },
        "fault": {
            "type": fault_type,
            "duration_seconds": duration,
            "targets": [target],
            "parameters": parameters,
        },
        "abort": {
            "slo_target": 0.999,
            "burn_rate_threshold": 14.4,
            "error_rate_query": "0 * sum(up)",
            "poll_interval_seconds": 1,
            "cleanup_timeout_seconds": 8,
        },
    }


def wait_for_terminal(controller_url: str, experiment_id: str, timeout: float) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = requests.get(f"{controller_url}/api/experiments/{experiment_id}", timeout=3)
        response.raise_for_status()
        record = response.json()
        if record["state"] in TERMINAL_STATES:
            return record
        time.sleep(0.25)
    raise TimeoutError(f"experiment {experiment_id} did not finish within {timeout}s")


def probe(url: str) -> tuple[float, bool]:
    started = time.perf_counter()
    try:
        response = requests.get(url, timeout=2)
        success = response.ok
    except requests.RequestException:
        success = False
    return (time.perf_counter() - started) * 1000, success


def run_experiment(
    controller_url: str,
    probe_url: str,
    spec: dict[str, Any],
    run_dir: Path,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "request.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
    response = requests.post(f"{controller_url}/api/experiments", json=spec, timeout=5)
    response.raise_for_status()
    initial = response.json()
    (run_dir / "initial.json").write_text(json.dumps(initial, indent=2), encoding="utf-8")
    if initial["state"] == "rejected":
        return initial, []

    samples: list[dict[str, Any]] = []
    deadline = time.monotonic() + spec["fault"]["duration_seconds"] + 20
    while time.monotonic() < deadline:
        latency_ms, success = probe(probe_url)
        samples.append(
            {
                "timestamp": utc_now(),
                "latency_ms": latency_ms,
                "success": success,
            }
        )
        status = requests.get(
            f"{controller_url}/api/experiments/{initial['id']}", timeout=3
        ).json()
        if status["state"] in TERMINAL_STATES:
            break
        time.sleep(0.2)

    final = wait_for_terminal(controller_url, initial["id"], timeout=10)
    (run_dir / "final.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    with (run_dir / "samples.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=["timestamp", "latency_ms", "success"])
        writer.writeheader()
        writer.writerows(samples)
    return final, samples


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a bounded, repeatable live chaos campaign")
    parser.add_argument("--controller-url", required=True)
    parser.add_argument("--probe-url", required=True, help="Target-system health URL measured during faults")
    parser.add_argument("--output", required=True)
    parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--namespace", default="online-boutique")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--duration", type=int, default=10)
    parser.add_argument(
        "--faults",
        default="pod_kill,cpu_pressure,disk_pressure,clock_skew",
        help="Comma-separated fault types",
    )
    parser.add_argument("--allow-node-faults", action="store_true")
    args = parser.parse_args()

    controller_url = args.controller_url.rstrip("/")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    faults = [item.strip() for item in args.faults.split(",") if item.strip()]
    unsafe = NODE_WIDE_FAULTS.intersection(faults)
    if unsafe and not args.allow_node_faults:
        raise SystemExit(
            "Refusing node-wide faults without --allow-node-faults: " + ", ".join(sorted(unsafe))
        )

    campaign_rows: list[dict[str, Any]] = []
    run_summary: list[dict[str, Any]] = []
    for fault_type in faults:
        for run_number in range(1, args.runs + 1):
            target = (
                resolve_inventory_pod(args.kubectl, args.namespace)
                if fault_type == "pod_kill"
                else f"campaign-{fault_type}"
            )
            spec = build_spec(fault_type, target, args.duration, run_number)
            run_dir = output / fault_type / f"run-{run_number:02d}"
            final, samples = run_experiment(controller_url, args.probe_url, spec, run_dir)
            for sample in samples:
                campaign_rows.append(
                    {
                        "fault": fault_type,
                        "run": run_number,
                        "latency_ms": f"{sample['latency_ms']:.3f}",
                        "success": str(sample["success"]).lower(),
                    }
                )
            run_summary.append(
                {
                    "fault": fault_type,
                    "run": run_number,
                    "experiment_id": final["id"],
                    "state": final["state"],
                    "reason": final.get("reason"),
                    "samples": len(samples),
                }
            )
            if final["state"] not in {"completed", "failed_safe"}:
                raise SystemExit(f"{fault_type} run {run_number} ended in {final['state']}")
            time.sleep(2)

    with (output / "campaign.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=["fault", "run", "latency_ms", "success"])
        writer.writeheader()
        writer.writerows(campaign_rows)
    (output / "runs.json").write_text(json.dumps(run_summary, indent=2), encoding="utf-8")
    print(json.dumps(run_summary, indent=2))


if __name__ == "__main__":
    main()

