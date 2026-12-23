import os
import threading
import time
from datetime import datetime, timezone

import requests

from chaos_platform.metrics import ABORTS, ACTIVE_EXPERIMENTS, ACTIVE_FAULTS, BLAST_RADIUS, CLEANUP_SECONDS
from chaos_platform.models import ExperimentRecord, ExperimentSpec, ExperimentState
from chaos_platform.prometheus import MetricUnavailable, PrometheusClient
from chaos_platform.store import ExperimentStore


class AdmissionRejected(RuntimeError):
    pass


class ChaosController:
    def __init__(self, store: ExperimentStore | None = None):
        self.store = store or ExperimentStore(os.getenv("CHAOS_STORE", "data/experiments.json"))
        self.prometheus = PrometheusClient(os.getenv("PROMETHEUS_URL", "http://prometheus.monitoring:9090"))
        self.worker_url = os.getenv("CHAOS_WORKER_URL", "http://chaos-worker:8081")
        self.watchdog_url = os.getenv("CHAOS_WATCHDOG_URL", "http://chaos-watchdog:8082")
        self.active: dict[str, threading.Event] = {}
        self.lock = threading.RLock()
        self.last_heartbeat = time.time()

    def heartbeat(self) -> None:
        self.last_heartbeat = time.time()

    def _watchdog_healthy(self) -> bool:
        response = requests.get(f"{self.watchdog_url}/health", timeout=2)
        return response.ok and response.json().get("status") == "healthy"

    def _validate(self, record: ExperimentRecord) -> None:
        spec = record.spec
        if spec.blast_radius.measured_user_percentage > spec.blast_radius.maximum_user_percentage:
            raise AdmissionRejected("measured user blast radius exceeds configured maximum")
        if spec.blast_radius.measured_user_percentage > 5:
            raise AdmissionRejected("hard 5% user blast-radius limit exceeded")
        if not self._watchdog_healthy():
            raise AdmissionRejected("watchdog is unavailable")
        for check in spec.hypothesis:
            if not self.prometheus.check(check):
                raise AdmissionRejected(f"steady-state check failed: {check.metric}")

    def start(self, spec: ExperimentSpec) -> ExperimentRecord:
        record = ExperimentRecord(spec=spec)
        record.transition(ExperimentState.VALIDATING)
        self.store.save(record)
        try:
            self._validate(record)
        except (AdmissionRejected, MetricUnavailable, requests.RequestException) as error:
            record.transition(ExperimentState.REJECTED, str(error))
            self.store.save(record)
            return record
        record.transition(ExperimentState.ARMED)
        self.store.save(record)
        stop = threading.Event()
        with self.lock:
            self.active[record.id] = stop
        threading.Thread(target=self._run, args=(record.id, stop), daemon=True).start()
        return record

    def _run(self, experiment_id: str, stop: threading.Event) -> None:
        record = self.store.get(experiment_id)
        if not record:
            return
        metrics_started = False
        try:
            fault_id = experiment_id
            fault_ids = [f"{fault_id}:{target}" for target in record.spec.fault.targets]
            watchdog_response = requests.post(
                f"{self.watchdog_url}/registrations",
                json={
                    "experiment_id": experiment_id,
                    "fault_ids": fault_ids,
                    "expires_at": time.time() + 3,
                },
                timeout=2,
            )
            watchdog_response.raise_for_status()
            for target in record.spec.fault.targets:
                response = requests.post(
                    f"{self.worker_url}/faults",
                    json={
                        "fault_id": f"{fault_id}:{target}",
                        "fault_type": record.spec.fault.type,
                        "target": target,
                        "duration_seconds": record.spec.fault.duration_seconds,
                        "parameters": record.spec.fault.parameters,
                    },
                    timeout=3,
                )
                response.raise_for_status()
            record.transition(ExperimentState.RUNNING)
            self.store.save(record)
            ACTIVE_EXPERIMENTS.inc()
            ACTIVE_FAULTS.labels(record.spec.fault.type).inc()
            metrics_started = True
            BLAST_RADIUS.set(record.spec.blast_radius.measured_user_percentage)
            deadline = time.monotonic() + record.spec.fault.duration_seconds
            while time.monotonic() < deadline and not stop.wait(record.spec.abort.poll_interval_seconds):
                self.heartbeat()
                lease_response = requests.post(
                    f"{self.watchdog_url}/registrations",
                    json={
                        "experiment_id": experiment_id,
                        "fault_ids": fault_ids,
                        "expires_at": time.time() + 3,
                    },
                    timeout=2,
                )
                lease_response.raise_for_status()
                error_rate = self.prometheus.query(record.spec.abort.error_rate_query)
                burn_rate = error_rate / (1 - record.spec.abort.slo_target)
                if burn_rate >= record.spec.abort.burn_rate_threshold:
                    self.abort(experiment_id, f"SLO burn rate {burn_rate:.2f}")
                    continue
                for check in record.spec.hypothesis:
                    if not self.prometheus.check(check):
                        self.abort(experiment_id, f"SLO alarm: {check.metric}")
                        break
            self._cleanup(record, "duration complete" if not stop.is_set() else record.reason, metrics_started)
        except (MetricUnavailable, requests.RequestException) as error:
            self.abort(experiment_id, f"safety signal unavailable: {error}")
            self._cleanup(record, record.reason, metrics_started)
        finally:
            with self.lock:
                self.active.pop(experiment_id, None)

    def abort(self, experiment_id: str, reason: str = "manual abort") -> ExperimentRecord | None:
        record = self.store.get(experiment_id)
        if not record:
            return None
        record.alarm_at = datetime.now(timezone.utc)
        record.transition(ExperimentState.ABORTING, reason)
        self.store.save(record)
        ABORTS.labels(reason).inc()
        with self.lock:
            stop = self.active.get(experiment_id)
            if stop:
                stop.set()
        return record

    def _cleanup(self, record: ExperimentRecord, reason: str | None, metrics_started: bool) -> None:
        record.transition(ExperimentState.CLEANING, reason)
        self.store.save(record)
        started = time.monotonic()
        failures: list[str] = []
        for target in record.spec.fault.targets:
            try:
                response = requests.delete(f"{self.worker_url}/faults/{record.id}:{target}", timeout=3)
                response.raise_for_status()
            except requests.RequestException as error:
                failures.append(str(error))
        try:
            requests.delete(f"{self.watchdog_url}/registrations/{record.id}", timeout=2).raise_for_status()
        except requests.RequestException as error:
            failures.append(f"watchdog cleanup: {error}")
        CLEANUP_SECONDS.observe(time.monotonic() - started)
        if metrics_started:
            ACTIVE_EXPERIMENTS.dec()
            ACTIVE_FAULTS.labels(record.spec.fault.type).dec()
        record.cleaned_at = datetime.now(timezone.utc)
        if failures:
            record.transition(ExperimentState.FAILED_SAFE, "; ".join(failures))
        else:
            record.transition(ExperimentState.VERIFYING)
            try:
                healthy = all(self.prometheus.check(check) for check in record.spec.hypothesis)
            except (MetricUnavailable, requests.RequestException):
                healthy = False
            record.transition(
                ExperimentState.COMPLETED if healthy else ExperimentState.FAILED_SAFE,
                None if healthy else "steady state was not restored",
            )
        self.store.save(record)

