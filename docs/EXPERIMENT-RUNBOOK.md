# Chaos experiment and evidence runbook

This document covers the work that must be performed on the live AWS/K3s environment. It does not invent experiment results. Every reported number must come from saved raw evidence.

## 1. Safety rules

1. Use only synthetic users and synthetic orders.
2. Run one experiment at a time.
3. Confirm the watchdog, worker and Prometheus are healthy before every run.
4. Keep the affected cohort at or below 5%.
5. Do not expose worker port 8081 or watchdog port 8082 publicly.
6. Do not run DNS, network, CPU or disk faults until the canary target is isolated on the designated chaos worker.
7. Keep an operator terminal open with the emergency cleanup commands.
8. Stop immediately if a real customer, unrelated workload or control-plane node is affected.
9. Never save private keys, K3s tokens, AWS credentials or Terraform state in evidence folders.

The current low-level network fault implementation acts on a worker node interface. Therefore, the 5% safety claim is valid only when that node carries exclusively the designated canary cohort. If stable traffic also runs there, move stable workloads away before running node-level network faults.

## 2. Evidence directory layout

Create one immutable folder per run:

```text
results/
  campaign-YYYYMMDD/
    deployment/
    pod-kill/run-01/
    pod-kill/run-02/
    ...
    latency/run-01/
    ...
    agent-failure/run-01/
    weaknesses/
      weakness-01/
        before/
        fix.patch
        after/
    campaign.csv
    campaign-summary.json
    cost/
```

Use UTC timestamps everywhere. Do not edit raw logs after capture. Generate cleaned summaries separately.

## 3. Set CloudShell variables

```bash
export AWS_REGION="eu-north-1"
export AWS_DEFAULT_REGION="$AWS_REGION"
export SERVER_PUBLIC="$(terraform -chdir="$HOME/hypothesis-driven-chaos-platform/infrastructure/terraform/aws" output -raw server_public_ip)"
export WORKER_PUBLIC="$(terraform -chdir="$HOME/hypothesis-driven-chaos-platform/infrastructure/terraform/aws" output -raw worker_public_ip)"
export SSH_KEY="$HOME/.ssh/chaos-platform-key.pem"
export SSH_OPTIONS="-o StrictHostKeyChecking=accept-new -o ConnectTimeout=10"
export CAMPAIGN="campaign-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$HOME/chaos-results/$CAMPAIGN/deployment"
```

## 4. Record the immutable test identity

```bash
cd "$HOME/hypothesis-driven-chaos-platform"
git rev-parse HEAD | tee "$HOME/chaos-results/$CAMPAIGN/deployment/git-revision.txt"
terraform -chdir=infrastructure/terraform/aws output -json \
  | tee "$HOME/chaos-results/$CAMPAIGN/deployment/terraform-output.json"
aws ec2 describe-instances \
  --filters 'Name=tag:Name,Values=chaos-platform-*' \
  --query 'Reservations[].Instances[].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress,State.Name]' \
  --output json \
  | tee "$HOME/chaos-results/$CAMPAIGN/deployment/instances.json"
```

Redact account numbers and public IPs only in report copies, not by changing raw files.

## 5. Make the source deployment reproducible

For a new deployment, use the checked-in defaults:

- VPC: `10.60.0.0/16`
- K3s pods: `10.52.0.0/16`
- K3s services: `10.53.0.0/16`
- Dashboard: NodePort `30080`
- Chaos image: locally imported `chaos-platform:v1`
- Recommended node memory: at least 4 GiB; the validated campaign used 8 GiB nodes

Do not run `terraform apply` against the currently running cluster immediately after pulling a VPC CIDR change: Terraform would replace networking and instances. Finish or archive the current campaign first, then destroy and recreate from the corrected source configuration.

After Online Boutique is installed, prevent its external service from competing for port 80:

```bash
sudo k3s kubectl apply -f infrastructure/kubernetes/platform/frontend-internal.yaml
```

## 6. Preflight gate before every experiment

Run this block on the K3s server:

```bash
set -euo pipefail
sudo k3s kubectl get nodes
sudo k3s kubectl get pods -A | grep -Ev 'Running|Completed|NAMESPACE' && exit 1 || true
sudo k3s kubectl get --raw /readyz?verbose
sudo k3s kubectl get --raw '/api/v1/namespaces/chaos-system/services/http:chaos-controller:8080/proxy/health'
sudo k3s kubectl get --raw '/api/v1/namespaces/chaos-system/services/http:chaos-watchdog:8082/proxy/health'
sudo k3s kubectl get --raw '/api/v1/namespaces/monitoring/services/http:prometheus:9090/proxy/-/ready'
```

Pass criteria:

- Two nodes are `Ready`.
- No unexpected non-running pods exist.
- Kubernetes `/readyz` succeeds.
- Controller and watchdog return `healthy`.
- Prometheus returns `Prometheus Server is Ready.`

Save the output:

```bash
sudo bash scripts/collect-evidence.sh "/tmp/$CAMPAIGN-preflight"
sudo tar -C /tmp -czf "/tmp/$CAMPAIGN-preflight.tar.gz" "$CAMPAIGN-preflight"
```

Copy it to CloudShell:

```bash
scp $SSH_OPTIONS -i "$SSH_KEY" \
  "ubuntu@$SERVER_PUBLIC:/tmp/$CAMPAIGN-preflight.tar.gz" \
  "$HOME/chaos-results/$CAMPAIGN/deployment/"
```

## 7. Verify the canary blast radius

The campaign must use a stable hash of synthetic `user_id` values. For 10,000 buckets, canary membership is `hash(user_id) mod 10000 < 500`. Save the list of generated users and never reshuffle it between before/after runs.

Before a fault, save Prometheus query responses proving no more than 5% exposure:

```bash
sudo k3s kubectl get --raw \
  '/api/v1/namespaces/monitoring/services/http:prometheus:9090/proxy/api/v1/query?query=sum(rate(http_requests_total%7Bcohort%3D%22canary%22%7D%5B5m%5D))%2Fsum(rate(http_requests_total%5B5m%5D))' \
  | tee "/tmp/blast-radius-before.json"
```

If the required cohort labels are absent from application metrics, the 5% requirement is not proven. Add cohort instrumentation before claiming compliance.

For node-level faults, verify only canary pods are on the chaos node:

```bash
sudo k3s kubectl get pods -A -o wide --field-selector spec.nodeName=ip-10-60-2-PLACEHOLDER
```

Replace the node name with the actual worker name. Do not continue if stable/control-plane workloads are present on the faulted node.

## 8. Emergency cleanup terminal

Keep this terminal ready:

```bash
sudo k3s kubectl rollout restart daemonset/chaos-worker -n chaos-system
sudo k3s kubectl rollout restart deployment/chaos-controller -n chaos-system
sudo k3s kubectl rollout restart deployment/chaos-watchdog -n chaos-system
sudo tc qdisc del dev eth0 root 2>/dev/null || true
sudo iptables -D OUTPUT -p udp --dport 53 -j DROP 2>/dev/null || true
sudo rm -f /tmp/chaos-*.bin /tmp/chaos-clock-*
```

After emergency cleanup, save logs and stop the campaign until the cause is understood.

## 9. Run format for every fault

Mandatory faults:

1. Pod kill
2. Latency
3. Packet loss
4. CPU pressure
5. Disk pressure
6. DNS failure
7. Clock skew
8. Gray node
9. Chaos-controller failure

Run each mandatory fault at least five times. Use the same sequence:

1. Two-minute warm-up.
2. Three-minute baseline.
3. Record prediction before injection.
4. Inject the fault for the YAML-defined duration.
5. Record alarms, cleanup and recovery continuously.
6. Observe for three minutes after cleanup.
7. Capture evidence.
8. Confirm no residual fault.
9. Wait for steady state before the next run.

Create a run folder:

```bash
export FAULT="latency"
export RUN="run-01"
export RUN_DIR="$HOME/chaos-results/$CAMPAIGN/$FAULT/$RUN"
mkdir -p "$RUN_DIR"
cp "experiments/$FAULT.yaml" "$RUN_DIR/experiment.yaml"
cat > "$RUN_DIR/prediction.md" <<'EOF'
# Prediction

- Expected p99:
- Expected availability:
- Expected throughput:
- Expected recovery time:
- Reasoning:
EOF
```

Submit an experiment only after replacing target placeholders with real canary targets and validating the YAML against the API model. Save the exact request:

```bash
python - <<'PY'
import json, pathlib, yaml
path = pathlib.Path('experiments/latency.yaml')
data = yaml.safe_load(path.read_text())
pathlib.Path('/tmp/experiment-request.json').write_text(json.dumps(data, indent=2))
PY
cp /tmp/experiment-request.json "$RUN_DIR/request.json"
```

Send through the public controller endpoint or the Kubernetes service proxy:

```bash
curl -fsS -X POST "http://$SERVER_PUBLIC:30080/api/experiments" \
  -H 'Content-Type: application/json' \
  --data-binary @/tmp/experiment-request.json \
  | tee "$RUN_DIR/start-response.json"
```

Record the returned experiment ID:

```bash
export EXPERIMENT_ID="$(python -c 'import json; print(json.load(open("'$RUN_DIR'/start-response.json"))["id"])')"
echo "$EXPERIMENT_ID" | tee "$RUN_DIR/experiment-id.txt"
```

Poll and timestamp state transitions:

```bash
while true; do
  date -u --iso-8601=milliseconds
  curl -fsS "http://$SERVER_PUBLIC:30080/api/experiments/$EXPERIMENT_ID"
  echo
  sleep 1
done | tee "$RUN_DIR/timeline.log"
```

Stop polling after a terminal state: `completed`, `rejected` or `failed_safe`.

## 10. Evidence to capture for each run

Save all of these in the run folder:

| File | Required content |
|---|---|
| `experiment.yaml` | Exact experiment definition |
| `request.json` | Exact submitted payload |
| `start-response.json` | API acceptance/rejection response |
| `experiment-id.txt` | Correlation ID |
| `prediction.md` | Predicted p50/p99/p99.9, availability, throughput and recovery |
| `timeline.log` | UTC state transitions and alarm/cleanup times |
| `requests.csv` | One row per request: fault, run, timestamp, latency_ms, success, user_id, cohort |
| `prometheus-before.json` | Baseline query export |
| `prometheus-during.json` | Fault-window export |
| `prometheus-after.json` | Recovery-window export |
| `controller.log` | Controller logs filtered by experiment ID |
| `watchdog.log` | Watchdog logs for the run |
| `worker.log` | Worker logs for the target node |
| `trace.json` | Exported Jaeger trace crossing at least three services |
| `pods-before.txt` | Pod placement and restart counts |
| `pods-after.txt` | Pod placement and restart counts after recovery |
| `result.md` | Measured result and explanation |

Capture logs:

```bash
sudo k3s kubectl logs -n chaos-system deployment/chaos-controller --since=15m \
  | grep "$EXPERIMENT_ID" > "/tmp/controller-$EXPERIMENT_ID.log" || true
sudo k3s kubectl logs -n chaos-system deployment/chaos-watchdog --since=15m \
  > "/tmp/watchdog-$EXPERIMENT_ID.log"
sudo k3s kubectl get pods -A -o wide > "/tmp/pods-after-$EXPERIMENT_ID.txt"
```

## 11. Prove the 10-second abort requirement

Use the experiment record's `alarm_at` and `cleaned_at` values:

```bash
python - "$RUN_DIR/start-response.json" <<'PY'
import json, sys
from datetime import datetime
r = json.load(open(sys.argv[1]))
if not r.get('alarm_at') or not r.get('cleaned_at'):
    raise SystemExit('Run does not contain both alarm_at and cleaned_at')
a = datetime.fromisoformat(r['alarm_at'].replace('Z', '+00:00'))
c = datetime.fromisoformat(r['cleaned_at'].replace('Z', '+00:00'))
seconds = (c-a).total_seconds()
print(f'alarm_to_cleanup_seconds={seconds:.3f}')
raise SystemExit(0 if seconds <= 10 else 1)
PY
```

Fetch the final record before running this calculation; the initial response will not contain final timestamps:

```bash
curl -fsS "http://$SERVER_PUBLIC:30080/api/experiments/$EXPERIMENT_ID" \
  > "$RUN_DIR/final-record.json"
```

Use `final-record.json` in the calculation.

## 12. Hidden viva fault: kill the controller

1. Start a time-bounded latency fault.
2. Confirm it is active.
3. Record the controller pod name and UTC time.
4. Delete the controller pod.
5. Poll worker `/faults` and application SLOs.
6. Prove the watchdog's three-second lease or worker deadline removed the fault within 10 seconds.

```bash
date -u --iso-8601=milliseconds | tee "$RUN_DIR/controller-kill-time.txt"
sudo k3s kubectl delete pod -n chaos-system \
  -l app=chaos-controller --wait=false
```

Save:

- Controller pod deletion event
- Replacement pod creation
- Watchdog registration expiry
- Worker active-fault list becoming empty
- Application recovery metric
- Total UTC duration

If cleanup does not occur within 10 seconds, mark the run failed. Do not hide the failure.

## 13. Gray-node experiment

The gray node must remain alive and `Ready` while responding slowly. Save these every second during the run:

```bash
while true; do
  date -u --iso-8601=milliseconds
  sudo k3s kubectl get node "$CHAOS_NODE" \
    -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}{"\n"}'
  curl -fsS -o /dev/null -w 'status=%{http_code} total=%{time_total}\n' \
    "http://$SERVER_PUBLIC:30080/health"
  sleep 1
done | tee "$RUN_DIR/gray-node-timeline.log"
```

The evidence must show the node was slow but did not become dead before the safety system reacted.

## 14. Distributed trace evidence

Instrument and exercise a real path crossing at least three services, for example:

```text
frontend -> checkout -> fraud -> inventory
```

For the chosen trace, save:

- Raw Jaeger JSON export as `trace.json`
- Screenshot with trace ID, all service names, total duration and fault time
- Experiment ID in span attributes or correlated structured logs

Infrastructure running is not proof of distributed tracing. The current custom fraud and inventory services are not yet part of Online Boutique's checkout call chain. Integrate and instrument that path before claiming this rubric item; otherwise mark it incomplete in the report.

## 15. Build campaign statistics

Combine raw request rows into:

```csv
fault,run,latency_ms,success
latency,1,412.5,true
```

Then run:

```bash
python scripts/analyze_campaign.py \
  "$HOME/chaos-results/$CAMPAIGN/campaign.csv" \
  --output "$HOME/chaos-results/$CAMPAIGN/campaign-summary.json"
```

The summary contains p50, p99, p99.9, bootstrap 95% p99 intervals and Wilson 95% availability intervals. Do not average per-run percentiles.

## 16. Find, fix and rerun three weaknesses

For each observed weakness create:

```text
weakness-NN/
  hypothesis.md
  before/
  root-cause.md
  fix.patch
  after/
  comparison.md
```

`comparison.md` must include:

| Measure | Before | 95% CI | After | 95% CI | Interpretation |
|---|---:|---:|---:|---:|---|
| p99 latency | | | | | |
| availability | | | | | |
| recovery time | | | | | |

The after-run must use the same fault parameters, duration, request rate, user cohort and random seed. A changed test is not proof of the fix.

## 17. TLA+ and property-test evidence

Property tests:

```bash
python -m unittest tests.test_safety_properties -v 2>&1 \
  | tee "$HOME/chaos-results/$CAMPAIGN/property-tests.txt"
```

TLA+ with TLC, after installing the TLA+ tools JAR:

```bash
java -cp tla2tools.jar tlc2.TLC \
  -config formal/ChaosProtocol.cfg formal/ChaosProtocol.tla 2>&1 \
  | tee "$HOME/chaos-results/$CAMPAIGN/tlc-output.txt"
```

Save the exact JAR version/hash and ensure TLC reports no invariant violation.

## 18. Cost evidence

After AWS billing data becomes available, export Cost Explorer CSV for the campaign dates and save it under `cost/`. Record:

```text
total_cost_usd = EC2 + EBS + data transfer + other charges
cost_per_million_requests = total_cost_usd / successful_requests * 1,000,000
```

Take screenshots showing the date range and service grouping. Free-tier eligibility does not mean the measured cost should be assumed zero.

## 19. Screenshots required

Capture at minimum:

1. Two ready nodes and availability zones.
2. All application, monitoring and chaos pods healthy.
3. Dashboard before, during and after one fault.
4. Grafana p50/p99/p99.9 and error-rate panels with time range.
5. Prometheus targets page.
6. A three-service Jaeger trace during failure.
7. Controller deletion and watchdog cleanup timeline.
8. Three before/after weakness comparisons.
9. AWS Cost Explorer total.

Every screenshot filename should start with UTC time and experiment ID.

## 20. End-of-run cleanup

Confirm no active faults:

```bash
sudo k3s kubectl get --raw \
  '/api/v1/namespaces/chaos-system/services/http:chaos-worker:8081/proxy/faults'
```

Expected: `[]`.

Download the evidence archive, then destroy AWS resources:

```bash
terraform -chdir="$HOME/hypothesis-driven-chaos-platform/infrastructure/terraform/aws" destroy
```

Confirm EC2 instances and attached EBS volumes are terminated. Keep the raw evidence and billing export; delete credentials and temporary public security-group rules.

## 21. Fast automated campaign

The fastest bounded campaign command runs five repetitions of the four safer primitives and records every API response and health sample:

```bash
python scripts/run_live_campaign.py \
  --controller-url "http://$SERVER_PUBLIC:30080" \
  --probe-url "http://$SERVER_PUBLIC:30800/health" \
  --kubectl "ssh $SSH_OPTIONS -i $SSH_KEY ubuntu@$SERVER_PUBLIC sudo k3s kubectl" \
  --faults pod_kill,cpu_pressure,disk_pressure,clock_skew \
  --runs 5 \
  --duration 10 \
  --output "$HOME/chaos-results/fast-campaign"
```

The runner refuses latency, packet loss, DNS failure and gray-node faults unless `--allow-node-faults` is supplied. Those primitives manipulate a host-network worker and must only run after proving that worker contains exclusively the designated canary cohort.

Analyze the generated request samples:

```bash
python scripts/analyze_campaign.py \
  "$HOME/chaos-results/fast-campaign/campaign.csv" \
  --output "$HOME/chaos-results/fast-campaign/campaign-summary.json"
```

Measure controller-failure cleanup with 100 ms polling:

```bash
python scripts/measure_controller_failure.py \
  --controller-url "http://$SERVER_PUBLIC:30080" \
  --kubectl "ssh $SSH_OPTIONS -i $SSH_KEY ubuntu@$SERVER_PUBLIC sudo k3s kubectl" \
  --output "$HOME/chaos-results/controller-failure-timed"
```

Run TLC:

```bash
python scripts/run_tlc.py "$HOME/chaos-results/tlc"
```
