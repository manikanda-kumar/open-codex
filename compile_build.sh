#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

cd "$PROJECT_ROOT"

PYTHON_BIN="${PYTHON:-python3}"

echo "[compile_build] Using Python interpreter: $PYTHON_BIN"

echo "[compile_build] Running bytecode compilation"
"$PYTHON_BIN" -m compileall src

if [ -x "$PROJECT_ROOT/.venv/bin/python" ]; then
  BUILD_PYTHON="$PROJECT_ROOT/.venv/bin/python"
else
  BUILD_PYTHON="$PYTHON_BIN"
fi

if ! "$BUILD_PYTHON" -c "import build" >/dev/null 2>&1; then
  echo "[compile_build] Installing build module into: $BUILD_PYTHON"
  "$BUILD_PYTHON" -m pip install --upgrade build
fi

echo "[compile_build] Building distributions"
"$BUILD_PYTHON" -m build "$PROJECT_ROOT"

echo "[compile_build] Artifacts ready under dist/"
