$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$PythonCmd = $null
$PythonArgs = @()

if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($ver in @("-3.14", "-3.13", "-3.12", "-3.11", "-3.10")) {
        & py $ver --version *> $null
        if ($LASTEXITCODE -eq 0) {
            $PythonCmd = "py"
            $PythonArgs = @($ver)
            break
        }
    }
}

if (-not $PythonCmd -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $verOut = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
    if ($verOut -match '^3\.(\d+)$' -and [int]$Matches[1] -ge 10) {
        $PythonCmd = "python"
        $PythonArgs = @()
    }
}

if (-not $PythonCmd) {
    throw "Python 3.10+ was not found. Install Python 3.10+ (https://www.python.org/downloads/) and re-run this script."
}

& $PythonCmd @PythonArgs -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -e ".[dev]"

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}

Write-Host ""
Write-Host "Installed HyperCraft MCP Bridge."
Write-Host "Edit .env if you want to customize HYPERCRAFT_ROOT or ENGINEERING_WORKSPACE."
Write-Host "Start with: .\.venv\Scripts\python.exe -m hypercraft_engineering_mcp.server"
