# Project Handoff Memory

Last updated: 2026-12-24

## 1. Purpose of this file

This is the complete handoff for the next engineering agent. Read this file before changing code or giving deployment instructions. It records what was built, what was actually demonstrated, measured results, live AWS state, known defects, fixes, limitations, and the shortest safe path to completion.

Do not add credentials, private keys, K3s tokens, AWS account IDs, IAM identities, passwords, Terraform state, or other secrets to this file.

## 2. Project objective

Build a team-owned hypothesis-driven chaos engineering platform for a 12-service Kubernetes e-commerce system.

Topic requirements:

- Custom team-built agent; do not use Chaos Mesh or Litmus as the core algorithm.
- Pod kill, latency, packet loss, CPU pressure, disk pressure, DNS failure, clock skew, and gray-node fault support.
- A steady-state hypothesis for every experiment.
- Maximum 5% user exposure.
- Automatic abort on SLO burn rate.
- Target cleanup within 10 seconds after an alarm.
- Fail-safe behavior when the chaos agent/controller itself is faulted.
- At least three real weaknesses, fixes, and identical reruns.

General rubric requirements:

- At least five nodes/pods across two availability zones or simulated regions.
- Written failure model.
- p50, p99, p99.9, throughput, availability, durability, and error budget.
- Little's law or queueing-based sizing estimate.
- TLA+/property/linearizability correctness evidence.
- At least six fault types, five live runs each.
- Prometheus metrics, structured logs, and a trace crossing at least three services.
- Environment below USD 40.
- One-command deployment.

## 3. Repository and branch state

Repository:

`https://github.com/Epochry-Lab/hypothesis-driven-chaos-platform`

Branch: `main`

Important pushed commits:

- `f6da245` — Add fail-safe chaos engineering platform
- `bf2faef` — Harden AWS deployment and experiment workflow
- `bfb85c7` — Automate live chaos campaign evidence
- `3b8cdc2` — Fix worker cleanup and add architecture handbook
- `f168704` — Mark generated PDFs as binary

The user explicitly requested that commits must not contain a `Co-authored-by` trailer. Continue honoring that request.

At the time this handoff was written, `docs/PDF-GENERATION-PROMPT.md` was newly created locally and had not yet been committed or pushed. Run `git status --short` before doing anything else.

## 4. Current architecture

### AWS physical architecture

- Region used for the demonstration: `eu-north-1`.
- Two EC2 nodes in separate availability zones.
- One K3s control-plane node in `eu-north-1a`.
- One K3s worker node in `eu-north-1b`.
- Successful nodes used `m7i-flex.large` because `t3.micro` lacked enough memory.
- Encrypted 30 GiB gp3 EBS root volumes.
- VPC, two public subnets, Internet Gateway, route table, and security group managed by Terraform.
- K3s was used instead of EKS to avoid a separate control-plane charge and retain node-level control.

Corrected source CIDRs:

- VPC: `10.60.0.0/16`
- K3s pods: `10.52.0.0/16`
- K3s services: `10.53.0.0/16`

The live cluster was created before the corrected VPC source was pulled, so the currently running nodes still had private addresses in the earlier `10.42.x.x` VPC range while pod addresses used `10.52.x.x`. Do not run `terraform apply` against the live environment after pulling the corrected source because it may replace networking and instances. Finish evidence collection, destroy, then recreate if needed.

### Kubernetes namespaces

`online-boutique`:

- Frontend
- Cart
- Checkout
- Currency
- Email
- Payment
- Product Catalog
- Recommendation
- Shipping
- Advertisement
- Inventory Reservation
- Fraud Detection
- Redis
- PostgreSQL
- Load generator

`monitoring`:

- Prometheus
- Grafana
- kube-state-metrics
- OpenTelemetry Collector
- Jaeger

`chaos-system`:

- Chaos controller Deployment
- Independent watchdog Deployment
- Chaos worker DaemonSet, one worker per node
- Dashboard/API
- Persistent experiment-history PVC
- `chaos-agent` ServiceAccount and RBAC

## 5. Main source layout

```text
chaos_platform/
  api.py                 FastAPI dashboard and experiment API
  controller.py          Admission, state machine, SLO loop, cleanup
  watchdog.py            Independent lease-based cleanup
  worker.py              Fault primitives, local deadline, persistent fault state
  worker_endpoints.py    EndpointSlice discovery and all-worker cleanup
  models.py              Pydantic experiment and result models
  prometheus.py          Prometheus query client
  store.py               JSON experiment-history persistence
  dashboard.html         Compact control dashboard

experiments/             Nine experiment YAML specifications
formal/                  TLA+ model and TLC configuration
infrastructure/
  terraform/aws/         VPC, subnet, security group, EC2, EBS
  kubernetes/            App and platform manifests
monitoring/              Prometheus/Grafana/Jaeger/OpenTelemetry manifests
scripts/                 Deploy, campaign, analysis, evidence, TLC, PDF tools
target_application/      Online Boutique and custom FastAPI services
tests/                   Safety and automation tests
docs/                    Runbooks, templates, prompts, handbook, PDF
```

## 6. Implemented chaos platform behavior

### Experiment states

Normal path:

```text
Pending -> Validating -> Armed -> Running -> Cleaning -> Verifying -> Completed
```

Alternative paths:

```text
Validating -> Rejected
Running -> Aborting -> Cleaning
Verifying -> Failed Safe
```

### Admission checks

- At least one steady-state hypothesis is required.
- `measured_user_percentage` is bounded to at most 5 by the Pydantic model.
- Selector must contain `chaos.epochry.io/eligible=true`.
- Watchdog must report healthy.
- Prometheus queries must return one fresh series.
- Every steady-state check must pass.
- Missing or stale safety data produces rejection or abort; there is no silent success fallback.

### SLO monitoring

Burn rate:

```text
observed error rate / (1 - SLO target)
```

The controller evaluates the configured error-rate query every polling interval and aborts when the threshold is reached.

### Fail-safe paths

1. Normal controller cleanup.
2. Independent watchdog cleanup after a renewable three-second lease expires.
3. Worker-local hard deadline and reaper.
4. Fault records persist across worker restart.
5. Cleanup is idempotent.
6. Experiment history persists through controller restart using a PVC and `CHAOS_STORE=/data/experiments.json`.

### All-worker cleanup fix

The first exact controller-failure timing test failed because cleanup was sent through the load-balanced `chaos-worker` Service. A DELETE request could reach a worker that did not own the fault.

Pushed fix:

- `chaos_platform/worker_endpoints.py` reads Kubernetes EndpointSlices for `chaos-worker`.
- Cleanup is sent to every ready worker endpoint.
- Controller and watchdog both use this helper.
- Watchdog uses the `chaos-agent` ServiceAccount.
- RBAC now allows reading discovery.k8s.io EndpointSlices.
- `tests/test_worker_endpoints.py` verifies every worker is contacted.

This fix was pushed, but at the last confirmed point it had not yet been proven live after rebuilding the AWS images. The next agent must confirm whether the user completed the rebuild/apply commands and reran `measure_controller_failure.py`.

## 7. Fault primitives

Implemented:

- `pod_kill`: Kubernetes pod deletion.
- `latency`: `tc qdisc replace ... netem delay`.
- `packet_loss`: `tc ... netem loss`, capped at 30%.
- `cpu_pressure`: asynchronous bounded `stress-ng` process.
- `disk_pressure`: bounded temporary `dd` file, max 512 MiB.
- `dns_failure`: temporary UDP port-53 iptables drop.
- `clock_skew`: bounded application marker, max plus/minus 500 ms; does not alter host clock.
- `gray_node`: bounded delay and 2% packet loss.

Important safety limitation:

Latency, packet loss, DNS, and gray-node primitives operate on a host-network worker interface. They are node-wide. `scripts/run_live_campaign.py` refuses these faults unless `--allow-node-faults` is provided. Only run them after proving the worker contains exclusively the intended canary cohort.

## 8. Observability

Prometheus currently scrapes:

- Prometheus itself
- kube-state-metrics
- Inventory FastAPI service
- Fraud FastAPI service
- Chaos controller

Grafana dashboard created during the session:

- Healthy target count
- Service availability
- Requests per second
- p50 latency
- p99 latency
- p99.9 latency
- Active experiments
- Active faults
- Declared blast radius

Only Inventory and Fraud have custom HTTP request/latency metrics in the current dashboard. Kubernetes readiness can cover all workloads, but full per-service application telemetry is not integrated.

OpenTelemetry Collector and Jaeger are deployed. A real trace crossing at least three services during failure has not been demonstrated. Inventory and Fraud are not fully integrated into the Online Boutique checkout path. Do not claim this requirement is complete.

## 9. Numeric requirements and sizing

- Monthly availability target: 99.9%.
- Error budget: 43.2 minutes per 30 days.
- Checkout p50: at most 300 ms.
- Checkout p99: at most 1 second.
- Checkout p99.9: at most 2 seconds.
- Baseline throughput: 100 requests/second.
- Burst: 2,000 requests/second.
- Declared blast radius: at most 5%.
- Alarm-to-cleanup target: at most 10 seconds.
- Cloud-cost ceiling: below USD 40.

Little's law:

- Baseline: `100 requests/s * 0.3 s = 30` concurrent requests.
- 20x burst: `2,000 requests/s * 0.3 s = 600` concurrent requests.

Measured stable user routing proving no more than 5% of actual users is not complete. The API enforces a declared 5% ceiling but that is not equivalent to measured user exposure.

## 10. Tests and formal model

Original safety tests:

- 10,000 deterministic generated blast-radius cases.
- Required eligibility-label validation.
- Persistent experiment-store recovery.
- Worker restart and deadline cleanup.
- Idempotent cleanup.

Automation tests:

- Valid campaign request construction.
- Node-wide faults require explicit opt-in.
- Terminal states are explicit.
- Cleanup contacts every worker endpoint.

At the latest local validation, nine focused tests passed.

TLA+ files:

- `formal/ChaosProtocol.tla`
- `formal/ChaosProtocol.cfg`

Model invariants include:

- Blast radius at most 5.
- Active faults have deadlines.
- Completed experiments have no active fault.
- Alarm means the experiment is not still Running.

TLC runner:

`python scripts/run_tlc.py OUTPUT_DIR`

It downloads a versioned TLA+ tools JAR, records SHA-256, runs TLC, saves output, and requires `No error has been found`.

At the last confirmed point, a successful live TLC output had not been reported by the user. Do not claim it passed until the output exists.

## 11. Automated validation result

The user ran the generated platform validation script in CloudShell. Confirmed result:

```text
ALL AUTOMATED VALIDATION CHECKS PASSED
```

Confirmed checks:

- 5 initial safety tests passed.
- 10,000 generated cases passed.
- 9 experiment specifications validated.
- 13 YAML files parsed.
- Evidence script syntax passed.
- Both Kubernetes nodes Ready.
- All pods Running or Completed.
- Controller healthy.
- Watchdog healthy.
- Prometheus Ready.
- All five Prometheus targets Up.
- Inventory and Fraud Up.
- No residual active faults.
- Grafana database healthy.
- AWS deployment metadata captured.

Validation evidence directory name:

`validation-20261223T190951Z`

This directory was added to the user's workspace separately and is ignored by Git because it contains live infrastructure addresses and operational metadata.

## 12. Live experiments and measurements

### Initial successful pod-kill demo

- Experiment: `inventory-pod-kill-demo`.
- Fault duration: 10 seconds.
- Final state: `completed`.
- State sequence: validating, armed, running, cleaning, verifying, completed.
- Fraud target Up = 1.
- Inventory target Up = 1 after recovery.

### Hidden controller-failure demo

- A bounded clock-skew marker fault was made active.
- Controller pod was deleted.
- Both workers later returned `[]` active faults.
- Replacement controller became Ready.
- Custom services remained Up.

The original manual timestamps did not precisely prove the 10-second requirement.

### Automated 20-run campaign

Four safe fault types were run five times each:

- 5 pod kills
- 5 CPU-pressure runs
- 5 disk-pressure runs
- 5 clock-skew-marker runs

Final state counts:

- 19 completed
- 1 failed-safe

A separate pod-kill run was rejected because the steady-state check had not yet recovered. This is evidence that fail-closed admission works.

Measured results:

| Fault | Requests | Runs | Availability | p50 ms | p99 ms | p99.9 ms |
|---|---:|---:|---:|---:|---:|---:|
| Pod kill, one replica | 90 | 5 | 11.11% | 3.9245 | 2003.0745 | 2003.1803 |
| CPU pressure | 250 | 5 | 100% | 4.3655 | 6.9694 | 10.4041 |
| Disk pressure | 253 | 5 | 100% | 4.35 | 5.6294 | 6.5651 |
| Clock-skew marker | 250 | 5 | 100% | 4.3315 | 5.8936 | 10.6372 |

The analyzer calculates bootstrap 95% p99 intervals and Wilson 95% availability intervals.

## 13. Real weakness, fix, and identical rerun

Weakness:

Inventory had one replica. Pod kill removed the only healthy inventory instance until Kubernetes launched a replacement.

Before fix:

- Availability: 11.11%.
- p99: approximately 2003.07 ms.
- p99.9: approximately 2003.18 ms.
- One run entered `failed_safe` because immediate recovery verification failed.

Fix applied live:

- Scaled Inventory Deployment to two replicas.

Post-fix identical five-run pod-kill campaign:

- Requests: 268.
- Runs: 5.
- Availability: 100%.
- p50: 6.68 ms.
- p99: 15.3007 ms.
- p99.9: 51.2656 ms.
- p99 bootstrap 95% CI: approximately 9.5866 to 35.0001 ms.
- Availability Wilson 95% CI: approximately 98.5869% to 100%.

Outcome:

- Availability improved by 88.89 percentage points.
- p99 decreased by approximately 99.24%.

This is one real measured weakness/fix/rerun. Two additional cycles are still required for strict 100% rubric compliance.

## 14. Deployment problems discovered and fixed

### Free-tier instance restriction

The account rejected `t3.medium` as not eligible. `t3.micro` was tried.

### Insufficient RAM

`t3.micro` had about 913 MiB RAM. K3s used most memory, SQL calls took many seconds, API requests timed out, and worker join failed. The nodes were resized to `m7i-flex.large` with about 8 GiB RAM.

### Overlapping networks

VPC and K3s pod network originally both used `10.42.0.0/16`. This caused routing problems. Source was corrected to non-overlapping ranges.

### IMDSv2 bootstrap issue

Initial cloud-init tried to retrieve public IP with an IMDSv1 call while EC2 required IMDSv2. The K3s server was manually repaired and source bootstrap was simplified.

### Frontend and Traefik port conflict

Online Boutique's external frontend LoadBalancer competed for port 80. An internal `ClusterIP` service manifest was added for the demonstration.

### ImagePullBackOff

The chaos image was not available from GHCR. Images were built on both nodes, imported into containerd, and configured with `imagePullPolicy: Never`.

### Controller history loss

Deleting the controller deleted its local experiment-history file. A persistent volume and `CHAOS_STORE=/data/experiments.json` were added.

### Wrong-worker cleanup

The worker Service load-balanced cleanup to one DaemonSet pod. EndpointSlice discovery and all-worker cleanup were added.

## 15. Live AWS/environment state at handoff

The AWS environment was still running at the last user message.

Temporarily exposed demonstration ports included:

- Chaos dashboard NodePort 30080.
- Grafana NodePort 30300.
- Prometheus NodePort 30090.
- Inventory health NodePort 30800, restricted to CloudShell IP when instructed.

At least Grafana and Prometheus were explicitly made public using `0.0.0.0/0` at the user's request. This is insecure. Before winding down, revoke public security-group rules for 30080, 30300, and 30090, and destroy the Terraform environment after evidence is downloaded.

Never include the real security-group ID or public IP addresses in committed docs.

## 16. Current dashboard state

The dashboard showed 31 experiment records after campaign runs.

An older clock-skew row appeared as `running` after a controller replacement even though workers returned `[]`. This was stale persisted state from an interrupted controller lifecycle. Do not treat dashboard text alone as proof of an active fault; query every worker `/faults` endpoint.

Persistent history support is in the manifest, but confirm the live Deployment mounts the PVC after each rebuild/apply.

## 17. Documentation deliverables

- `docs/EXPERIMENT-RUNBOOK.md`: detailed campaign/evidence instructions.
- `docs/evidence-checklist.md`: rubric evidence checklist.
- `docs/final-report-template.md`: report structure.
- `docs/viva-runbook.md`: ten-minute demo sequence.
- `docs/PPT-GENERATION-PROMPT.md`: detailed prompt for generating the actual PPTX.
- `docs/PDF-GENERATION-PROMPT.md`: detailed prompt for generating a professional 28–40 page PDF with six major diagrams.
- `docs/JUNIOR-CLOUD-GUIDE.md`: beginner handbook source.
- `docs/Junior-Cloud-Chaos-Platform-Guide.pdf`: locally generated handbook; user disliked its simplistic diagrams and preferred using the detailed PDF prompt with ChatGPT.
- `scripts/build_handbook_pdf.py`: deterministic local PDF generator.

The newly created `docs/PDF-GENERATION-PROMPT.md` was uncommitted at the time this memory was written unless a later agent/user committed it.

## 18. Immediate next steps

### Step 1: inspect repository

```bash
git status --short
git log -5 --oneline
```

Commit and push `MEMORY.md` and `docs/PDF-GENERATION-PROMPT.md` when requested. Do not include co-author trailers.

### Step 2: confirm CloudShell pulled latest source

The latest pushed commits at handoff were `3b8cdc2` and `f168704`. CloudShell must pull them.

### Step 3: deploy all-worker cleanup fix

On both nodes:

- Reset disposable `/opt/hypothesis-driven-chaos-platform` clone to `origin/main`.
- Rebuild `docker.io/library/chaos-platform:v1`.
- Import image into K3s containerd.

On server:

- Apply `infrastructure/kubernetes/platform/chaos-platform.yaml`.
- Restart controller, watchdog, and worker DaemonSet.
- Wait for rollout.

### Step 4: rerun exact cleanup timing

```bash
python scripts/measure_controller_failure.py \
  --controller-url "http://$SERVER_PUBLIC:30080" \
  --kubectl "ssh $SSH_OPTIONS -i $SSH_KEY ubuntu@$SERVER_PUBLIC sudo k3s kubectl" \
  --output "$HOME/chaos-results/controller-failure-fixed-TIMESTAMP"
```

Required result:

- `cleanup_elapsed_seconds` not null.
- `passed: true`.
- Value at most 10 seconds.

If it still fails, inspect watchdog logs for EndpointSlice authorization/discovery and worker reachability. Do not claim the target passed.

### Step 5: run TLC

```bash
python scripts/run_tlc.py "$HOME/chaos-results/tlc-TIMESTAMP"
```

Required output:

`No error has been found`

### Step 6: capture AWS cost

Use AWS Cost Explorer after billing data appears. Record actual EC2, EBS, data-transfer, and other costs. Do not assume free-tier cost is zero.

### Step 7: presentation

Use `docs/PPT-GENERATION-PROMPT.md` with ChatGPT capable of returning `.pptx`. Insert only strong screenshots:

- Two Ready nodes.
- All pods healthy.
- Prometheus targets Up.
- Grafana dashboard.
- Chaos dashboard with experiment history.
- Completed pod-kill JSON.
- Automated validation summary.
- Worker fault list empty after controller fault.
- Before/after inventory results.
- AWS cost.

### Step 8: PDF

Use `docs/PDF-GENERATION-PROMPT.md` with a PDF-capable model. It specifies detailed professional diagrams and verified numbers. The user rejected the simplistic local diagrams, so prefer the prompt-generated professional version.

### Step 9: secure teardown

Before ending:

- Download evidence archives.
- Revoke temporary public ingress for Grafana, Prometheus, and dashboard.
- Run `terraform destroy` from the CloudShell Terraform state directory.
- Confirm EC2 instances and EBS volumes are terminated.
- Delete temporary EC2 key pair if no longer needed.

## 19. Strictly incomplete requirements

Do not claim these are done unless new evidence is obtained:

- Exact <=10-second cleanup after all-worker fix.
- Six different fault types with five live runs each. Current repeated evidence covers four fault types.
- Five repeated gray-node runs.
- Three real weaknesses/fixes/reruns. Current evidence covers one.
- Real three-service distributed trace during failure.
- Actual stable cohort routing measured at <=5% of users.
- Actual AWS spend below USD 40.
- Cost per million requests.
- Successful TLC run output.

## 20. Practical scoring assessment

Current state is a strong working implementation and demonstration, but not strict 100% rubric completion.

Strengths:

- Team-built platform.
- Real AWS/Kubernetes deployment.
- Strong safety architecture.
- Automated validation.
- Real 20-run campaign.
- Statistical analysis.
- Real weakness/fix/rerun.
- Hidden-fault defect found and fixed in code.

Gaps:

- Campaign breadth.
- Additional weaknesses.
- Tracing.
- Measured user cohort.
- Cost evidence.
- Final exact cleanup and TLC proof.

An honest strong presentation should clearly distinguish demonstrated evidence from targets and future work.

