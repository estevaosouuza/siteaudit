$ErrorActionPreference = "Stop"
$backendDir = Join-Path $PSScriptRoot "backend"

# Find Python
$py = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $ver = & $cmd --version 2>&1
        if ($ver -match "Python 3\.[89]|Python 3\.1[0-9]") {
            $py = $cmd
            Write-Host "Python encontrado: $ver ($cmd)" -ForegroundColor Green
            break
        }
    } catch {}
}

if (-not $py) {
    Write-Host ""
    Write-Host "ERRO: Python 3.8+ nao encontrado." -ForegroundColor Red
    Write-Host ""
    Write-Host "Instale Python com:" -ForegroundColor Yellow
    Write-Host "  winget install Python.Python.3.12" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Ou baixe em https://www.python.org/downloads/" -ForegroundColor Cyan
    Write-Host "IMPORTANTE: marque 'Add Python to PATH' durante a instalacao." -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Pressione Enter para sair"
    exit 1
}

Set-Location $backendDir

# Install deps if needed
$uvicornExists = & $py -c "import uvicorn" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Instalando dependencias..." -ForegroundColor Yellow
    & $py -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERRO ao instalar dependencias." -ForegroundColor Red
        Read-Host "Pressione Enter para sair"
        exit 1
    }
    Write-Host "Instalando browsers do Playwright..." -ForegroundColor Yellow
    & $py -m playwright install chromium
}

# Create .env if not exists
if (-not (Test-Path ".env")) {
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host ".env criado a partir de .env.example" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "Iniciando SiteAudit Pro API em http://localhost:8000" -ForegroundColor Green
Write-Host "Documentacao: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "Pressione Ctrl+C para parar." -ForegroundColor Yellow
Write-Host ""

& $py -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
