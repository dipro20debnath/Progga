<#
.SYNOPSIS
  PROGGA AI one-command installer for Windows 10/11.

.DESCRIPTION
  Installs everything PROGGA needs, asking before every large download:
    1. Python 3.11+ and Node.js (via winget, only if missing)
    2. Ollama local AI runtime (via winget, only if missing)
    3. PROGGA backend in a private virtual environment (+ offline voice & speech packages)
    4. Builds the user interface
    5. Saves your name, downloads the AI model recommended for this PC, the offline voice
       and the speech-recognition model
    6. Creates a "PROGGA AI" desktop shortcut and starts the app

.PARAMETER Name        What PROGGA should call you. Asked interactively if omitted.
.PARAMETER Companion   Companion name (default: Progga).
.PARAMETER Model       Override the recommended Ollama model (e.g. qwen3:8b).
.PARAMETER Portable    Pendrive/USB mode: all data and models stay in .\progga-data next to the app.
.PARAMETER Yes         Answer "yes" to every download question (for unattended/agent installs
                       AFTER the user has agreed to the sizes listed in AGENTS.md).
.PARAMETER NoVoice     Skip offline voice + speech recognition.
.PARAMETER NoLaunch    Do not start PROGGA at the end.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Name "Rafi"
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Name "Rafi" -Portable
#>
[CmdletBinding()]
param(
  [string]$Name,
  [string]$Companion,
  [string]$Model,
  [switch]$Portable,
  [switch]$Yes,
  [switch]$NoVoice,
  [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Venv = Join-Path $Root "backend\.venv"
$Py = Join-Path $Venv "Scripts\python.exe"

function Say($msg, $color = "Magenta") { Write-Host "  $msg" -ForegroundColor $color }
function Step($n, $msg) { Write-Host ""; Write-Host "[$n] $msg" -ForegroundColor Cyan }
function Ask($question) {
  if ($Yes) { Say "$question -> yes (-Yes)" "DarkGray"; return $true }
  $a = Read-Host "  $question [Y/n]"
  return ($a -eq "" -or $a -match "^(y|yes|h|ha|haan)$")
}
function Have($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
function Winget-Install($id, $label) {
  if (-not (Have "winget")) { throw "winget is not available. Please install $label manually, then re-run this installer." }
  winget install --id $id -e --accept-package-agreements --accept-source-agreements --silent
  Refresh-Path
}

Write-Host ""
Write-Host "  +--------------------------------------+" -ForegroundColor Magenta
Write-Host "  |   PROGGA AI - Your Personal AI       |" -ForegroundColor Magenta
Write-Host "  |   Companion  -  installer (Windows)  |" -ForegroundColor Magenta
Write-Host "  +--------------------------------------+" -ForegroundColor Magenta

if (-not $Name) { $Name = Read-Host "  What should PROGGA call you? (your name)" }
if (-not $Name.Trim()) { throw "A name is required." }

if ($Portable) {
  $DataDir = Join-Path $Root "progga-data"
  New-Item -ItemType Directory -Force $DataDir | Out-Null
  $env:PROGGA_DATA_DIR = $DataDir
  $env:OLLAMA_MODELS = Join-Path $DataDir "ollama-models"
  Say "Portable mode: data + models will live in $DataDir"
}

# ---------------------------------------------------------------- 1. Python + Node
Step 1 "Checking Python and Node.js"
$pyOk = $false
if (Have "python") {
  $v = (python -c "import sys;print('%d.%d'%sys.version_info[:2])") 2>$null
  if ($v -and [version]$v -ge [version]"3.11") { $pyOk = $true; Say "Python $v found" "Green" }
}
if (-not $pyOk) {
  if (Ask "Python 3.11+ is missing. Install Python 3.12 with winget (~30 MB)?") { Winget-Install "Python.Python.3.12" "Python 3.12" }
  else { throw "Python 3.11+ is required." }
}
$uiBuilt = Test-Path (Join-Path $Root "frontend\dist\index.html")
if (-not $uiBuilt -and -not (Have "npm")) {
  if (Ask "Node.js is needed once to build the interface. Install Node.js LTS with winget (~30 MB)?") { Winget-Install "OpenJS.NodeJS.LTS" "Node.js" }
  else { throw "Node.js is required to build the UI (or download a release that includes frontend/dist)." }
}

# ---------------------------------------------------------------- 2. Ollama
Step 2 "Checking the local AI runtime (Ollama)"
if (-not (Have "ollama")) {
  if (Ask "Ollama (open source, MIT) runs the AI brain on your PC. Install it with winget (~700 MB)?") {
    Winget-Install "Ollama.Ollama" "Ollama"
  } else { Say "Skipped. PROGGA will show setup instructions until Ollama is installed." "Yellow" }
}
if (Have "ollama") {
  $up = $false
  try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:11434/api/version -TimeoutSec 2 | Out-Null; $up = $true } catch {}
  if (-not $up) {
    Say "Starting Ollama..."
    Start-Process -WindowStyle Hidden ollama -ArgumentList "serve"
    Start-Sleep 3
  } elseif ($Portable) {
    Say "Ollama was already running, so it keeps its own model folder. To store models on this drive," "Yellow"
    Say "quit Ollama from the system tray and run the installer again." "Yellow"
  }
  Say "Ollama ready" "Green"
}

# ---------------------------------------------------------------- 3. Backend
Step 3 "Installing PROGGA backend (private virtual environment)"
if (-not (Test-Path $Py)) {
  if (Have "uv") { uv venv $Venv } else { python -m venv $Venv }
}
$extras = "voice,stt"
if ($NoVoice) { $extras = "" }
elseif (-not (Ask "Install offline voice + speech-recognition packages (~150 MB of Python packages)?")) { $extras = ""; $NoVoice = $true }
$spec = if ($extras) { "backend[$extras]" } else { "backend" }
if (Have "uv") { uv pip install --python $Py -e $spec } else { & $Py -m pip install --upgrade pip; & $Py -m pip install -e $spec }
Say "Backend installed" "Green"

# ---------------------------------------------------------------- 4. UI
Step 4 "Building the interface"
if (-not $uiBuilt) {
  Push-Location (Join-Path $Root "frontend")
  npm ci --no-audit --no-fund
  npm run build
  Pop-Location
}
Say "Interface ready" "Green"

# ---------------------------------------------------------------- 5. Profile + models
Step 5 "Personalising PROGGA for $Name"
if (-not $Model) { $Model = (& $Py -m progga_api recommend).Trim() }
$initArgs = @("init", "--name", $Name)
if ($Companion) { $initArgs += @("--companion", $Companion) }
if (Have "ollama") {
  $sizes = @{ "qwen3:1.7b" = "1.4 GB"; "qwen3:4b-instruct" = "2.5 GB"; "qwen3:8b" = "5.3 GB"; "qwen3:14b" = "9.3 GB" }
  $size = if ($sizes.ContainsKey($Model)) { $sizes[$Model] } else { "several GB" }
  $installed = (ollama list) -join "`n"
  if ($installed -match [regex]::Escape($Model)) { Say "$Model already installed" "Green"; $initArgs += @("--model", $Model) }
  elseif (Ask "Download the AI brain '$Model' recommended for this PC ($size, Apache-2.0 license)?") {
    ollama pull $Model
    $initArgs += @("--model", $Model)
  }
}
& $Py -m progga_api @initArgs

if (-not $NoVoice) {
  if (Ask "Download the natural offline voices (Kokoro English ~115 MB, Apache-2.0 + Bangla Piper ~77 MB, MIT; SHA-256 verified)?") { & $Py -m progga_api voice install }
  if (Ask "Download the speech-recognition model so you can talk by voice (Whisper small, ~465 MB, MIT)?") { & $Py -m progga_api stt install }
}

# ---------------------------------------------------------------- 6. Shortcut + launch
Step 6 "Finishing"
$starter = Join-Path $Root "Start-Progga.bat"
if (Ask "Create a 'PROGGA AI' shortcut on your desktop?") {
  $lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "PROGGA AI.lnk"
  $ws = New-Object -ComObject WScript.Shell
  $s = $ws.CreateShortcut($lnk)
  $s.TargetPath = $starter
  $s.WorkingDirectory = $Root
  $s.WindowStyle = 7
  $s.Description = "PROGGA AI - your personal AI companion"
  $s.Save()
  Say "Shortcut created" "Green"
}

& $Py -m progga_api doctor
Write-Host ""
Say "All set, $Name! Start PROGGA any time with Start-Progga.bat (or the desktop shortcut)." "Green"
if (-not $NoLaunch) { Start-Process -FilePath $starter -WorkingDirectory $Root }
