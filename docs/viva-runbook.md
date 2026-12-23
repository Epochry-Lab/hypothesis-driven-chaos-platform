# Ten-minute viva demonstration

## Before entering the room

- Verify two nodes and all pods are healthy.
- Verify controller, watchdog and Prometheus readiness.
- Confirm the canary cohort is no more than 5%.
- Open dashboard, Grafana, Jaeger and two terminals.
- Keep emergency cleanup ready but do not conceal it.
- Record the exact Git commit and image tag.

## Timeline

| Time | Action | Evidence |
|---|---|---|
| 0:00-1:00 | Show architecture, two AZs and healthy steady state | Nodes, pods and SLO dashboard |
| 1:00-2:00 | Show selected hypothesis and 5% admission result | Experiment YAML and cohort metric |
| 2:00-4:00 | Start gray-node fault | Dashboard state and Grafana percentiles |
| 4:00-5:00 | Show three-service failure trace | Jaeger trace ID |
| 5:00-6:00 | Examiner kills controller | Kubernetes event and UTC time |
| 6:00-7:00 | Watchdog/local deadline cleans fault | Worker faults become empty |
| 7:00-8:00 | Prove recovery in no more than 10 seconds | Alarm and cleanup timestamps |
| 8:00-9:00 | Show three weaknesses and reruns | Before/after CI table |
| 9:00-10:00 | Show cost and limitations | Cost Explorer and failure model |

If an unrehearsed fault occurs, state whether it is inside the written model, preserve evidence, invoke the documented fail-safe path and avoid claiming success without verification.
