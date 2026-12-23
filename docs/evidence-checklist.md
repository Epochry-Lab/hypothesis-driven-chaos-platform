# Evidence checklist

Use this checklist before submission. A checked item must link to a real artifact; screenshots alone do not replace raw data.

## Design and deployment

- [ ] Architecture diagram showing two availability zones and all safety components
- [ ] Numeric SLO and 43.2-minute monthly error budget
- [ ] Written failure model and out-of-model behavior
- [ ] Little's law estimate and measured comparison
- [ ] Terraform plan/output with account identifiers redacted
- [ ] Two `Ready` Kubernetes nodes in separate availability zones
- [ ] All application, monitoring and chaos pods healthy
- [ ] Actual AWS Cost Explorer export and cost per million requests

## Correctness

- [ ] TLC command, model configuration and complete successful output
- [ ] 10,000 generated property cases and test output
- [ ] Blast-radius rejection test above 5%
- [ ] Controller-kill test showing watchdog or worker deadline cleanup
- [ ] Alarm timestamp and cleanup timestamp proving no more than 10 seconds

## Observability

- [ ] Prometheus target export showing required targets `UP`
- [ ] p50, p99 and p99.9 dashboard screenshots with time range visible
- [ ] Structured controller and worker logs with experiment ID
- [ ] Exported Jaeger trace crossing at least three services during a fault
- [ ] Trace screenshot with service names and durations visible

## Campaign

- [ ] Seven mandatory fault types, five runs each
- [ ] Gray-node experiment, five runs
- [ ] Agent-failure experiment, five runs
- [ ] Raw request CSV with run IDs
- [ ] Bootstrap percentile and Wilson availability confidence intervals
- [ ] Predicted-versus-measured table with explanations
- [ ] Exactly measured affected cohort at no more than 5%

## Weaknesses

- [ ] Three weaknesses demonstrated from real evidence
- [ ] Root cause and code-level fix for each weakness
- [ ] Same configuration rerun after each fix
- [ ] Before/after confidence intervals
- [ ] No unsupported claim that a fix succeeded
