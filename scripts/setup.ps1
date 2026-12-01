<#
.SYNOPSIS
  Prepara o ambiente local do backend DSpace do ObservaRota do zero.

.DESCRIPTION
  1. Clona o DSpace/DSpace no branch de manutencao dspace-8_x para dspace-backend/ (se ainda nao existir).
     Usa o branch (e nao a tag dspace-8.5) porque as imagens Docker dspace-8_x publicadas
     acompanham o HEAD desse branch; config de uma tag mais antiga quebra o wiring do Spring
     (ex.: bean CCLicenseCSVRepository ausente).
  2. Aplica o overlay de configuracao do ObservaRota (scripts/apply-overlay.ps1).
  3. Builda as imagens Docker do backend.

  Depois de rodar este script, suba os containers com:
    docker compose -p observarota up -d

  E siga os passos de pos-setup (carregar metadados/entidades, criar admin) descritos
  no README.md.
#>

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "dspace-backend"
$branch = "dspace-8_x"

if (Test-Path $backend) {
    Write-Host "dspace-backend/ ja existe em $backend - pulando clone."
} else {
    Write-Host "Clonando DSpace/DSpace no branch $branch ..."
    git clone --branch $branch --depth 1 https://github.com/DSpace/DSpace.git $backend
}

Write-Host "`nAplicando overlay de configuracao..."
& (Join-Path $PSScriptRoot "apply-overlay.ps1")

Write-Host "`nBuildando imagens Docker (pode levar varios minutos na primeira vez)..."
Push-Location $backend
try {
    docker compose -f docker-compose.yml -f docker-compose-cli.yml build
} finally {
    Pop-Location
}

Write-Host "`nSetup concluido. Proximo passo: 'docker compose -p observarota up -d' dentro de dspace-backend/, depois seguir o README.md."
