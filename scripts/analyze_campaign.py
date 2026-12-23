import argparse
import csv
import json
import math
import random
from collections import defaultdict


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    index = (len(ordered) - 1) * probability
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def bootstrap_ci(values: list[float], probability: float, seed: int) -> tuple[float, float]:
    generator = random.Random(seed)
    estimates = []
    for _ in range(2_000):
        sample = generator.choices(values, k=len(values))
        estimates.append(percentile(sample, probability))
    return percentile(estimates, 0.025), percentile(estimates, 0.975)


def wilson(successes: int, total: int) -> tuple[float, float]:
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return center - margin, center + margin


def main() -> None:
    parser = argparse.ArgumentParser(description="Calculate campaign percentiles and 95% confidence intervals")
    parser.add_argument("input", help="CSV with fault,run,latency_ms,success columns")
    parser.add_argument("--output", default="campaign-summary.json")
    args = parser.parse_args()
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    with open(args.input, newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            groups[row["fault"]].append(row)
    summary = {}
    for fault, rows in groups.items():
        latencies = [float(row["latency_ms"]) for row in rows]
        successful = sum(row["success"].lower() in {"1", "true", "yes"} for row in rows)
        p99_low, p99_high = bootstrap_ci(latencies, 0.99, seed=20251226)
        availability_low, availability_high = wilson(successful, len(rows))
        summary[fault] = {
            "requests": len(rows),
            "runs": len({row["run"] for row in rows}),
            "latency_ms": {
                "p50": percentile(latencies, 0.5),
                "p99": percentile(latencies, 0.99),
                "p99_9": percentile(latencies, 0.999),
                "p99_95_percent_ci": [p99_low, p99_high],
            },
            "availability": successful / len(rows),
            "availability_95_percent_wilson_ci": [availability_low, availability_high],
        }
    with open(args.output, "w", encoding="utf-8") as target:
        json.dump(summary, target, indent=2)


if __name__ == "__main__":
    main()

