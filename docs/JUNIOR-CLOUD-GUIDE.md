# Beginner's Guide to the Hypothesis-Driven Chaos Platform

## Who this guide is for

This guide is for a junior cloud engineer who knows basic programming but is new to AWS, Kubernetes, distributed systems, observability, and chaos engineering. It explains what the project does, why each component exists, how the pieces communicate, what was tested, and how to interpret the measured results.

## 1. The problem in simple words

An online shop is made of many services. Checkout depends on payment, inventory, fraud checks, email, shipping, currency conversion, product data, and other components. A failure in one place can spread through the system.

Chaos engineering introduces controlled failures to answer questions such as:

- Does the service recover when a pod dies?
- What happens when a dependency becomes slow?
- Does packet loss create a retry storm?
- Can safety controls stop an experiment before customers are harmed?
- What happens if the chaos tool itself crashes?

The important idea is that chaos engineering is not random destruction. Every experiment needs:

1. A steady-state hypothesis describing normal behavior.
2. A small, approved blast radius.
3. A bounded fault with a deadline.
4. Live safety monitoring.
5. Automatic cleanup.
6. A recovery check.

## 2. Project requirements

The main targets are:

| Requirement | Target |
|---|---:|
| Business services | 12 |
| Kubernetes nodes | At least 2 in different availability zones |
| Monthly availability | 99.9% |
| Monthly error budget | 43.2 minutes |
| Checkout p50 | At most 300 ms |
| Checkout p99 | At most 1 second |
| Checkout p99.9 | At most 2 seconds |
| Baseline throughput | 100 requests/second |
| Burst throughput | 2,000 requests/second |
| User blast radius | At most 5% |
| Alarm-to-cleanup target | At most 10 seconds |
| Cloud cost | Below USD 40 |

For a 30-day month:

```text
30 x 24 x 60 = 43,200 minutes
43,200 x (1 - 0.999) = 43.2 minutes
```

This means a 99.9% availability target allows 43.2 minutes of downtime per month.

## 3. Cloud concepts used in this project

### AWS Region

An AWS Region is a geographical area containing multiple data centers. The demonstration used `eu-north-1`.

### Availability Zone

An Availability Zone, or AZ, is an isolated group of data centers inside a Region. The project used one node in `eu-north-1a` and another in `eu-north-1b`. This prevents one AZ failure from automatically removing every node.

### VPC

A Virtual Private Cloud is the private network containing the instances. Subnets divide the network. A security group works like a stateful firewall controlling which ports can be reached.

### EC2

EC2 provides virtual machines. Each machine runs Ubuntu and K3s. The successful demonstration used two `m7i-flex.large` instances because 1 GiB `t3.micro` instances could not run the control plane and workload reliably.

### EBS

Elastic Block Store provides persistent disks for EC2. The volumes are encrypted and removed when the temporary environment is destroyed.

### Terraform

Terraform describes cloud infrastructure as code. Instead of creating every VPC, subnet, security group, and instance manually, Terraform compares the desired configuration with AWS and performs the required changes.

Important commands:

```text
terraform init      Download providers
terraform plan      Preview changes
terraform apply     Create or update resources
terraform destroy   Delete managed resources
```

Terraform state maps configuration resources to real cloud resources. It may contain sensitive operational information and must not be committed publicly.

## 4. Kubernetes and K3s concepts

Kubernetes schedules containers, restarts failed workloads, provides service discovery, and stores desired state.

K3s is a lightweight Kubernetes distribution. It was chosen instead of EKS because it has no separate managed control-plane charge and gives the project direct access to node networking. The trade-off is that the team manages the control plane.

### Node

A node is a machine that runs Kubernetes workloads. The project has a control-plane node and a worker node.

### Pod

A pod is Kubernetes's smallest scheduling unit. It usually contains one application container. When a pod dies, a Deployment can create a replacement.

### Deployment

A Deployment declares how many replicas of a service should run. If `replicas: 2`, Kubernetes attempts to keep two pods alive.

### Service

A Service gives a stable virtual address to a changing set of pods. A `ClusterIP` is internal. A `NodePort` exposes a port on each node.

### DaemonSet

A DaemonSet runs one pod on every eligible node. The chaos worker is a DaemonSet because faults may need to be applied on either node.

### Namespace

Namespaces divide cluster objects. This project uses namespaces such as `online-boutique`, `monitoring`, and `chaos-system`.

### RBAC and ServiceAccount

Role-Based Access Control limits what a component can do. The chaos-agent ServiceAccount can read worker EndpointSlices and delete approved pods. It should not receive unrelated permissions.

## 5. The 12-service target system

The business services are:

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

Redis, PostgreSQL, Prometheus, Grafana, Jaeger, the load generator, and the chaos components support the application but are not counted as business microservices.

Microservices create distributed-system problems because every network call can fail, time out, arrive late, or be repeated. A healthy process is not always a healthy service. For example, an inventory API may return health status while its database is unreachable.

## 6. Chaos platform architecture

### Complete architecture at a glance

```mermaid
flowchart TB
    USER[Synthetic users] --> FRONT[Online Boutique frontend]
    OP[Operator] --> DASH[Chaos Control dashboard]

    subgraph AWS[AWS eu-north-1]
      subgraph AZA[Availability Zone A]
        SERVER[K3s control-plane node]
      end
      subgraph AZB[Availability Zone B]
        WORKER[K3s worker node]
      end

      subgraph APP[online-boutique namespace]
        FRONT --> SHOP[Checkout and business services]
        SHOP --> DATA[(PostgreSQL and Redis)]
      end

      subgraph CHAOS[chaos-system namespace]
        DASH --> CTRL[Controller]
        CTRL --> CW[Chaos workers]
        WATCH[Independent watchdog] --> CW
        CTRL --> STORE[(Persistent history)]
      end

      subgraph OBS[monitoring namespace]
        PROM[Prometheus] --> GRAF[Grafana]
        OTEL[OpenTelemetry Collector] --> JAEGER[Jaeger]
      end

      SHOP --> PROM
      CTRL --> PROM
      CTRL --> CW
      SERVER --- WORKER
    end
```

The whole project has five layers:

```text
Layer 1 - User and presentation
  Synthetic users / load generator
  Online Boutique frontend
  Chaos Control dashboard
  Grafana dashboards
  Jaeger trace viewer

Layer 2 - E-commerce application
  Frontend, Cart, Checkout, Currency, Email, Payment,
  Product Catalog, Recommendation, Shipping, Advertisement,
  Inventory Reservation, and Fraud Detection

Layer 3 - Chaos safety system
  Chaos Controller
  Independent Watchdog
  Chaos Worker DaemonSet
  Persistent Experiment Store

Layer 4 - Observability
  Prometheus
  kube-state-metrics
  OpenTelemetry Collector
  Jaeger
  Structured application and experiment logs

Layer 5 - Cloud and orchestration
  Terraform
  AWS VPC and Security Group
  EC2 in two Availability Zones
  Encrypted EBS
  K3s / Kubernetes
  containerd and Docker image builds
```

The physical and logical deployment is:

```text
AWS Region: eu-north-1

Internet / Operator
  |
  +-- TCP 30080 --> Chaos dashboard and controller API
  +-- TCP 30300 --> Grafana (temporary demonstration access)
  +-- TCP 30090 --> Prometheus (temporary demonstration access)
  |
  v
AWS VPC
  |
  +-- Public Subnet, Availability Zone eu-north-1a
  |     EC2 K3s control-plane node
  |       - Kubernetes API and scheduler
  |       - Application pods
  |       - Monitoring pods
  |       - One chaos worker
  |
  +-- Public Subnet, Availability Zone eu-north-1b
        EC2 K3s worker node
          - Application pods
          - Monitoring pods
          - One chaos worker

Kubernetes namespaces
  online-boutique --> business services, PostgreSQL, Redis, load generator
  monitoring      --> Prometheus, Grafana, Jaeger, OTel, kube-state-metrics
  chaos-system    --> controller, watchdog, workers, persistent history
```

### Why two Availability Zones?

The two EC2 nodes are placed in separate Availability Zones. This satisfies the minimum geographic failure-domain requirement and demonstrates that workloads can be distributed. It does not provide a highly available control plane because there is only one K3s server. A production cluster would normally use three control-plane nodes or a managed Kubernetes service.

### Network architecture

The VPC gives nodes private addresses and controlled internet access. Public subnets and an Internet Gateway were used for speed and cost. A production design would normally use private worker subnets, a bastion or AWS Systems Manager, TLS, authentication, and a load balancer.

The corrected address spaces do not overlap:

```text
AWS VPC network:       10.60.0.0/16
K3s pod network:       10.52.0.0/16
K3s service network:   10.53.0.0/16
```

The initial deployment accidentally used the same range for the VPC and pods. That produced routing failures and taught an important cloud lesson: underlay networks and overlay pod networks must not overlap.

### Application request flow

A normal shopping request follows a path similar to:

```text
User
  -> Frontend
      -> Product Catalog
      -> Currency
      -> Cart -> Redis
      -> Recommendation
      -> Advertisement
      -> Checkout
          -> Payment
          -> Shipping
          -> Email
```

The custom Inventory Reservation and Fraud Detection services are deployed and monitored independently. Full integration of both custom services into the checkout call chain remains future work and is required before claiming a trace through those services.

### Experiment-control flow

```mermaid
sequenceDiagram
    participant O as Operator
    participant C as Controller
    participant P as Prometheus
    participant W as Watchdog
    participant A as Chaos Worker
    participant T as Target Service

    O->>C: Submit experiment and hypothesis
    C->>P: Check steady state and fresh metrics
    P-->>C: SLO currently healthy
    C->>C: Enforce blast radius <= 5%
    C->>W: Register fault IDs and 3 s lease
    C->>A: Inject bounded fault
    A->>T: Apply pod/resource/network fault
    loop Every second
        C->>W: Renew lease
        C->>P: Evaluate SLO and burn rate
    end
    C->>A: Idempotent cleanup on every worker
    C->>P: Verify recovered steady state
    C-->>O: Completed or Failed Safe
```

```text
Operator or dashboard
  -> POST /api/experiments to Controller
      -> Validate experiment schema
      -> Query Prometheus steady-state metrics
      -> Check declared blast radius <= 5%
      -> Check watchdog health
      -> Register fault IDs and three-second lease with Watchdog
      -> Send injection request to Chaos Worker
      -> Mark experiment Running
      -> Renew watchdog lease every second
      -> Query SLO and burn-rate signals
      -> Clean normally, or abort when a signal fails
      -> Contact every worker endpoint for idempotent cleanup
      -> Recheck the steady-state hypothesis
      -> Persist Completed or Failed Safe result
```

### Monitoring flow

```mermaid
flowchart LR
    APPS[Application services] -->|/metrics| PROM[Prometheus]
    K8S[Kubernetes API] --> KSM[kube-state-metrics]
    KSM --> PROM
    CTRL[Chaos controller] -->|safety metrics| PROM
    PROM -->|PromQL| GRAF[Grafana dashboards]

    APPS -->|OTLP spans| OTEL[OpenTelemetry Collector]
    OTEL --> JAEGER[Jaeger trace viewer]
```

```text
Inventory / Fraud / Chaos Controller / Kubernetes
  -> expose metrics
  -> Prometheus scrapes metrics at intervals
  -> Prometheus stores time series
  -> Grafana sends PromQL queries to Prometheus
  -> Grafana displays health, request rate, latency, faults, and blast radius

Instrumented services
  -> send OpenTelemetry spans
  -> OpenTelemetry Collector batches and exports spans
  -> Jaeger stores and displays traces
```

### Hidden-fault recovery flow

```mermaid
sequenceDiagram
    participant C as Controller
    participant W as Watchdog
    participant A as All workers
    participant K as Kubernetes
    participant S as Persistent store

    C->>W: Register 3-second lease
    C->>A: Start fault with hard deadline
    C->>W: Renew lease every second
    K-xC: Examiner deletes controller pod
    Note over W: Lease expires
    W->>K: Discover worker EndpointSlices
    W->>A: Send cleanup to every endpoint
    A->>A: Idempotent cleanup
    K->>C: Create replacement controller
    C->>S: Reload experiment history
```

```text
Controller starts fault
  -> Watchdog stores lease expiring in three seconds
  -> Worker stores fault and hard deadline on disk

Examiner deletes Controller
  -> Lease is no longer renewed
  -> Watchdog discovers all worker EndpointSlices
  -> Watchdog sends cleanup to every worker
  -> Worker-local deadline is an additional fallback
  -> Kubernetes Deployment creates a replacement Controller
  -> Replacement Controller reloads persistent history
```

This design avoids relying on one safety process. The hidden-fault test found that a load-balanced Service could send cleanup to the wrong worker. EndpointSlice discovery was added so every worker receives cleanup.

### Controller

The controller accepts experiment specifications and implements the experiment state machine. It validates safety, instructs workers, monitors Prometheus, cleans faults, and stores experiment history.

### Worker

The worker performs low-level actions. It is privileged because Linux networking commands require host capabilities. Privilege is dangerous, so worker ports must remain private and fault targets must be controlled.

### Independent watchdog

The watchdog is a separate process. The controller renews a three-second lease. If renewal stops, the watchdog sends cleanup to every worker endpoint.

### Dashboard

The dashboard shows controller health, the 5% ceiling, the 10-second target, and experiment history. It is a control view, not a replacement for Grafana.

### Persistent experiment store

Experiment history is written to a persistent volume. Without this volume, deleting the controller pod also deletes its local history. This was discovered during the hidden-controller-failure demonstration and fixed.

## 6.1 Programs and tools used

### AWS CloudShell

CloudShell is a browser-based Linux terminal authenticated to the AWS account. It was used to run Terraform, AWS CLI, SSH, test scripts, and campaign automation without storing AWS access keys in the repository.

### AWS CLI

The AWS Command Line Interface queries and changes AWS resources. It was used to create an SSH key pair, inspect instances, modify temporary security-group rules, and retrieve deployment information.

### Git and GitHub

Git records source history. GitHub stores the shared repository. Deployment nodes clone the repository, build images, and apply manifests from a known commit.

### Docker

Docker builds container images from Dockerfiles. Images package application code and dependencies consistently. The built images were imported into K3s's containerd image store.

### containerd

containerd is the runtime used by K3s to start containers. Docker built images, while `k3s ctr images import` placed them into containerd.

### K3s

K3s is the Kubernetes distribution managing pods, networking, Services, Deployments, DaemonSets, storage claims, RBAC, and self-healing.

### FastAPI

FastAPI is the Python web framework used by the custom Inventory, Fraud, Controller, Watchdog, and Worker APIs. Pydantic validates experiment JSON into typed models.

### PostgreSQL

PostgreSQL stores inventory and reservation data. Row locks protect concurrent reservation updates. A PersistentVolumeClaim stores the database files.

### Redis

Redis is the fast in-memory data store used by the Online Boutique cart service.

### Prometheus

Prometheus is a pull-based monitoring system. It regularly requests `/metrics` endpoints and stores labeled time series. PromQL queries produce availability, request-rate, histogram, and chaos-safety values.

Important Prometheus concepts:

- Target: an endpoint Prometheus scrapes.
- Metric: a named numeric measurement.
- Label: a key/value dimension such as `job` or `instance`.
- Counter: a value that normally increases.
- Gauge: a value that can rise or fall.
- Histogram: counts observations in latency buckets.
- PromQL: Prometheus's query language.

### prometheus-fastapi-instrumentator

This library automatically adds HTTP request counters and duration histograms to the custom FastAPI services.

### kube-state-metrics

kube-state-metrics reads the Kubernetes API and converts object state into Prometheus metrics. It reports desired and ready replicas, pod phases, restarts, node state, and other cluster facts. It does not measure CPU directly; metrics-server provides resource usage.

### Grafana

Grafana is the visualization layer. It does not collect metrics itself. It queries Prometheus and renders panels. The project dashboard includes:

- Healthy target count.
- Service availability.
- Requests per second.
- p50, p99, and p99.9 latency.
- Active chaos experiments.
- Active faults.
- Declared user blast radius.

### OpenTelemetry

OpenTelemetry is a vendor-neutral standard and set of libraries for metrics, logs, and traces. The collector receives OTLP data, batches it, and exports traces to Jaeger.

### Jaeger

Jaeger displays distributed traces. A trace contains spans representing operations in services. It helps identify which dependency added delay or returned an error. The infrastructure is active, but a verified custom three-service trace is still a stated limitation.

### Linux `tc netem`

Traffic Control Network Emulation injects latency and packet loss. Because the worker uses host networking, these faults are node-wide and require a properly isolated canary node.

### `stress-ng`

`stress-ng` creates controlled CPU pressure. It runs asynchronously so the worker API remains responsive to cleanup calls.

### `iptables`

iptables controls Linux network filtering. A temporary scoped rule can drop DNS traffic. Cleanup removes the exact rule idempotently.

### TLA+ and TLC

TLA+ describes the abstract state machine mathematically. TLC explores bounded states and checks invariants. It complements tests but does not replace implementation testing.

### Python `unittest`

The test framework runs safety, persistence, campaign-construction, and endpoint-cleanup tests.

### ReportLab

ReportLab generates this PDF from the Markdown handbook. The source remains editable and the PDF can be rebuilt deterministically.

## 6.2 Repository architecture

```text
chaos_platform/
  api.py                 Dashboard and experiment HTTP API
  controller.py          Admission, state machine, monitoring, cleanup
  watchdog.py            Independent lease-based cleanup
  worker.py              Fault primitives and local deadlines
  worker_endpoints.py    Discover and clean every worker
  models.py              Typed experiment and result schemas
  prometheus.py          Prometheus query client
  store.py               Persistent experiment history

experiments/             Declarative experiment YAML files
formal/                  TLA+ model and TLC configuration
infrastructure/
  terraform/aws/         VPC, subnets, security group, EC2, EBS
  kubernetes/            Application and platform manifests
monitoring/              Prometheus, Grafana, Jaeger, OTel manifests
scripts/                 Deployment, campaign, evidence, TLC, PDF tools
target_application/      Online Boutique and custom services
tests/                   Safety and automation tests
docs/                    Runbooks, templates, prompt, and handbook
```

## 7. Experiment lifecycle

The states are:

```text
Pending
  -> Validating
  -> Armed
  -> Running
  -> Cleaning
  -> Verifying
  -> Completed
```

Alternative paths are:

```text
Validating -> Rejected
Running -> Aborting -> Cleaning
Verifying -> Failed Safe
```

### Validating

The controller checks that:

- The experiment has a hypothesis.
- The declared user exposure is no more than 5%.
- The target is marked chaos-eligible.
- The watchdog is healthy.
- Prometheus data is current.
- The steady-state query passes.

### Armed

The request is safe enough to start, but the fault is not confirmed active yet.

### Running

The fault has been accepted by the worker. The controller renews the watchdog lease and evaluates safety signals.

### Cleaning

Cleanup is sent to every worker endpoint. Cleanup is idempotent, meaning it is safe to repeat.

### Verifying

The original hypothesis is checked again. If it passes, the experiment completes. If the system has not recovered or metrics are unavailable, the experiment enters `failed_safe`.

## 8. Blast radius and SLO burn rate

Blast radius describes how much of the system or user population is exposed. Five percent of pods is not necessarily five percent of users. A proper implementation uses stable user assignment, for example:

```text
hash(user_id) mod 10,000 < 500
```

The same user stays in the same cohort. The current platform enforces the declared 5% ceiling at admission, while complete measured user-cohort routing remains a limitation to state honestly.

For an SLO target `S` and observed error rate `e`:

```text
burn rate = e / (1 - S)
```

For a 99.9% SLO, the allowed error fraction is `0.001`. A 1% error rate burns the budget ten times faster than allowed.

## 9. Fail-safe cleanup

There are multiple cleanup paths:

1. Normal controller cleanup.
2. Independent watchdog cleanup after lease expiry.
3. Worker-local deadline cleanup.

The worker stores active fault records on disk. If it restarts, it reloads records and removes expired faults.

A timing test exposed a real bug: cleanup through a load-balanced Service could reach the wrong DaemonSet worker. The fix discovers every worker EndpointSlice and sends cleanup to every endpoint. This is why failure tests are valuable: they test the safety mechanism itself, not only the application.

## 10. Fault types

### Pod kill

The worker asks Kubernetes to delete a pod. The Deployment creates a replacement. This tests redundancy and readiness.

### Network latency

`tc netem delay` adds delay to a network interface. In the current implementation this is node-wide, so it must only be used on an isolated canary worker.

### Packet loss

`tc netem loss` drops a configured fraction of packets. It can reveal bad retry behavior and missing timeouts.

### CPU pressure

`stress-ng` consumes CPU for a bounded duration. The worker starts it asynchronously so its API remains responsive for safety commands.

### Disk pressure

A bounded file write consumes I/O and space. Limits prevent filling the whole disk.

### DNS failure

A scoped firewall rule drops DNS traffic. In the current host-network design this can affect a whole worker and therefore requires isolation.

### Clock skew

Changing the host clock is unsafe. The demonstration uses a bounded application clock marker. Prepared services can read the marker to simulate offsets up to plus or minus 500 ms.

### Gray node

A gray node is alive but slow. The experiment adds latency and small packet loss while the node remains `Ready`. This differs from crash-stop failure.

## 11. Observability

### Prometheus

Prometheus scrapes numeric time-series metrics. An `up` value of `1` means a target was scraped successfully.

### Grafana

Grafana queries Prometheus and displays dashboards. The project dashboard shows target health, custom-service request rate, latency percentiles, active experiments, active faults, and blast radius.

### Histograms and percentiles

Latency histograms count observations in buckets. Prometheus uses `histogram_quantile` to estimate percentiles.

- p50 is the median.
- p99 means 99% of observations are no higher than this value.
- p99.9 shows extreme tail behavior.

Averages can hide rare but serious delays, which is why the rubric requires percentiles.

### Jaeger and OpenTelemetry

OpenTelemetry carries trace spans between services. Jaeger stores and visualizes traces. The infrastructure is deployed, but a verified three-service trace through the custom fraud and inventory path remains future integration work.

## 12. Correctness evidence

The property suite includes:

- 10,000 generated blast-radius cases.
- Rejection when the chaos-eligibility label is missing.
- Persistent store recovery.
- Worker restart and deadline cleanup.
- Idempotent cleanup.
- Campaign-request construction tests.
- Verification that cleanup contacts every worker.

The TLA+ model represents state transitions and checks invariants such as:

- Blast radius is never above 5%.
- An active fault has a deadline.
- A completed experiment has no active fault.
- An alarm prevents continued running.

TLA+ checks the abstract model under bounded assumptions. It does not prove the Python interpreter, Linux kernel, AWS, or network implementation.

## 13. Automated validation result

The automated validation reported:

- Five original safety tests passed.
- 10,000 generated cases passed.
- Nine experiment definitions validated.
- Thirteen YAML documents parsed.
- Two Kubernetes nodes were Ready.
- All pods were healthy.
- Controller and watchdog were healthy.
- Prometheus and all configured targets were Up.
- Inventory and fraud were available.
- Both workers had no residual faults.
- Grafana was healthy.

Final line:

```text
ALL AUTOMATED VALIDATION CHECKS PASSED
```

## 14. Live campaign results

Twenty automated live experiments were completed:

- Five pod-kill runs.
- Five CPU-pressure runs.
- Five disk-pressure runs.
- Five clock-skew-marker runs.

Nineteen completed normally. One pod-kill run entered `failed_safe` because steady state was not restored at the immediate verification point. A separate run was rejected because Prometheus still showed a degraded steady state. Both outcomes demonstrate fail-safe behavior instead of success-shaped fallback.

Measured pre-fix results were:

| Fault | Runs | Availability | p50 | p99 | p99.9 |
|---|---:|---:|---:|---:|---:|
| Pod kill | 5 | 11.11% | 3.92 ms | 2003.07 ms | 2003.18 ms |
| CPU pressure | 5 | 100% | 4.37 ms | 6.97 ms | 10.40 ms |
| Disk pressure | 5 | 100% | 4.35 ms | 5.63 ms | 6.57 ms |
| Clock-skew marker | 5 | 100% | 4.33 ms | 5.89 ms | 10.64 ms |

Confidence intervals were calculated using bootstrap resampling for p99 and Wilson intervals for availability.

## 15. Real weakness, fix, and rerun

### Weakness

Inventory had one replica. Killing it removed the only service instance until Kubernetes created a replacement.

### Before fix

- Availability: 11.11%.
- p99: 2003.07 ms.
- One run entered `failed_safe`.

### Fix

Inventory was scaled to two replicas.

### Identical five-run rerun

- Availability: 100%.
- p50: 6.68 ms.
- p99: 15.30 ms.
- p99.9: 51.27 ms.

Availability improved by 88.89 percentage points. p99 decreased by approximately 99.24%. This is strong evidence that redundancy fixed the observed weakness.

## 16. Lessons from failures during deployment

### Insufficient instance size

The first `t3.micro` nodes had about 1 GiB RAM. K3s API requests timed out and database operations became extremely slow. Moving to 8 GiB nodes restored reliable operation.

### Network CIDR overlap

The original VPC and K3s pod network both used `10.42.0.0/16`. This caused routing conflicts. The corrected source uses separate VPC, pod, and service ranges.

### Controller history loss

Experiment history disappeared when the controller pod was deleted. A persistent volume and `CHAOS_STORE=/data/experiments.json` fixed it.

### Load-balanced cleanup

The watchdog could clean the wrong worker because the Service selected both DaemonSet pods. EndpointSlice discovery now targets every worker.

These are not embarrassing errors to hide. They are distributed-system weaknesses discovered and corrected through testing.

## 17. What is still incomplete

The project should not claim 100% completion unless this work is performed:

- Exact under-10-second cleanup proof after deploying the all-worker cleanup fix.
- At least two additional live fault types for six-type campaign breadth.
- Repeated gray-node runs.
- Two more real weakness/fix/rerun cycles.
- A verified trace crossing at least three services during failure.
- Measured user-cohort routing proving no more than 5% exposure.
- Actual Cost Explorer total and cost per million requests.

Being explicit about limitations is part of professional engineering.

## 18. Useful commands

Check nodes:

```bash
sudo k3s kubectl get nodes -o wide
```

Check all pods:

```bash
sudo k3s kubectl get pods -A -o wide
```

Check worker faults:

```bash
sudo k3s kubectl exec -n chaos-system POD_NAME -- curl -fsS http://127.0.0.1:8081/faults
```

Check controller health:

```bash
curl http://SERVER:30080/health
```

Check Prometheus readiness:

```bash
curl http://SERVER:30090/-/ready
```

Run local tests:

```bash
python -m unittest tests.test_safety_properties tests.test_campaign_scripts tests.test_worker_endpoints -v
```

Run TLC:

```bash
python scripts/run_tlc.py results/tlc
```

Destroy the AWS environment:

```bash
terraform destroy
```

## 19. Viva questions and short answers

### Why K3s instead of EKS?

K3s avoids a separate managed control-plane charge, is quick to create and destroy, and gives direct node-level access. The trade-off is self-management.

### Why is five percent of pods not five percent of users?

Pods receive different amounts of traffic. User exposure must be measured or routed using stable user identity, not inferred from pod count.

### What happens when the controller dies?

Lease renewal stops. The watchdog discovers every worker and sends cleanup. Worker-local deadlines provide another safety path. Kubernetes recreates the controller.

### Why must cleanup be idempotent?

The controller, watchdog, and worker deadline may all attempt cleanup. Repeated cleanup must produce the same safe state without causing a new failure.

### What happens if Prometheus is unavailable?

The platform fails closed: it rejects new experiments or aborts a running one because safety cannot be verified.

### Why are privileged workers risky?

They can change host networking and consume resources. Their ports stay private, permissions are limited, and experiments require admission control and deadlines.

### What does the formal model prove?

It checks bounded abstract state transitions and invariants. It does not prove every implementation layer or cloud service.

## 20. Summary

This project combines cloud infrastructure, Kubernetes orchestration, distributed safety logic, observability, formal reasoning, property tests, and real failure experiments.

The most important lesson is that safe chaos engineering requires independent cleanup. The system being tested can fail, the chaos controller can fail, and monitoring can fail. Safety cannot depend on one process behaving perfectly.

