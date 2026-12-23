# AWS deployment procedure

## AWS Console actions

1. Sign in to the intended AWS account and select a region with at least two availability zones, such as `us-east-1`.
2. Open **EC2 > Key pairs**, create an RSA `.pem` key pair, download it once and protect it locally.
3. Open **IAM > Users** and create a deployment user only if the AWS CLI is not already configured with an authorized lab identity. Grant the minimum permissions needed for EC2, VPC and security groups; do not create access keys for the root user.
4. Install and configure AWS CLI locally with `aws configure`. Enter the selected region. Never commit credentials.
5. Open **Billing > Budgets**, create a USD 35 cost budget with email alerts at 50%, 80% and 100%.
6. Find the operator public IP, append `/32`, and use it as `allowed_cidr`. Do not use `0.0.0.0/0`.

## Deploy

Install Terraform, AWS CLI, OpenSSH and Docker. Copy `infrastructure/terraform/aws/terraform.tfvars.example` to `terraform.tfvars`, set the key-pair name and operator CIDR, then run:

```powershell
.\scripts\deploy.ps1 -KeyPath C:\secure\chaos-lab.pem
```

The Terraform configuration creates two encrypted Ubuntu EC2 instances in separate availability zones, two public subnets, a VPC, Internet Gateway and tightly scoped security group. It installs a K3s server and worker without EKS, NAT Gateway, RDS or managed monitoring.

Build and publish `chaos_platform/Dockerfile` to the configured image location before applying the platform manifest. Replace `ghcr.io/epochry-lab/chaos-platform:latest` with the immutable image tag actually published by the team.

Deploy the Online Boutique manifests, custom services, `monitoring/observability.yaml`, then `infrastructure/kubernetes/platform/chaos-platform.yaml`. Label only designated canary workloads `chaos.epochry.io/eligible=true` and pin them to the chaos worker before enabling experiments.

## Teardown and billing evidence

```powershell
.\scripts\destroy.ps1
```

Confirm in the EC2 and VPC consoles that instances and attached volumes are gone. Export actual charges from Cost Explorer and include total spend and cost per one million requests in the report. Free-tier status varies by account; do not assume these instance sizes are free.
