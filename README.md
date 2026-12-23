# Hypothesis-Driven Chaos Engineering Platform

A team-built chaos controller, independent watchdog and privileged worker for a 12-service Kubernetes e-commerce application. It supports pod kills, latency, packet loss, CPU/disk pressure, DNS failures, bounded clock skew and slow-but-alive gray nodes without using a managed chaos framework.

## Safety guarantees

- Stable canary cohort capped at 5% of users.
- Steady-state hypothesis required before every experiment.
- Prometheus-backed automatic abort on an SLO violation or stale signal.
- Worker-local fault deadlines and independent watchdog cleanup.
- Persistent state, idempotent cleanup and failure-safe controller recovery.
- Target alarm-to-cleanup time of at most 10 seconds.

## Components

- `chaos_platform/api.py`: controller API and compact dashboard.
- `chaos_platform/controller.py`: admission, state machine, SLO loop and cleanup.
- `chaos_platform/worker.py`: bounded Linux/Kubernetes fault primitives.
- `chaos_platform/watchdog.py`: controller-independent deadline cleanup.
- `experiments/`: all mandatory faults, gray node and agent-failure definitions.
- `formal/`: TLA+ safety model.
- `tests/`: deterministic 10,000-case safety suite.
- `infrastructure/terraform/aws/`: two-AZ, two-node K3s environment.

## Local validation

```powershell
python -m pip install -r chaos_platform\requirements.txt
python -m unittest tests.test_safety_properties -v
```

The worker defaults to dry-run mode. Fault execution requires `CHAOS_EXECUTE=true` and the Kubernetes deployment's privileged security context. Do not enable it on an undesignated host.

## AWS deployment

Follow [docs/aws-deployment.md](docs/aws-deployment.md), configure `infrastructure/terraform/aws/terraform.tfvars`, and run:

```powershell
.\scripts\deploy.ps1
```

Destroy the environment immediately after the campaign:

```powershell
.\scripts\destroy.ps1
```

## Evidence

Numeric SLOs, sizing and the failure model are in [docs/requirements.md](docs/requirements.md). Campaign procedure and weakness evidence are in [docs/campaign.md](docs/campaign.md). AWS results, three discovered weaknesses, traces and actual billing evidence must be collected from real runs; this repository does not fabricate those measurements.

Use [docs/EXPERIMENT-RUNBOOK.md](docs/EXPERIMENT-RUNBOOK.md) for the exact live campaign commands, output filenames, screenshots, hidden-fault proof, cost evidence, weakness fixes and reruns. Track completeness with [docs/evidence-checklist.md](docs/evidence-checklist.md), write the submission from [docs/final-report-template.md](docs/final-report-template.md), and rehearse with [docs/viva-runbook.md](docs/viva-runbook.md).

New cloud engineers can start with [docs/JUNIOR-CLOUD-GUIDE.md](docs/JUNIOR-CLOUD-GUIDE.md) or the printable [Junior Cloud Chaos Platform Guide](docs/Junior-Cloud-Chaos-Platform-Guide.pdf). Rebuild the PDF with `python scripts/build_handbook_pdf.py` after installing `reportlab==4.2.5`.
