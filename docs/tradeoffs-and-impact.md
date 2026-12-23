# Trade-offs, ethics, cost and environmental impact

## Key decisions

| Decision | Benefit | Cost or limitation |
|---|---|---|
| K3s on two EC2 instances instead of EKS | Lower cost and faster teardown | Team operates the control plane |
| Stable 5% cohort | Bounded customer exposure | Lower statistical power |
| Independent watchdog plus worker deadline | Survives controller failure | Duplicate cleanup paths require idempotence |
| Fail closed on stale metrics | Prevents unobserved harm | Monitoring faults can stop experiments |
| Repeat small experiments | Better confidence without wider exposure | More campaign time |
| Application-scoped clock marker | Avoids unsafe host clock changes | Only prepared services observe skew |

Production experiments require authorization, synthetic accounts, no personal data in telemetry, an operator stop control and an incident owner. Packet and DNS manipulation must remain inside the designated canary namespace/node. Logs must redact credentials and customer fields.

The environment must be destroyed after each campaign. Record EC2, EBS and transfer charges from AWS Cost Explorer and calculate `actual cost / successful requests * 1,000,000`. Short-lived infrastructure and right-sized storage reduce both spend and energy use. The USD 40 ceiling is an acceptance criterion, not an estimate to assume.

