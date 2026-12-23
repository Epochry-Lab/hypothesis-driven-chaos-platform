$ErrorActionPreference = "Stop"
$tf = Join-Path (Split-Path -Parent $PSScriptRoot) "infrastructure\terraform\aws"
Push-Location $tf
try { terraform destroy -auto-approve } finally { Pop-Location }

