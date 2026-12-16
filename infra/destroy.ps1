param(
    [string]$AwsProfile = "eks-admin",
    [string]$AwsRegion = "us-east-2"
)

$ErrorActionPreference = "Stop"
$TfDir = Join-Path $PSScriptRoot "terraform"
$StateDir = Join-Path $env:USERPROFILE ".domusgeo-aws"
$StatePath = Join-Path $StateDir "terraform.tfstate"
$PubKeyPath = Join-Path $StateDir "domusgeo_ed25519.pub"

if (-not (Test-Path $StatePath)) {
    Write-Host "No existe estado activo en $StatePath (infraestructura ya destruida / costo `$0)."
    exit 0
}

$PubKeyContent = if (Test-Path $PubKeyPath) { (Get-Content $PubKeyPath -Raw).Trim() } else { "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIDomusGeoPlaceholderKey destroy" }

Push-Location $TfDir
try {
    terraform destroy -auto-approve `
        -state="$StatePath" `
        -var="aws_profile=$AwsProfile" `
        -var="aws_region=$AwsRegion" `
        -var="ssh_public_key=$PubKeyContent" `
        -var="allowed_ssh_cidr=127.0.0.1/32"
} finally {
    Pop-Location
}

Write-Host "Infraestructura AWS destruida completamente (Costo activo = `$0.00)."
