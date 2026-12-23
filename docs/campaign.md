# Fault campaign and evidence procedure

Run each of pod kill, latency, packet loss, CPU pressure, disk pressure, DNS failure and clock skew at least five times. Also run the gray-node and controller-failure experiments five times. Use a two-minute warm-up, three-minute baseline, 30-45 second fault, and three-minute recovery period.

Export one CSV row per request with `fault,run,latency_ms,success`, then calculate percentiles and confidence intervals:

```powershell
python scripts\analyze_campaign.py results\campaign.csv --output results\campaign-summary.json
```

The analyzer reports p50, p99 and p99.9, a bootstrap 95% interval for p99 and a Wilson 95% interval for availability. Never average per-run percentiles. Record predicted and measured values, sample count, run count, throughput, burn rate, exposed-user percentage, alarm time and cleanup time.

## Weakness report template

For each of at least three weaknesses, record:

1. Original steady-state hypothesis and prediction.
2. Exact experiment YAML, image tag, deployment revision and random seed.
3. Raw metrics and a trace crossing at least three services.
4. Root cause supported by code or telemetry.
5. Implemented fix and trade-off.
6. Identical post-fix rerun.
7. Before/after percentiles and 95% confidence intervals.

Do not claim a weakness before observing it. Likely investigation areas are dependency deadlines, readiness under CPU pressure and DNS recovery.

