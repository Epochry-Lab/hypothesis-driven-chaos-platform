import json
import threading
from pathlib import Path

from chaos_platform.models import ExperimentRecord


class ExperimentStore:
    def __init__(self, path: str = "data/experiments.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._records: dict[str, ExperimentRecord] = {}
        if self.path.exists():
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self._records = {item["id"]: ExperimentRecord.model_validate(item) for item in raw}

    def save(self, record: ExperimentRecord) -> None:
        with self._lock:
            self._records[record.id] = record
            payload = [record.model_dump(mode="json") for record in self._records.values()]
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temporary.replace(self.path)

    def get(self, experiment_id: str) -> ExperimentRecord | None:
        with self._lock:
            return self._records.get(experiment_id)

    def list(self) -> list[ExperimentRecord]:
        with self._lock:
            return sorted(self._records.values(), key=lambda item: item.created_at, reverse=True)

