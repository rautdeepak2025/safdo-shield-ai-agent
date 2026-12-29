#!/usr/bin/env bash
# Run the Safdo Shield AI browser end-to-end UI tests (Python Playwright, Chromium).
# Kept out of the default pytest run: pyproject testpaths only includes tests/.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=".venv/bin/python"
if ! "$PY" -c "import playwright" >/dev/null 2>&1; then
  echo "Python Playwright is not installed in .venv. Install with:"
  echo "  .venv/bin/python -m pip install playwright && .venv/bin/python -m playwright install chromium"
  exit 1
fi
exec "$PY" -m pytest tests_e2e -v -p no:cacheprovider "$@"
