import os
import threading
import time

import requests
from fastapi import FastAPI
from pydantic import BaseModel


class Registration(BaseModel):
    experiment_id: str
    fault_ids: list[str]
    expires_at: float


class Watchdog:
    def __init__(self):
        self.worker_url = os.getenv("CHAOS_WORKER_URL", "http://chaos-worker:8081")
        self.controller_url = os.getenv("CHAOS_CONTROLLER_URL", "http://chaos-controller:8080")
        self.registrations: dict[str, Registration] = {}
        self.lock = threading.RLock()
        threading.Thread(target=self._monitor, daemon=True).start()

    def register(self, item: Registration) -> None:
        with self.lock:
            self.registrations[item.experiment_id] = item

    def cleanup(self, item: Registration) -> None:
        for fault_id in item.fault_ids:
            try:
                requests.delete(f"{self.worker_url}/faults/{fault_id}", timeout=2)
            except requests.RequestException:
                continue
        with self.lock:
            self.registrations.pop(item.experiment_id, None)

    def _monitor(self) -> None:
        while True:
            time.sleep(0.5)
            now = time.time()
            with self.lock:
                expired = [item for item in self.registrations.values() if item.expires_at <= now]
            for item in expired:
                self.cleanup(item)


watchdog = Watchdog()
app = FastAPI(title="Independent Chaos Watchdog", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "healthy", "registrations": len(watchdog.registrations)}


@app.post("/registrations", status_code=202)
def register(item: Registration):
    watchdog.register(item)
    return {"accepted": True}


@app.delete("/registrations/{experiment_id}")
def cleanup(experiment_id: str):
    item = watchdog.registrations.get(experiment_id)
    if item:
        watchdog.cleanup(item)
    return {"cleaned": True}

