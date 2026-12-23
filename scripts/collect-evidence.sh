#!/usr/bin/env bash
set -euo pipefail

OUTPUT_DIR="${1:-results/evidence-$(date -u +%Y%m%dT%H%M%SZ)}"
mkdir -p "$OUTPUT_DIR"

kubectl get nodes -o wide > "$OUTPUT_DIR/nodes.txt"
kubectl get pods -A -o wide > "$OUTPUT_DIR/pods.txt"
kubectl get deployments,daemonsets,services,ingresses -A > "$OUTPUT_DIR/workloads.txt"
kubectl top nodes > "$OUTPUT_DIR/node-usage.txt" 2>&1 || true
kubectl top pods -A > "$OUTPUT_DIR/pod-usage.txt" 2>&1 || true
kubectl get events -A --sort-by=.metadata.creationTimestamp > "$OUTPUT_DIR/events.txt"
kubectl logs -n chaos-system deployment/chaos-controller --since=30m > "$OUTPUT_DIR/controller.log" 2>&1
kubectl logs -n chaos-system deployment/chaos-watchdog --since=30m > "$OUTPUT_DIR/watchdog.log" 2>&1
kubectl get --raw /readyz?verbose > "$OUTPUT_DIR/kubernetes-readyz.txt"

kubectl get --raw '/api/v1/namespaces/chaos-system/services/http:chaos-controller:8080/proxy/health' > "$OUTPUT_DIR/controller-health.json"
kubectl get --raw '/api/v1/namespaces/chaos-system/services/http:chaos-controller:8080/proxy/api/experiments' > "$OUTPUT_DIR/experiments.json"
kubectl get --raw '/api/v1/namespaces/monitoring/services/http:prometheus:9090/proxy/api/v1/targets' > "$OUTPUT_DIR/prometheus-targets.json"
kubectl get --raw '/api/v1/namespaces/monitoring/services/http:prometheus:9090/proxy/api/v1/query?query=up' > "$OUTPUT_DIR/prometheus-up.json"

cat > "$OUTPUT_DIR/README.txt" <<EOF
Captured at: $(date -u --iso-8601=seconds)
Git revision: ${GIT_REVISION:-record-manually}
Keep raw files unchanged. Add screenshots and exported Jaeger traces beside them.
Never store credentials, K3s tokens, private keys, or Terraform state here.
EOF

echo "$OUTPUT_DIR"

