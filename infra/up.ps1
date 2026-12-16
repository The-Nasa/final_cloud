param(
    [string]$AwsProfile = "eks-admin",
    [string]$AwsRegion = "us-east-2"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$TfDir = Join-Path $PSScriptRoot "terraform"
$StateDir = Join-Path $env:USERPROFILE ".domusgeo-aws"
New-Item -ItemType Directory -Force -Path $StateDir | Out-Null

$KeyPath = Join-Path $StateDir "domusgeo_ed25519"
$PubKeyPath = "$KeyPath.pub"
$StatePath = Join-Path $StateDir "terraform.tfstate"

if (-not (Test-Path $KeyPath)) {
    Write-Host "[1/6] Generando par de llaves SSH Ed25519 fuera del repo ($StateDir)..."
    cmd /c "ssh-keygen -t ed25519 -f `"$KeyPath`" -N `"`" -q"
}

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$PubKeyContent = (Get-Content $PubKeyPath -Raw).Trim()
$MyIp = (Invoke-RestMethod -Uri "https://checkip.amazonaws.com" -TimeoutSec 15).Trim()
$AllowedCidr = "$MyIp/32"
Write-Host "[2/6] IP pública del operador detectada: $AllowedCidr"

Push-Location $TfDir
try {
    terraform init -input=false
    terraform apply -auto-approve `
        -state="$StatePath" `
        -var="aws_profile=$AwsProfile" `
        -var="aws_region=$AwsRegion" `
        -var="ssh_public_key=$PubKeyContent" `
        -var="allowed_ssh_cidr=$AllowedCidr"
    if ($LASTEXITCODE -ne 0) {
        throw "Fallo en terraform apply"
    }

    $PublicIp = (terraform output -state="$StatePath" -raw public_ip).Trim()
    $SslipDomain = (terraform output -state="$StatePath" -raw sslip_domain).Trim()
    $HttpsUrl = (terraform output -state="$StatePath" -raw https_url).Trim()
    $InstanceId = (terraform output -state="$StatePath" -raw instance_id).Trim()
} finally {
    Pop-Location
}

Write-Host "[3/6] Instancia EC2 creada: $InstanceId ($PublicIp) -> $HttpsUrl"
Write-Host "[4/6] Esperando a que finalice user_data (instalación de Docker en EC2)..."

$SshOpts = @("-i", $KeyPath, "-o", "LogLevel=ERROR", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=NUL", "-o", "ConnectTimeout=10")
$ErrorActionPreference = "Continue"
$Ready = $false
for ($i = 1; $i -le 36; $i++) {
    $Check = & ssh @SshOpts "ubuntu@$PublicIp" "test -f /opt/domusgeo/.bootstrap_done && echo READY"
    if ($Check -match "READY") {
        $Ready = $true
        break
    }
    Start-Sleep -Seconds 10
}
if (-not $Ready) {
    throw "Timeout esperando bootstrap de Docker en EC2 ($PublicIp)"
}

Write-Host "[5/6] Empaquetando y transfiriendo proyecto DomusGeo a EC2..."
$TarArchive = Join-Path $StateDir "domusgeo_bundle.tar.gz"
Push-Location $RepoRoot
try {
    tar -czf $TarArchive `
        --exclude=".git" `
        --exclude=".venv" `
        --exclude="node_modules" `
        --exclude="dist" `
        --exclude="__pycache__" `
        --exclude=".terraform" `
        .
} finally {
    Pop-Location
}

& scp @SshOpts $TarArchive "ubuntu@${PublicIp}:/tmp/domusgeo_bundle.tar.gz"
if ($LASTEXITCODE -ne 0) {
    throw "Fallo en scp hacia EC2"
}

$RemoteDeployScript = @"
set -euo pipefail
rm -rf /opt/domusgeo/*
tar -xzf /tmp/domusgeo_bundle.tar.gz -C /opt/domusgeo
rm -f /tmp/domusgeo_bundle.tar.gz
cd /opt/domusgeo

if [ ! -f .env ]; then
  PG_PW=`$(openssl rand -hex 18)
  JWT_SEC=`$(openssl rand -hex 32)
  INT_TOK=`$(openssl rand -hex 24)
  cat > .env <<EOF
ENV=production
APP_DOMAIN=$SslipDomain
POSTGRES_USER=domusgeo
POSTGRES_PASSWORD=`$PG_PW
JWT_SECRET_KEY=`$JWT_SEC
INTERNAL_SERVICE_TOKEN=`$INT_TOK
CORS_ALLOWED_ORIGINS=$HttpsUrl
RATE_LIMIT_ENABLED=true
RATE_LIMIT_LOGIN_MAX=5
RATE_LIMIT_WINDOW_SECONDS=60
TRUSTED_PROXY_HEADERS=false
MODSEC_RULE_ENGINE=On
EOF
  chmod 600 .env
fi

sudo docker compose --env-file .env -f docker-compose.yml -f docker-compose.security.yml -f infra/deploy/docker-compose.aws.yml up -d --build
sudo docker compose --env-file .env -f docker-compose.yml -f docker-compose.security.yml -f infra/deploy/docker-compose.aws.yml ps
"@

Write-Host "[6/6] Construyendo contenedores + WAF ModSecurity + Caddy HTTPS en AWS EC2..."
$RemoteDeployScriptUnix = $RemoteDeployScript -replace "`r`n", "`n"
$RemoteDeployScriptUnix | & ssh @SshOpts "ubuntu@$PublicIp" "tr -d '\r' | bash -s"
if ($LASTEXITCODE -ne 0) {
    throw "Fallo construyendo/desplegando contenedores en AWS EC2"
}

Write-Host "=========================================================="
Write-Host " DESPLIEGUE AWS EC2 + WAF + HTTPS COMPLETADO: $HttpsUrl"
Write-Host "=========================================================="
