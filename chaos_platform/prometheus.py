import time

import requests

from chaos_platform.models import Comparison, HypothesisCheck


class MetricUnavailable(RuntimeError):
    pass


class PrometheusClient:
    def __init__(self, base_url: str, maximum_sample_age_seconds: int = 5):
        self.base_url = base_url.rstrip("/")
        self.maximum_sample_age_seconds = maximum_sample_age_seconds

    def query(self, query: str) -> float:
        response = requests.get(
            f"{self.base_url}/api/v1/query", params={"query": query}, timeout=2
        )
        response.raise_for_status()
        payload = response.json()
        results = payload.get("data", {}).get("result", [])
        if payload.get("status") != "success" or len(results) != 1:
            raise MetricUnavailable(f"query returned {len(results)} series")
        timestamp, value = results[0]["value"]
        if time.time() - float(timestamp) > self.maximum_sample_age_seconds:
            raise MetricUnavailable("Prometheus sample is stale")
        return float(value)

    def check(self, check: HypothesisCheck) -> bool:
        value = self.query(check.query)
        operations = {
            Comparison.LT: lambda: value < check.threshold,
            Comparison.LTE: lambda: value <= check.threshold,
            Comparison.GT: lambda: value > check.threshold,
            Comparison.GTE: lambda: value >= check.threshold,
        }
        return operations[check.comparison]()

