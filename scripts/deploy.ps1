param([string]$KeyPath)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$tf = Join-Path $root "infrastructure\terraform\aws"
if (-not (Test-Path (Join-Path $tf "terraform.tfvars"))) { throw "Copy terraform.tfvars.example to terraform.tfvars and fill it first." }
Push-Location $tf
try {
  terraform init
  terraform apply -auto-approve
  $server = terraform output -raw server_public_ip
} finally { Pop-Location }
if (-not $KeyPath) { Write-Host "Infrastructure is ready at $server. Re-run with -KeyPath to deploy manifests."; exit 0 }
$ready = $false
for ($attempt = 0; $attempt -lt 40; $attempt++) {
  ssh -o StrictHostKeyChecking=accept-new -i $KeyPath "ubuntu@$server" "sudo k3s kubectl get nodes" 2>$null
  if ($LASTEXITCODE -eq 0) { $ready = $true; break }
  Start-Sleep -Seconds 10
}
if (-not $ready) { throw "K3s did not become ready." }
scp -i $KeyPath "$root\infrastructure\kubernetes\platform\chaos-platform.yaml" "ubuntu@${server}:/tmp/chaos-platform.yaml"
ssh -i $KeyPath "ubuntu@$server" "sudo k3s kubectl apply -f /tmp/chaos-platform.yaml"
Write-Host "Dashboard: http://$server"

