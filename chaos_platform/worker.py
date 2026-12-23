import os
import json
import shlex
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


class FaultCommand(BaseModel):
    fault_id: str
    fault_type: str
    target: str
    duration_seconds: int = Field(ge=1, le=300)
    parameters: dict = Field(default_factory=dict)


@dataclass
class ActiveFault:
    command: FaultCommand
    cleanup: list[str]
    deadline: float


class FaultExecutor:
    def __init__(self, state_path: str | None = None):
        self.execute = os.getenv("CHAOS_EXECUTE", "false").lower() == "true"
        self.state_path = Path(state_path or os.getenv("CHAOS_WORKER_STATE", "/var/lib/chaos-worker/faults.json"))
        self.active: dict[str, ActiveFault] = {}
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self._load()
        threading.Thread(target=self._reaper, daemon=True).start()

    def _load(self) -> None:
        if not self.state_path.exists():
            return
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        for item in raw:
            command = FaultCommand.model_validate(item["command"])
            self.active[command.fault_id] = ActiveFault(command, item["cleanup"], item["deadline"])

    def _save(self) -> None:
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = [
                {"command": item.command.model_dump(mode="json"), "cleanup": item.cleanup, "deadline": item.deadline}
                for item in self.active.values()
            ]
            temporary = self.state_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(payload), encoding="utf-8")
            temporary.replace(self.state_path)
        except OSError:
            if self.execute:
                raise

    def _run(self, command: list[str]) -> None:
        if self.execute:
            subprocess.run(command, check=True, timeout=10)

    def _commands(self, fault: FaultCommand) -> tuple[list[str], list[str]]:
        p = fault.parameters
        interface = str(p.get("interface", "eth0"))
        if fault.fault_type == "pod_kill":
            namespace = str(p.get("namespace", "online-boutique"))
            return ["kubectl", "delete", "pod", fault.target, "-n", namespace], []
        if fault.fault_type == "latency":
            delay = int(p.get("delay_ms", 250))
            return ["tc", "qdisc", "replace", "dev", interface, "root", "netem", "delay", f"{delay}ms"], ["tc", "qdisc", "del", "dev", interface, "root"]
        if fault.fault_type == "packet_loss":
            loss = min(float(p.get("percentage", 10)), 30)
            return ["tc", "qdisc", "replace", "dev", interface, "root", "netem", "loss", f"{loss}%"], ["tc", "qdisc", "del", "dev", interface, "root"]
        if fault.fault_type == "dns_failure":
            return ["iptables", "-I", "OUTPUT", "-p", "udp", "--dport", "53", "-j", "DROP"], ["iptables", "-D", "OUTPUT", "-p", "udp", "--dport", "53", "-j", "DROP"]
        if fault.fault_type == "cpu_pressure":
            workers = int(p.get("workers", 1))
            return [
                "sh",
                "-c",
                f"stress-ng --cpu {workers} --timeout {fault.duration_seconds}s >/tmp/chaos-{fault.fault_id}.log 2>&1 &",
            ], ["rm", "-f", f"/tmp/chaos-{fault.fault_id}.log"]
        if fault.fault_type == "disk_pressure":
            size = min(int(p.get("megabytes", 128)), 512)
            path = f"/tmp/chaos-{fault.fault_id}.bin"
            return ["dd", "if=/dev/zero", f"of={path}", "bs=1M", f"count={size}", "conv=fsync"], ["rm", "-f", path]
        if fault.fault_type == "clock_skew":
            offset = max(-500, min(int(p.get("offset_ms", 500)), 500))
            marker = f"/tmp/chaos-clock-{fault.fault_id}"
            return ["sh", "-c", f"printf %s {shlex.quote(str(offset))} > {marker}"], ["rm", "-f", marker]
        if fault.fault_type == "gray_node":
            delay = int(p.get("delay_ms", 500))
            return ["tc", "qdisc", "replace", "dev", interface, "root", "netem", "delay", f"{delay}ms", "loss", "2%"], ["tc", "qdisc", "del", "dev", interface, "root"]
        raise ValueError(f"unsupported fault type: {fault.fault_type}")

    def inject(self, fault: FaultCommand) -> None:
        inject, cleanup = self._commands(fault)
        self._run(inject)
        with self.lock:
            self.active[fault.fault_id] = ActiveFault(fault, cleanup, time.time() + fault.duration_seconds)
            self._save()

    def cleanup(self, fault_id: str) -> None:
        with self.lock:
            fault = self.active.pop(fault_id, None)
            self._save()
        if fault and fault.cleanup:
            self._run(fault.cleanup)

    def _reaper(self) -> None:
        while not self.stop.wait(0.25):
            now = time.time()
            with self.lock:
                expired = [key for key, fault in self.active.items() if fault.deadline <= now]
            for fault_id in expired:
                try:
                    self.cleanup(fault_id)
                except (OSError, subprocess.SubprocessError):
                    pass


executor = FaultExecutor()
app = FastAPI(title="Chaos Worker", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "healthy", "execution_enabled": executor.execute}


@app.get("/faults")
def faults():
    return [{"fault_id": key, "deadline": value.deadline} for key, value in executor.active.items()]


@app.post("/faults", status_code=202)
def inject(command: FaultCommand):
    try:
        executor.inject(command)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"accepted": True, "fault_id": command.fault_id}


@app.delete("/faults/{fault_id}")
def cleanup(fault_id: str):
    executor.cleanup(fault_id)
    return {"cleaned": True, "fault_id": fault_id}
