<#
.SYNOPSIS
  Aplica os arquivos de configuracao customizados do ObservaRota (overlay) dentro
  do clone do DSpace em dspace-backend/, sem versionar o clone em si.

.DESCRIPTION
  Copia:
    deploy/local.cfg                                    -> dspace-backend/dspace/config/local.cfg
    dspace-config-overlay/registries/rbo-types.xml       -> dspace-backend/dspace/config/registries/rbo-types.xml
    dspace-config-overlay/entities/relationship-types.xml -> dspace-backend/dspace/config/entities/relationship-types.xml

  Deve ser executado sempre que dspace-backend/ for recriado do zero (git clone),
  ou sempre que algum arquivo do overlay for alterado.
#>

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "dspace-backend"

if (-not (Test-Path $backend)) {
    throw "dspace-backend/ nao encontrado em $backend. Rode scripts/setup.ps1 primeiro (ou clone manualmente)."
}

function Copy-OverlayFile($from, $to) {
    $toDir = Split-Path -Parent $to
    if (-not (Test-Path $toDir)) {
        New-Item -ItemType Directory -Force -Path $toDir | Out-Null
    }
    Copy-Item -Path $from -Destination $to -Force
    Write-Host "Copiado: $from -> $to"
}

Copy-OverlayFile (Join-Path $root "deploy\local.cfg") (Join-Path $backend "dspace\config\local.cfg")
Copy-OverlayFile (Join-Path $root "dspace-config-overlay\registries\rbo-types.xml") (Join-Path $backend "dspace\config\registries\rbo-types.xml")
Copy-OverlayFile (Join-Path $root "dspace-config-overlay\entities\relationship-types.xml") (Join-Path $backend "dspace\config\entities\relationship-types.xml")

# Arquivos completos do DSpace, substituidos integralmente (contem os blocos padrao
# + os formularios/entity types customizados do ObservaRota adicionados por cima).
Copy-OverlayFile (Join-Path $root "dspace-config-overlay\full-files\submission-forms.xml") (Join-Path $backend "dspace\config\submission-forms.xml")
Copy-OverlayFile (Join-Path $root "dspace-config-overlay\full-files\item-submission.xml") (Join-Path $backend "dspace\config\item-submission.xml")

# Pina as imagens Docker na linha de release dspace-8_x (nao a tag -test/nightly), para
# bater com a versao do config clonado e evitar erros de wiring do Spring (beans ausentes).
Copy-OverlayFile (Join-Path $root "dspace-config-overlay\full-files\dspace-backend.env") (Join-Path $backend ".env")

# UI de teste (dspace-angular) na porta 4001 e com a imagem de producao (-dist).
Copy-OverlayFile (Join-Path $root "deploy\docker-compose-angular.yml") (Join-Path $backend "docker-compose-angular.yml")

Write-Host "`nOverlay aplicado com sucesso em $backend"
