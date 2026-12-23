# Final report template

## 1. Executive summary

State the measured outcome, whether every hard target passed, three real weaknesses found and the actual campaign cost. Do not place planned or predicted values in this section as results.

## 2. Stakeholders and quantified conflict

| Stakeholder | Numeric objective | Conflict | Chosen compromise |
|---|---|---|---|
| Customer | | | |
| Operator | | | |
| Finance | | | |
| Compliance | | | |

## 3. Requirements and traceability

| Requirement | Target | Design element | Evidence path | Result |
|---|---:|---|---|---|
| Alarm-to-cleanup | <= 10 s | Watchdog lease and local deadline | | |
| User exposure | <= 5% | Stable cohort routing | | |
| Weaknesses | >= 3 | Repeated campaign | | |
| Cost | < USD 40 | Short-lived two-node K3s | | |

## 4. Architecture and trade-offs

Include the two-AZ diagram, component responsibilities, trust boundaries and the decision not to use EKS or a managed chaos framework.

## 5. Failure model

List faults inside and outside the model. Explain behavior when Prometheus, the controller, watchdog, worker or Kubernetes API fails.

## 6. SLOs and sizing

Show p50, p99, p99.9, throughput, availability, durability, error budget and Little's law prediction. Compare predicted and measured concurrency.

## 7. Core algorithm and correctness

Explain admission control, state transitions, leases, deadlines and idempotent cleanup. Include TLC state counts and property-test results, with model limitations.

## 8. Observability

Document metric names, structured log fields and one exported trace crossing at least three services during failure.

## 9. Fault campaign

| Fault | Runs | Requests | p50 | p99 | p99.9 | p99 95% CI | Availability 95% CI | Outcome |
|---|---:|---:|---:|---:|---:|---|---|---|
| Pod kill | | | | | | | | |
| Latency | | | | | | | | |
| Packet loss | | | | | | | | |
| CPU pressure | | | | | | | | |
| Disk pressure | | | | | | | | |
| DNS failure | | | | | | | | |
| Clock skew | | | | | | | | |
| Gray node | | | | | | | | |
| Agent failure | | | | | | | | |

Explain predicted-versus-measured gaps; do not report averages in place of percentiles.

## 10. Weaknesses, fixes and identical reruns

For each weakness include hypothesis, evidence, root cause, patch, trade-off and before/after confidence intervals.

## 11. Hidden fault

Provide a UTC timeline from controller deletion to fault removal and SLO recovery. State whether the 10-second target passed.

## 12. Cost, ethics and environmental impact

Include Cost Explorer evidence, cost per million successful requests, authorization, synthetic-user handling, data minimization and teardown strategy.

## 13. Limitations

Explicitly identify unproven requirements, out-of-model failures, measurement uncertainty and implementation constraints.

## 14. Reproduction

Reference the exact commit, Terraform variables without secrets, immutable image tags, experiment files, seeds and evidence archive.

