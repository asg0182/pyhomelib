$ErrorActionPreference = "Stop"
$VenvDir = ".venv"

# Verify Python is available
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not installed or not in PATH."
    return
}

# Verify pyproject.toml exists in the working directory
if (-not (Test-Path "pyproject.toml")) {
    Write-Error "pyproject.toml not found in the current directory."
    return
}

# Create virtual environment if it does not exist yet
if (-not (Test-Path $VenvDir)) {
    Write-Host "Creating virtual environment in $VenvDir..." -ForegroundColor Cyan
    python -m venv $VenvDir
} else {
    Write-Host "Virtual environment already exists in $VenvDir." -ForegroundColor Green
}

# Activate the virtual environment in the current shell
$ActivateScript = Join-Path $VenvDir "Scripts\Activate.ps1"
if (-not (Test-Path $ActivateScript)) {
    Write-Error "Activation script not found at $ActivateScript"
    return
}

Write-Host "Activating virtual environment..." -ForegroundColor Cyan
. $ActivateScript

# Upgrade pip and install project dependencies
Write-Host "Upgrading pip and installing dependencies from pyproject.toml..." -ForegroundColor Cyan
python -m pip install --upgrade pip -q
pip install .

Write-Host "Environment is ready and activated!" -ForegroundColor Green
