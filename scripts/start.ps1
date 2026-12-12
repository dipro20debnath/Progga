# Starts PROGGA AI: makes sure Ollama is running, then launches the app window.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { Write-Host "PROGGA is not installed yet. Run Install-Progga.bat first."; Read-Host "Press Enter"; exit 1 }

# Portable / USB mode: keep data and models on the drive PROGGA runs from.
$Portable = Join-Path $Root "progga-data"
if (Test-Path $Portable) {
  $env:PROGGA_DATA_DIR = $Portable
  $env:OLLAMA_MODELS = Join-Path $Portable "ollama-models"
}

if (Get-Command ollama -ErrorAction SilentlyContinue) {
  $up = $false
  try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:11434/api/version -TimeoutSec 2 | Out-Null; $up = $true } catch {}
  if (-not $up) { Start-Process -WindowStyle Hidden ollama -ArgumentList "serve"; Start-Sleep 2 }
}

& $Py -m progga_api start
