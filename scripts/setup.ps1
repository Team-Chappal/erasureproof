# ErasureProof setup (Windows PowerShell). Requires git and uv.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".repos/django-oscar/.git")) {
    git clone https://github.com/django-oscar/django-oscar.git .repos/django-oscar
}
git -C .repos/django-oscar checkout -q 9d1f73c

$env:UV_CACHE_DIR = "$root\.uv-cache"
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -e ".[dev]" -e ".repos/django-oscar[test]" django-environ whitenoise

if (-not (Test-Path ".env")) { Copy-Item .env.example .env; Write-Host "Fill in .env (SIE_API_KEY at minimum)." }
.\.venv\Scripts\python.exe -m erasureproof --help
