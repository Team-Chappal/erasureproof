#!/usr/bin/env bash
# ErasureProof setup (macOS / Linux). Requires git and uv.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -d .repos/django-oscar/.git ] || git clone https://github.com/django-oscar/django-oscar.git .repos/django-oscar
git -C .repos/django-oscar checkout -q 9d1f73c

uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]" -e ".repos/django-oscar[test]" django-environ whitenoise

[ -f .env ] || { cp .env.example .env; echo "Fill in .env (SIE_API_KEY at minimum)."; }
.venv/bin/python -m erasureproof --help
