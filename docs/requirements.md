# Numeric requirements and failure model

## Stakeholders and conflict

Customers require 99.9% monthly availability and checkout p99 below 1 second. Operators need experiments large enough to find at least three weaknesses. Finance limits the environment to USD 40. Experiments therefore use a stable, measured cohort of at most 5% of users and repeat bounded runs to gain confidence instead of enlarging exposure.

## Service-level objectives

| Measure | Target |
|---|---:|
| Monthly availability | 99.9% |
| Checkout latency | p50 <= 300 ms, p99 <= 1 s, p99.9 <= 2 s |
| Baseline throughput | 100 requests/s |
| Burst throughput | 2,000 requests/s for 60 seconds |
| Confirmed-order durability | 99.999%; zero observed acknowledged-order loss |
| Experiment user exposure | <= 5% |
| Alarm-to-cleanup | <= 10 seconds |
| Cloud campaign spend | < USD 40 |

A 30-day month contains 43,200 minutes, so 99.9% availability permits 43.2 minutes of unavailability.

## Sizing

Using Little's law, at 100 requests/s and 300 ms response time the expected concurrency is `L = 100 * 0.3 = 30`. At a 20x burst the system needs roughly 600 concurrent request slots to preserve the same latency. Under the budget limit the system uses bounded queues and load shedding rather than promising full processing at 2,000 requests/s.

## Failure model

The design tolerates crash-stop and crash-recovery of one chaos component, request omission, bounded packet loss, partitions, 80-150 ms inter-zone RTT, target clock skew up to +/-500 ms, bounded CPU/disk pressure, DNS failure and slow-but-alive gray nodes. Every injected fault has a local deadline and a renewable three-second watchdog lease; loss of controller renewal triggers independent cleanup.

Simultaneous loss of the controller, watchdog, worker and Kubernetes API; Byzantine workers; kernel corruption; both-AZ loss; and compromised AWS credentials are outside the model. Outside the model, new experiments are rejected and local deadlines remain the final cleanup mechanism.

## Correctness evidence

`formal/ChaosProtocol.tla` checks blast radius, deadlines, alarm behavior and clean completion at the protocol level. `tests/test_safety_properties.py` runs 10,000 deterministic generated blast-radius cases and tests persistent recovery, eligibility and worker-local dead-man cleanup. This is bounded evidence, not proof of the operating system or cloud provider.
