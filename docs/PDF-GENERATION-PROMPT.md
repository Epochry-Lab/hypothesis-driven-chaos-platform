# Detailed prompt for generating the beginner architecture PDF

Copy everything below this line into ChatGPT or another document-generation model that can create and return a downloadable PDF. Attach relevant project screenshots separately when requested.

---

Create a polished, visually rich, beginner-friendly PDF handbook named:

`Hypothesis-Driven-Chaos-Platform-Beginner-Handbook.pdf`

The handbook must teach a junior cloud engineer how this complete project works. Generate the actual downloadable PDF, not merely Markdown, an outline, or Mermaid source. Use professional architecture diagrams with icons, labeled arrows, legends, numbered flows, meaningful grouping, and short explanations directly below every diagram.

## Audience and writing style

- Audience: a junior cloud engineer who is new to AWS, Kubernetes, distributed systems, Prometheus, Grafana, OpenTelemetry, Jaeger, Terraform, and chaos engineering.
- Assume basic programming knowledge but no production cloud experience.
- Explain every acronym the first time it appears.
- Introduce concepts before using them in architecture explanations.
- Use short paragraphs, callout boxes, diagrams, tables, and examples.
- Avoid dense walls of text.
- Use real verified project facts supplied below.
- Clearly distinguish implementation, demonstrated evidence, target requirements, and future work.
- Never fabricate measurements, costs, traces, weaknesses, confidence intervals, or completed experiments.

## Output requirements

- Return a downloadable PDF file.
- Target length: 28–40 pages.
- Page size: A4 landscape for architecture spreads where useful; A4 portrait for explanatory pages.
- Include a cover, table of contents, glossary, references, and final revision checklist.
- Add page numbers, section headers, figure numbers, and table numbers.
- Use vector diagrams or high-resolution diagrams suitable for projection.
- Keep text readable when projected in a classroom.
- Include diagram source in an appendix using Mermaid, PlantUML, or draw.io-compatible XML if supported.
- Include alt text or a written description for every diagram.
- Include screenshot placeholders with exact filenames where live screenshots should be inserted.

## Visual style

Use a modern cloud-engineering visual language:

- Background: white or very light gray.
- Primary color: deep navy `#14213D`.
- AWS/cloud layer: orange `#FF9900`.
- Kubernetes layer: blue `#326CE5`.
- Application layer: teal `#1F8A8A`.
- Chaos/safety layer: magenta/red `#C2185B`.
- Observability layer: purple `#6A4C93`.
- Data/storage layer: green `#2E7D32`.
- Warning/limitation callouts: amber `#F9A825`.
- Failed-state arrows: red.
- Normal request arrows: solid blue.
- Metrics arrows: dashed purple.
- Control commands: solid magenta.
- Cleanup/fail-safe arrows: solid green.

Every diagram must include a legend explaining arrow colors and line styles.

Do not use random decorative icons. Use consistent simple icons for user, dashboard, AWS Region, Availability Zone, subnet, EC2, Kubernetes node, namespace, pod, service, database, controller, watchdog, worker, metrics, dashboard, and traces.

## Project title

**Hypothesis-Driven Chaos Engineering Platform with Automatic Blast-Radius Control**

Repository:

`https://github.com/Epochry-Lab/hypothesis-driven-chaos-platform`

Use placeholders for:

- `[TEAM MEMBER 1 NAME / ID]`
- `[TEAM MEMBER 2 NAME / ID]`
- `[TEAM MEMBER 3 NAME / ID]`
- `[COURSE NAME]`
- `[INSTRUCTOR NAME]`
- `[ACTUAL AWS COST]`
- `[ACTUAL COST PER MILLION REQUESTS]`

Do not print AWS account IDs, IAM user names, public IP addresses, private IP addresses, SSH keys, tokens, passwords, or credentials.

# Part I — Concept foundations

## Chapter 1 — What problem are we solving?

Explain:

- Why microservices fail in ways that single applications do not.
- Crash-stop, crash-recovery, omission, latency, packet loss, DNS failure, resource pressure, clock skew, and gray failure.
- Why production chaos experiments can reveal real weaknesses.
- Why large experiments risk customer harm.
- Why safety controls may hide failures.
- Why every experiment needs a measurable steady-state hypothesis.

Use a simple introductory illustration:

```text
Healthy shop -> controlled fault -> observation -> cleanup -> learning -> fix -> identical rerun
```

## Chapter 2 — Stakeholders and numeric requirements

Include this table:

| Stakeholder | Need | Conflict |
|---|---|---|
| Customer | Available and responsive checkout | Experiments can increase errors and latency |
| Operator/SRE | Discover real production weaknesses | Small experiments provide less information |
| Management | Production realism without outage | Safety limits reduce experiment size |
| Finance | Cloud cost below USD 40 | More capacity improves reliability but costs more |
| Developers | Explainable team-built solution | Custom implementation takes more effort |

Include these targets:

| Measure | Target |
|---|---:|
| Business services | 12 |
| Kubernetes nodes | At least 2 across 2 availability zones |
| Monthly availability | 99.9% |
| Monthly error budget | 43.2 minutes |
| Checkout p50 | <= 300 ms |
| Checkout p99 | <= 1 second |
| Checkout p99.9 | <= 2 seconds |
| Baseline throughput | 100 requests/second |
| Burst throughput | 2,000 requests/second |
| User blast radius | <= 5% |
| Alarm-to-cleanup target | <= 10 seconds |
| Confirmed-order loss | 0 observed |
| Cloud cost | < USD 40 |

Explain:

```text
30 days x 24 hours x 60 minutes = 43,200 minutes
43,200 x (1 - 0.999) = 43.2 minutes
```

Explain Little's law:

```text
L = lambda x W
100 requests/s x 0.3 s = 30 concurrent requests
2,000 requests/s x 0.3 s = 600 concurrent requests
```

# Part II — Complete architecture

Create the following six detailed professional diagrams. These diagrams are mandatory.

## Diagram 1 — AWS physical deployment architecture

Title: **AWS Physical Deployment Across Two Availability Zones**

Draw this hierarchy from outside to inside:

```text
Internet / Operator Browser / AWS CloudShell
    |
AWS Region: eu-north-1
    |
VPC: corrected non-overlapping range 10.60.0.0/16
    |
    +-- Internet Gateway
    +-- Route Table
    +-- Security Group
    |     - SSH 22 restricted to operator
    |     - Dashboard 30080
    |     - Grafana 30300 temporarily
    |     - Prometheus 30090 temporarily
    |     - Internal node traffic allowed only within group
    |
    +-- Public Subnet in eu-north-1a
    |     EC2 m7i-flex.large
    |     Ubuntu
    |     K3s control-plane node
    |     Encrypted 30 GiB gp3 EBS
    |
    +-- Public Subnet in eu-north-1b
          EC2 m7i-flex.large
          Ubuntu
          K3s worker node
          Encrypted 30 GiB gp3 EBS
```

Show Terraform outside AWS pointing to the Region with labels:

- `terraform init`
- `terraform plan`
- `terraform apply`
- `terraform destroy`

Show GitHub pointing to both nodes with label `git clone / pull source`.

Show Docker builds pointing to containerd on each node with label `build and import chaos-platform:v1`.

Add a warning callout:

> K3s was selected instead of EKS to reduce cost and retain node-level control. This is a two-node demonstration cluster, not a production highly available control plane.

Add a second warning:

> Initial VPC and pod CIDRs overlapped. Corrected source separates VPC `10.60.0.0/16`, pods `10.52.0.0/16`, and services `10.53.0.0/16`.

## Diagram 2 — Kubernetes logical architecture

Title: **Kubernetes Namespaces, Workloads, and Communication**

Draw one Kubernetes cluster spanning two node columns. Inside the cluster, draw three large namespace containers:

### `online-boutique` namespace

Show these 12 business services:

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

Show supporting components:

- Redis connected to Cart.
- PostgreSQL connected to Inventory Reservation.
- Load generator connected to Frontend.

Clearly label supporting components as not business microservices.

### `monitoring` namespace

Show:

- Prometheus
- Grafana
- kube-state-metrics
- OpenTelemetry Collector
- Jaeger

### `chaos-system` namespace

Show:

- Dashboard/API
- Controller Deployment
- Independent Watchdog Deployment
- Chaos Worker DaemonSet with one worker on each node
- PersistentVolumeClaim for experiment history
- `chaos-agent` ServiceAccount
- RBAC rules

Draw these Kubernetes object types explicitly:

- Deployment -> ReplicaSet -> Pod for controller and applications.
- DaemonSet -> one worker Pod per node.
- Service -> stable address to Pods.
- PersistentVolumeClaim -> experiment history and PostgreSQL storage.
- NodePort -> dashboard exposure.

Use arrows showing:

- Controller to worker commands.
- Controller to Prometheus queries.
- Controller to watchdog lease registration.
- Watchdog to all workers for cleanup.
- Grafana to Prometheus queries.
- OpenTelemetry Collector to Jaeger exports.

## Diagram 3 — E-commerce request and data flow

Title: **Online Shopping Request Flow**

Draw a numbered request sequence:

```text
1. Synthetic user -> Frontend
2. Frontend -> Product Catalog for products
3. Frontend -> Currency for converted prices
4. Frontend -> Cart -> Redis to store basket
5. Frontend -> Recommendation and Advertisement
6. Frontend -> Checkout
7. Checkout -> Payment
8. Checkout -> Shipping
9. Checkout -> Email
10. Custom Inventory and Fraud services are deployed and monitored independently
```

Use a clear visual note:

> The custom Inventory Reservation and Fraud Detection services are not yet fully integrated into the Online Boutique checkout call chain. Therefore, do not claim a verified trace through Frontend -> Checkout -> Fraud -> Inventory.

Add failure examples beside dependencies:

- Payment: timeout or duplicate payment risk.
- Inventory: overselling or temporary outage.
- DNS: dependency cannot be resolved.
- Slow recommendation: cascading latency.
- Redis/PostgreSQL: state unavailable.

## Diagram 4 — Experiment control and safety sequence

Title: **How One Chaos Experiment Runs Safely**

Use a full UML-style sequence diagram with these participants:

- Operator/Dashboard
- Controller
- Prometheus
- Watchdog
- Kubernetes API
- Target Worker
- Other Worker
- Target Service
- Persistent Store

Number every step:

1. Operator submits JSON experiment.
2. Pydantic validates fields and fault type.
3. Controller verifies `chaos.epochry.io/eligible=true`.
4. Controller rejects declared exposure above 5%.
5. Controller checks watchdog health.
6. Controller queries Prometheus steady-state hypothesis.
7. Controller persists `Validating` then `Armed`.
8. Controller registers all fault IDs and a three-second lease.
9. Controller asks worker to inject bounded fault.
10. Worker snapshots cleanup action and saves deadline.
11. Controller marks `Running` and renews lease every second.
12. Controller computes SLO burn rate.
13A. Normal path: duration ends.
13B. Abort path: burn-rate alarm, failed hypothesis, or stale metric.
14. Controller discovers all worker EndpointSlices.
15. Cleanup request is sent to every worker.
16. Cleanup is idempotent.
17. Controller rechecks steady state.
18A. `Completed` if restored.
18B. `Failed Safe` if restoration cannot be verified.
19. Final state is stored on persistent volume and displayed in dashboard.

Show these formulas beside the diagram:

```text
burn rate = observed error rate / (1 - SLO target)
```

```text
99.9% SLO -> allowed error fraction = 0.001
```

## Diagram 5 — Observability architecture

Title: **Metrics, Dashboards, Logs, and Traces**

Divide the diagram into four horizontal stages:

### Producers

- Inventory FastAPI `/metrics`
- Fraud FastAPI `/metrics`
- Chaos Controller `/metrics`
- Kubernetes API
- Instrumented services emitting OTLP spans
- Structured controller/worker logs

### Collection

- Prometheus scrapes metrics.
- kube-state-metrics converts Kubernetes state to metrics.
- OpenTelemetry Collector receives OTLP gRPC/HTTP.

### Storage and querying

- Prometheus stores labeled time series and evaluates PromQL.
- Jaeger stores distributed traces.
- Kubernetes/container logs retain structured logs.

### Visualization

- Grafana queries Prometheus.
- Jaeger UI displays traces.
- Chaos dashboard displays experiment history and safety state.

Show example Grafana panels:

- Healthy targets.
- Service availability.
- Requests per second.
- p50, p99, and p99.9 latency.
- Active experiments.
- Active faults.
- Blast-radius gauge.

Explain visually:

- Prometheus collects and stores metrics.
- Grafana only visualizes/querys data; it does not collect it.
- OpenTelemetry transports traces.
- Jaeger stores and displays traces.
- kube-state-metrics reports Kubernetes object state, not application latency.

## Diagram 6 — Hidden controller-failure recovery

Title: **Fail-Safe Cleanup When the Chaos Controller Dies**

Use a before/failure/recovery timeline.

### Before failure

1. Controller starts a bounded 30-second fault.
2. Worker persists fault ID, cleanup command, and hard deadline.
3. Controller gives watchdog a three-second renewable lease.
4. Controller renews lease every second.

### Failure

5. Examiner deletes the controller pod.
6. Kubernetes marks the pod gone.
7. Lease stops renewing.

### Recovery

8. Watchdog notices expired lease.
9. Watchdog reads Kubernetes EndpointSlices for `chaos-worker`.
10. Watchdog sends cleanup to every worker endpoint, not a load-balanced random worker.
11. Workers perform idempotent cleanup.
12. Worker-local deadline remains a final fallback.
13. Kubernetes creates a replacement controller pod.
14. Replacement controller mounts the persistent volume.
15. Dashboard history remains available.

Use a red X over the deleted controller, green cleanup arrows to every worker, and a final green system-health state.

Add this real lesson:

> The first timing test failed because the load-balanced worker Service could route cleanup to the wrong DaemonSet pod. The implementation was corrected to discover and clean every worker EndpointSlice.

# Part III — Explain every major program

Create one or more visual reference pages. Each tool must have:

- What it is.
- Why this project uses it.
- What data or commands flow through it.
- What it does not do.
- One beginner analogy.

Explain these tools:

## AWS CloudShell

Browser-based authenticated Linux terminal. Used for Terraform, AWS CLI, SSH, campaign scripts, and evidence collection. Analogy: a temporary administration laptop inside the AWS Console.

## AWS CLI

Command-line client for AWS APIs. Used for key pairs, EC2 inspection, security-group rules, and metadata. It is not Terraform state management.

## Terraform

Infrastructure-as-code tool. Declares VPC, subnets, security group, EC2, and EBS. `plan` previews; `apply` changes; `destroy` removes. It does not deploy application behavior by itself.

## Git and GitHub

Git tracks source history; GitHub hosts the repository. Commits identify the exact tested version.

## Docker

Builds images from Dockerfiles. It packages code and dependencies. In this project Docker builds; containerd runs inside K3s.

## containerd

Kubernetes container runtime used by K3s. Images are imported with `k3s ctr images import`.

## Kubernetes / K3s

Kubernetes schedules and heals workloads. K3s is the lightweight distribution used here. Explain Pod, Deployment, Service, DaemonSet, Namespace, RBAC, ServiceAccount, EndpointSlice, NodePort, PVC, and readiness probe.

## FastAPI and Pydantic

FastAPI exposes HTTP APIs. Pydantic validates typed experiment JSON. They do not perform Kubernetes scheduling.

## PostgreSQL

Relational database for inventory and reservations. Row locks protect concurrent reservation updates.

## Redis

In-memory key/value store for carts.

## Prometheus

Pull-based metric collector and time-series database. Explain targets, scrapes, labels, counters, gauges, histograms, and PromQL.

## prometheus-fastapi-instrumentator

Automatically provides FastAPI request counts and latency histograms.

## kube-state-metrics

Turns Kubernetes object state into Prometheus metrics. It reports desired/ready replicas, pod phases, and restarts. It does not measure business latency.

## Grafana

Visualization and dashboard tool. It queries Prometheus. It does not scrape applications or store the original metrics.

## OpenTelemetry

Vendor-neutral instrumentation and telemetry transport. Explain traces, spans, context propagation, OTLP, and Collector pipelines.

## Jaeger

Trace storage and visualization. It helps find where time was spent across services.

## `tc netem`

Linux traffic emulation used for delay and packet loss. The current implementation is node-wide because workers use host networking, so the canary node must be isolated.

## `stress-ng`

Generates controlled CPU pressure. It runs asynchronously so the worker API remains responsive.

## iptables

Linux packet-filtering rules used for scoped DNS failure. Exact rules must be removed during cleanup.

## TLA+ and TLC

TLA+ specifies the abstract state machine. TLC explores bounded states and checks invariants. It does not prove AWS or Linux correctness.

## Python unittest

Runs deterministic safety checks, property loops, persistence tests, campaign-construction tests, and all-worker cleanup tests.

# Part IV — Implementation details

## Repository map

Use a color-coded tree diagram:

```text
chaos_platform/
  api.py                 Dashboard and experiment API
  controller.py          Admission, SLO loop, states, cleanup
  watchdog.py            Independent dead-man cleanup
  worker.py              Fault primitives and local deadline
  worker_endpoints.py    Discover every worker EndpointSlice
  models.py              Typed request/result schemas
  prometheus.py          Prometheus HTTP client
  store.py               Persistent experiment history

experiments/             Nine declarative YAML experiments
formal/                  TLA+ model and TLC configuration
infrastructure/
  terraform/aws/         AWS infrastructure
  kubernetes/            Kubernetes manifests
monitoring/              Prometheus/Grafana/Jaeger/OTel
scripts/                 Deploy, campaign, evidence, TLC, PDF tools
target_application/      Online Boutique and custom services
tests/                   Safety and automation tests
docs/                    Runbooks and deliverables
```

## Fault implementation table

| Fault | Primitive | Target scope | Cleanup |
|---|---|---|---|
| Pod kill | Kubernetes pod deletion | Named pod | Deployment replacement |
| Latency | `tc netem delay` | Worker interface | Delete qdisc |
| Packet loss | `tc netem loss` | Worker interface | Delete qdisc |
| CPU pressure | `stress-ng` | Worker CPU | Bounded timeout |
| Disk pressure | Bounded `dd` file | Worker temporary disk | Remove file |
| DNS failure | iptables UDP 53 drop | Worker output | Delete exact rule |
| Clock skew | Bounded marker | Prepared service | Remove marker |
| Gray node | Delay plus 2% loss | Worker interface | Delete qdisc |

Explain why host-network faults require worker isolation.

## Failure model

Inside model:

- Crash-stop and crash-recovery of one chaos component.
- Omission and lost requests.
- Bounded packet loss.
- Bounded latency.
- Network partition scenarios.
- Clock skew up to plus/minus 500 ms.
- Bounded CPU and disk pressure.
- DNS failure.
- Slow-but-alive gray node.

Outside model:

- Simultaneous controller, watchdog, workers, and Kubernetes API loss.
- Byzantine workers intentionally lying.
- Kernel corruption.
- Both-AZ loss.
- Compromised AWS credentials.
- Faults beyond configured hard limits.

# Part V — Correctness and evidence

## State machine

Create a polished state diagram:

```text
Pending -> Validating -> Armed -> Running -> Cleaning -> Verifying -> Completed
                |                    |                           |
                v                    v                           v
             Rejected            Aborting                  Failed Safe
                                      |
                                      v
                                   Cleaning
```

Explain every transition and trigger.

## Safety invariants

Explain:

- Blast radius never exceeds declared 5% admission ceiling.
- Every active fault has a deadline.
- Completed state implies no active fault.
- Alarm prevents further experiment escalation.
- Cleanup is idempotent.
- Missing monitoring causes rejection or abort.
- Controller failure does not remove watchdog or local deadline.

## Automated validation results

Include:

- Five original safety tests passed.
- Deterministic 10,000-case blast-radius test passed.
- Nine experiment definitions validated.
- Thirteen YAML manifests parsed.
- Two Kubernetes nodes Ready.
- All pods healthy.
- Controller healthy.
- Watchdog healthy.
- Prometheus Ready.
- All configured Prometheus targets Up.
- Inventory and Fraud available.
- No residual faults.
- Grafana healthy.
- Final line: **ALL AUTOMATED VALIDATION CHECKS PASSED**.

## Live campaign results

Include this measured table:

| Fault | Runs | Requests | Availability | p50 | p99 | p99.9 |
|---|---:|---:|---:|---:|---:|---:|
| Pod kill before fix | 5 | 90 | 11.11% | 3.92 ms | 2003.07 ms | 2003.18 ms |
| CPU pressure | 5 | 250 | 100% | 4.37 ms | 6.97 ms | 10.40 ms |
| Disk pressure | 5 | 253 | 100% | 4.35 ms | 5.63 ms | 6.57 ms |
| Clock-skew marker | 5 | 250 | 100% | 4.33 ms | 5.89 ms | 10.64 ms |
| Pod kill after two-replica fix | 5 | 268 | 100% | 6.68 ms | 15.30 ms | 51.27 ms |

Explain:

- One original pod-kill run entered `failed_safe` because immediate recovery verification failed.
- One separate pod-kill run was rejected because Prometheus still showed degraded steady state.
- These are correct fail-closed outcomes, not test harness errors.
- Bootstrap 95% intervals were calculated for p99.
- Wilson 95% intervals were calculated for availability.

## Real weakness and fix

Create a before/after infographic:

```text
Weakness:
Single inventory replica
    |
Pod killed -> zero healthy inventory replicas -> request timeouts
    |
Fix:
Scale inventory to two replicas
    |
Rerun same five pod-kill experiments
    |
Availability: 11.11% -> 100%
p99: 2003.07 ms -> 15.30 ms
p99 reduction: approximately 99.24%
```

State that increasing replicas has a cost and does not replace correct readiness, database redundancy, or anti-affinity.

# Part VI — Problems discovered while building

Create a troubleshooting timeline:

1. `t3.micro` had insufficient RAM; K3s SQL and API timed out.
2. Resize to 8 GiB nodes restored control-plane responsiveness.
3. VPC and pod CIDRs overlapped; corrected to separate ranges.
4. Controller pod deletion erased local experiment history; added PVC.
5. Frontend LoadBalancer conflicted with Traefik; changed external frontend service to ClusterIP for the demonstration.
6. Chaos images produced ImagePullBackOff; imported immutable local images and used `imagePullPolicy: Never`.
7. Cleanup through load-balanced worker Service could hit the wrong worker; added EndpointSlice discovery and all-worker cleanup.

For every problem show:

- Symptom.
- Root cause.
- Fix.
- Lesson for junior engineers.

# Part VII — Honest limitations

Clearly state:

- Exact under-10-second proof must be rerun after deploying the all-worker cleanup fix.
- Only four fault types currently have five-run live campaign evidence.
- Gray-node repeated campaign is pending.
- Two additional weakness/fix/rerun cycles are pending.
- A verified three-service trace during failure is pending.
- Measured stable routing proving no more than 5% of real users is pending.
- Actual Cost Explorer total and cost per million requests are pending.
- The cluster has one control-plane node and is not production HA.
- Monitoring endpoints were temporarily public for demonstration and should be closed.

# Part VIII — Beginner operations and viva preparation

Include safe commands for:

- Checking nodes and pods.
- Checking controller/watchdog health.
- Checking worker active faults.
- Checking Prometheus readiness and targets.
- Running tests.
- Running campaign automation.
- Running exact cleanup timing.
- Running TLC.
- Archiving evidence.
- Revoking public security-group rules.
- Running `terraform destroy`.

Do not include real IP addresses or credentials.

Include at least 20 viva questions with short answers, including:

- Why K3s instead of EKS?
- Why two AZs?
- Why is five percent of pods not five percent of users?
- What is an SLO burn rate?
- Why use p99 instead of an average?
- What happens when Prometheus is down?
- What happens when the controller dies?
- Why did the first cleanup timing test fail?
- Why is cleanup idempotent?
- Why is a DaemonSet appropriate for workers?
- Why are privileged workers dangerous?
- What does TLA+ prove?
- What does property testing prove?
- Why did two replicas fix pod-kill availability?
- Why did `t3.micro` fail?
- Why must CIDRs not overlap?
- What is the difference between Prometheus and Grafana?
- What is the difference between OpenTelemetry and Jaeger?
- What is a gray failure?
- What remains incomplete?

# References

Include official references, with titles and URLs, for:

- Kubernetes documentation.
- K3s documentation.
- AWS EC2, VPC, EBS, and Availability Zones.
- Terraform documentation.
- Prometheus documentation.
- Grafana documentation.
- OpenTelemetry documentation.
- Jaeger documentation.
- Linux `tc-netem` manual.
- TLA+ documentation.
- Google SRE workbook material on SLOs and error budgets.

# Screenshot placeholders

Reserve attractive framed placeholders for:

- `[INSERT: kubernetes-nodes-ready.png]`
- `[INSERT: all-pods-running.png]`
- `[INSERT: prometheus-targets-up.png]`
- `[INSERT: grafana-chaos-platform-overview.png]`
- `[INSERT: chaos-dashboard-31-experiments.png]`
- `[INSERT: pod-kill-completed-json.png]`
- `[INSERT: inventory-before-after-results.png]`
- `[INSERT: automated-validation-summary.png]`
- `[INSERT: worker-faults-empty.png]`
- `[INSERT: aws-cost-explorer.png]`

Each placeholder must include a caption explaining what the screenshot should prove.

# Final quality checks

Before returning the PDF:

- Verify every diagram is readable at 100% zoom.
- Verify no arrows cross labels unnecessarily.
- Verify every abbreviation is defined.
- Verify diagrams use consistent colors and icons.
- Verify no sensitive information appears.
- Verify all result numbers exactly match the supplied values.
- Verify no pending work is presented as completed.
- Verify Prometheus and Grafana are not described as the same tool.
- Verify OpenTelemetry and Jaeger are not described as the same tool.
- Verify the controller, watchdog, and worker responsibilities are distinct.
- Verify the all-worker EndpointSlice cleanup fix is accurately explained.
- Return the final downloadable PDF and a separate editable source document.

