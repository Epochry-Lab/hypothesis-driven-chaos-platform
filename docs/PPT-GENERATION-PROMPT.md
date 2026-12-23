# Prompt for generating the project presentation

Copy everything below this line into ChatGPT or another presentation-generation tool that can create a downloadable `.pptx` file.

---

Create a polished, professional Microsoft PowerPoint presentation in `.pptx` format for a university cloud and distributed computing project. Generate the actual downloadable PowerPoint file, not only an outline. Use a modern dark technology theme with high contrast, restrained animation, readable typography, AWS/Kubernetes-style colors, consistent spacing, and editable diagrams and tables.

## Presentation constraints

- Title: **Hypothesis-Driven Chaos Engineering Platform with Automatic Blast-Radius Control**
- Duration: 15 minutes, followed by a 10-minute live demonstration
- Target length: 12 main slides plus up to 3 appendix slides
- Audience: university instructor and technical viva examiners
- Team size: 3 members
- Use concise bullets rather than paragraphs
- Include speaker notes for every slide
- Include suggested screenshot placeholders with clear filenames
- Add slide numbers and a small repository reference in the footer
- Use editable PowerPoint shapes for architecture and state-machine diagrams
- Do not use copyrighted artwork or third-party logos beyond simple text labels/icons
- Do not fabricate measurements, costs, weaknesses, confidence intervals, traces, or experiment results
- Clearly label planned, pending, demonstrated, and formally validated items
- Do not claim that the exact 10-second cleanup target was proven; current manual evidence proves fail-safe cleanup but not precise timing
- Do not claim a completed seven-fault repeated campaign, three discovered weaknesses, or a three-service trace unless placeholders are later replaced with real evidence

## Repository

Repository URL:

`https://github.com/Epochry-Lab/hypothesis-driven-chaos-platform`

Use placeholders for:

- `[TEAM MEMBER 1 NAME / ID]`
- `[TEAM MEMBER 2 NAME / ID]`
- `[TEAM MEMBER 3 NAME / ID]`
- `[COURSE NAME]`
- `[INSTRUCTOR NAME]`
- `[ACTUAL AWS COST]`
- `[ACTUAL COST PER MILLION REQUESTS]`
- `[WEAKNESS 1]`, `[WEAKNESS 2]`, and `[WEAKNESS 3]`

## Verified project facts

The project contains a team-built chaos engineering platform, not Chaos Mesh or Litmus. Its main components are:

- FastAPI chaos controller and experiment API
- Independent safety watchdog
- Privileged chaos-worker DaemonSet on each Kubernetes node
- Compact web dashboard
- Prometheus, Grafana, Jaeger, OpenTelemetry Collector, and kube-state-metrics
- Terraform-managed AWS infrastructure
- Two-node K3s cluster in two AWS availability zones
- Twelve-service e-commerce target system

The 12 business services are:

1. Frontend
2. Cart
3. Checkout
4. Currency
5. Email
6. Payment
7. Product Catalog
8. Recommendation
9. Shipping
10. Advertisement
11. Inventory Reservation
12. Fraud Detection

Supporting components include PostgreSQL, Redis, a load generator, Prometheus, Grafana, Jaeger, OpenTelemetry Collector, the chaos controller, watchdog, and workers.

The platform implements these fault primitives:

- Pod kill through the Kubernetes API
- Network latency through `tc netem delay`
- Packet loss through `tc netem loss`
- CPU pressure through `stress-ng`
- Bounded disk pressure
- Scoped DNS failure
- Bounded clock-skew marker
- Slow-but-alive gray-node behavior

Safety mechanisms include:

- Maximum declared user blast radius of 5%
- Required steady-state hypothesis
- Prometheus-backed SLO checks
- Burn-rate evaluation
- Three-second renewable watchdog lease
- Worker-local fault deadline
- Persistent fault records
- Idempotent cleanup
- Fail-closed behavior when monitoring or safety checks are unavailable
- Eligibility selector `chaos.epochry.io/eligible=true`

## Verified AWS deployment

The demonstrated environment used:

- AWS region `eu-north-1`
- K3s server in `eu-north-1a`
- K3s worker in `eu-north-1b`
- Both Kubernetes nodes reported `Ready`
- Two `m7i-flex.large` EC2 instances during the successful demonstration
- Encrypted EBS storage
- VPC, two public subnets, Internet Gateway, security group, and Terraform
- K3s rather than EKS to reduce cost and retain low-level control

Do not include public IP addresses, AWS account IDs, IAM user names, private keys, K3s tokens, or credentials in the slides.

## Verified automated validation

The automated validation suite completed successfully and reported:

- 5 Python safety tests passed
- Deterministic 10,000-case blast-radius property test passed
- Eligibility-label validation passed
- Persistent experiment-store recovery passed
- Idempotent cleanup passed
- Worker restart and local deadline cleanup passed
- 9 experiment definitions validated
- 13 YAML files parsed successfully
- Evidence collector syntax passed
- 2 Kubernetes nodes were Ready
- All Kubernetes pods were healthy
- Chaos controller was healthy
- Independent watchdog was healthy
- Prometheus was Ready
- All configured Prometheus targets were Up
- Inventory and fraud services were available
- No residual chaos faults remained
- Grafana was healthy
- AWS deployment metadata was captured
- Final result: **ALL AUTOMATED VALIDATION CHECKS PASSED**

## Verified pod-kill experiment

The live pod-kill experiment used the inventory service and produced:

- Experiment name: `inventory-pod-kill-demo`
- Fault type: `pod_kill`
- Declared blast radius: 5%
- Fault duration: 10 seconds
- State transitions: validating -> armed -> running -> cleaning -> verifying -> completed
- Final state: `completed`
- Inventory pod was replaced and became healthy
- Fraud Prometheus target returned `up = 1`
- Inventory Prometheus target returned `up = 1`
- No experiment alarm fired
- No residual fault remained

## Verified hidden controller-failure demonstration

The controller-failure demonstration produced:

- A bounded 30-second clock-skew marker fault was started
- One worker showed an active fault before controller deletion
- The chaos-controller pod was deliberately deleted
- The independent watchdog and workers remained running
- Both workers later returned empty active-fault lists: `[]`
- Kubernetes automatically created a replacement controller pod
- The replacement controller became Ready
- Controller health returned `healthy`
- Inventory and fraud continued to return `up = 1`

Correct interpretation:

- This demonstrates fail-safe cleanup when the controller fails
- It demonstrates that faults do not remain indefinitely
- The manually captured timestamps did not precisely establish cleanup within 10 seconds, so present the 10-second value as a target that still needs precise automated measurement

## Numeric requirements

Include this table:

| Measure | Target |
|---|---:|
| Monthly availability | 99.9% |
| Monthly error budget | 43.2 minutes |
| Checkout p50 latency | <= 300 ms |
| Checkout p99 latency | <= 1 second |
| Checkout p99.9 latency | <= 2 seconds |
| Baseline throughput | 100 requests/second |
| Burst throughput | 2,000 requests/second for 60 seconds |
| User blast radius | <= 5% |
| Alarm-to-cleanup | <= 10 seconds target |
| Confirmed-order loss | 0 observed |
| Cloud campaign cost | < USD 40 |

Show the error-budget calculation:

`30 days x 24 hours x 60 minutes = 43,200 minutes`

`43,200 x (1 - 0.999) = 43.2 minutes`

Show Little's law sizing:

`L = lambda x W`

- Baseline: `100 requests/s x 0.3 s = 30 concurrent requests`
- 20x burst: `2,000 requests/s x 0.3 s = 600 concurrent requests`

## Core experiment state machine

Create an editable state diagram containing:

`Pending -> Validating -> Armed -> Running -> Cleaning -> Verifying -> Completed`

Alternative transitions:

- `Validating -> Rejected`
- `Running -> Aborting` on SLO alarm, stale metrics, or safety failure
- `Aborting -> Cleaning`
- `Verifying -> Failed Safe` when restoration cannot be verified

## Stakeholder conflict

Show these stakeholders and conflicts:

- Customers: availability and low latency
- Operators/SRE: discover real weaknesses
- Management: production realism without customer harm
- Finance: remain under USD 40
- Developers: explainable team-built solution

Main conflict:

`Larger experiments reveal more weaknesses, but they increase outage risk. Smaller experiments are safer, but produce less statistical power.`

Chosen compromise:

- 5% maximum cohort
- Repeated small experiments
- Automatic abort
- Local deadlines and independent cleanup

## Required slide sequence

The presentation must explain the complete end-to-end architecture, not only list components. It must show these editable flows:

1. AWS physical deployment: Region -> two Availability Zones -> public subnets -> EC2/K3s nodes -> encrypted EBS.
2. Kubernetes logical architecture: `online-boutique`, `monitoring`, and `chaos-system` namespaces.
3. User request flow through the e-commerce services.
4. Experiment flow from dashboard/API to controller, Prometheus admission, watchdog lease, worker injection, cleanup, and verification.
5. Monitoring flow from service metrics to Prometheus to Grafana, and traces through OpenTelemetry Collector to Jaeger.
6. Hidden-fault flow showing controller deletion, expired lease, all-worker EndpointSlice cleanup, local deadline, replacement controller, and persistent history.

Include one slide or appendix table explaining the role of every major tool: Terraform, AWS CLI, CloudShell, EC2, VPC, Security Groups, EBS, Docker, containerd, K3s, FastAPI, PostgreSQL, Redis, Prometheus, kube-state-metrics, Grafana, OpenTelemetry, Jaeger, `tc netem`, `stress-ng`, iptables, TLA+/TLC, and Python unittest.

### Slide 1 — Title

Include title, team placeholders, course placeholder, repository URL, and a dashboard screenshot placeholder.

Screenshot placeholder:

`[INSERT: dashboard-overview.png]`

### Slide 2 — Problem, stakeholders, and conflict

Use a stakeholder table and a central visual showing discovery value versus outage risk.

### Slide 3 — Numeric SLOs, error budget, and sizing

Use the numeric requirements table, error-budget calculation, and Little's law calculation.

### Slide 4 — AWS/Kubernetes architecture

Create an editable architecture diagram with:

- Synthetic users
- 12-service application
- K3s server in AZ A
- K3s worker in AZ B
- Controller
- Independent watchdog
- Chaos workers
- Prometheus
- Grafana
- Jaeger/OpenTelemetry

Screenshot placeholder:

`[INSERT: kubernetes-nodes-ready.png]`

### Slide 5 — Target microservices and cloud tooling

Show the 12 services grouped by frontend, business logic, supporting business services, and storage. Distinguish business services from infrastructure.

Screenshot placeholder:

`[INSERT: all-pods-running.png]`

### Slide 6 — Team-built core algorithm

Show the editable state machine and summarize admission, injection, monitoring, cleanup, and verification.

### Slide 7 — Fault capabilities

Use an eight-cell visual grid for pod kill, latency, packet loss, CPU pressure, disk pressure, DNS failure, clock skew, and gray node.

### Slide 8 — Automatic safety control

Explain the 5% gate, SLO burn rate, watchdog lease, worker deadline, persistence, idempotence, and fail-closed behavior.

Show the burn-rate formula:

`Burn rate = observed error rate / (1 - SLO target)`

Screenshot placeholder:

`[INSERT: prometheus-targets-up.png]`

### Slide 9 — Live pod-kill experiment

Show the verified timeline and final `completed` result. Include before/after pod placeholders and custom-service `up = 1` evidence.

Screenshot placeholders:

- `[INSERT: inventory-pod-before.png]`
- `[INSERT: inventory-pod-after.png]`
- `[INSERT: pod-kill-completed-json.png]`

### Slide 10 — Hidden controller-failure result

Present the sequence:

1. Fault became active
2. Controller pod deleted
3. Watchdog and workers stayed alive
4. Worker fault lists became empty
5. Controller was recreated
6. Application remained healthy

Use strong visual emphasis on `active fault -> controller deleted -> []`.

Screenshot placeholders:

- `[INSERT: active-fault-before-controller-kill.png]`
- `[INSERT: replacement-controller-running.png]`
- `[INSERT: worker-faults-empty.png]`

### Slide 11 — Correctness and automated validation

Show TLA+ invariants, property tests, and the validation results. Feature this text prominently:

**ALL AUTOMATED VALIDATION CHECKS PASSED**

Screenshot placeholder:

`[INSERT: automated-validation-summary.png]`

### Slide 12 — Observability, trade-offs, limitations, and conclusion

Use a split layout:

Left side:

- Prometheus
- Grafana
- kube-state-metrics
- Jaeger/OpenTelemetry infrastructure
- Experiment history and controller metrics

Right side:

- K3s versus EKS trade-off
- 5% cohort versus statistical power
- Fail-closed safety versus experiment continuity
- Privileged workers require isolation

Conclude with demonstrated achievements and honest limitations.

Screenshot placeholder:

`[INSERT: grafana-chaos-platform-overview.png]`

### Appendix slide A — Complete requirements traceability

Create a table with columns: Requirement, Implementation, Evidence, Status.

Use statuses:

- Demonstrated
- Validated
- Implemented but campaign pending
- Not yet proven

### Appendix slide B — Planned complete fault campaign

Create a table for nine experiment categories and five repeated runs each. Leave result cells blank or label them `[ADD REAL RESULT]`.

### Appendix slide C — Three weakness/fix/rerun placeholders

Create three editable areas containing:

- Hypothesis
- Observed weakness
- Root cause
- Fix
- Identical rerun
- Before/after p99 and 95% confidence intervals

Label all unmeasured values `[ADD REAL MEASUREMENT]`.

## Presentation wording requirements

Use precise statements such as:

- “The platform demonstrated fail-safe cleanup after controller failure.”
- “The pod-kill experiment completed and restored steady state.”
- “All automated platform validation checks passed.”
- “The exact under-10-second requirement remains to be measured with automated timestamps.”
- “The repeated seven-fault campaign and three weakness reruns remain campaign work, not completed evidence.”

Avoid statements such as:

- “All project requirements are complete.”
- “Cleanup was proven under 10 seconds.”
- “The platform found three real weaknesses.”
- “Distributed tracing crosses three services.”
- “The environment cost was below USD 40.”

unless real evidence is provided later.

## Speaker notes

For every slide, provide 45–90 seconds of concise speaker notes. Include likely viva questions and short answers in the notes for these topics:

- Why K3s instead of EKS?
- Why is a pod percentage not automatically a user percentage?
- How does cleanup work when the controller dies?
- Why are cleanup operations idempotent?
- What does TLA+ prove and not prove?
- What happens if Prometheus becomes unavailable?
- Why is privileged worker access risky?
- What failures are outside the written model?

## Final output

Generate:

1. A downloadable `.pptx` file
2. A plain-text slide outline
3. Speaker notes for every slide
4. A list of screenshots still required
5. A final checklist identifying all placeholders that must be replaced before submission

Name the PowerPoint file:

`Hypothesis-Driven-Chaos-Engineering-Platform.pptx`

