import random
import tempfile
import time
import unittest
from pathlib import Path

from pydantic import ValidationError

from chaos_platform.models import ExperimentRecord, ExperimentSpec, ExperimentState
from chaos_platform.store import ExperimentStore
from chaos_platform.worker import FaultCommand, FaultExecutor


def valid_spec(**overrides):
    data = {
        "name": "property-test",
        "hypothesis": [{"metric": "availability", "comparison": "gte", "threshold": 0.99, "query": "up"}],
        "blast_radius": {
            "maximum_user_percentage": 5,
            "measured_user_percentage": 5,
            "selector": {"chaos.epochry.io/eligible": "true"},
        },
        "fault": {"type": "latency", "duration_seconds": 1, "targets": ["canary"], "parameters": {}},
    }
    data.update(overrides)
    return ExperimentSpec.model_validate(data)


class SafetyPropertyTests(unittest.TestCase):
    def test_ten_thousand_blast_radius_cases(self):
        generator = random.Random(20251226)
        for _ in range(10_000):
            percentage = generator.uniform(0.01, 10)
            payload = valid_spec().model_dump(mode="json")
            payload["blast_radius"]["measured_user_percentage"] = percentage
            if percentage <= 5:
                self.assertLessEqual(ExperimentSpec.model_validate(payload).blast_radius.measured_user_percentage, 5)
            else:
                with self.assertRaises(ValidationError):
                    ExperimentSpec.model_validate(payload)

    def test_eligibility_label_is_mandatory(self):
        payload = valid_spec().model_dump(mode="json")
        payload["blast_radius"]["selector"] = {"app": "checkout"}
        with self.assertRaises(ValidationError):
            ExperimentSpec.model_validate(payload)

    def test_store_survives_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "records.json"
            store = ExperimentStore(str(path))
            record = ExperimentRecord(spec=valid_spec())
            record.transition(ExperimentState.ARMED)
            store.save(record)
            recovered = ExperimentStore(str(path)).get(record.id)
            self.assertEqual(recovered.state, ExperimentState.ARMED)

    def test_worker_deadline_cleans_fault_without_controller(self):
        with tempfile.TemporaryDirectory() as directory:
            state = str(Path(directory) / "faults.json")
            executor = FaultExecutor(state)
            command = FaultCommand(
                fault_id="dead-man-switch",
                fault_type="clock_skew",
                target="canary",
                duration_seconds=1,
                parameters={"offset_ms": 500},
            )
            executor.inject(command)
            self.assertIn(command.fault_id, executor.active)
            executor.stop.set()
            restarted = FaultExecutor(state)
            self.assertIn(command.fault_id, restarted.active)
            time.sleep(1.5)
            self.assertNotIn(command.fault_id, restarted.active)
            restarted.stop.set()

    def test_cleanup_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            executor = FaultExecutor(str(Path(directory) / "faults.json"))
            executor.cleanup("missing")
            executor.cleanup("missing")
            executor.stop.set()


if __name__ == "__main__":
    unittest.main()

