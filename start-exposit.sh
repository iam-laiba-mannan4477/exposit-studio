#!/usr/bin/env bash
# Exposit Studio: start the server (Linux / Docker). Linux counterpart of start-exposit.ps1.
set -euo pipefail
cd "$(dirname "$0")"
PY="${EXPOSIT_PY:-.venv/bin/python}"
[ -x "$PY" ] || { echo "Interpreter not found: $PY (set EXPOSIT_PY)"; exit 1; }
EXPOSIT_THREADS="${EXPOSIT_THREADS:-$(nproc)}"
export EXPOSIT_THREADS OMP_NUM_THREADS="${OMP_NUM_THREADS:-$EXPOSIT_THREADS}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-$EXPOSIT_THREADS}"
mkdir -p "${EXPOSIT_DATA:-./data}" "${EXPOSIT_MODELS:-./models}"
# the /models volume hides the image's own folders: recreate the pip cache (must be writable by this user)
mkdir -p "${XDG_CACHE_HOME:-${EXPOSIT_MODELS:-./models}/cache}/pip" 2>/dev/null || echo "WARNING: cannot create the pip cache folder; on the host run: sudo chown -R 1000:1000 /mnt/exposit/models"
# The narration model files (about 120 MB) download once into EXPOSIT_MODELS.
"$PY" -m exposit.cli models || echo "WARNING: model download failed; narration will not work until it succeeds."
exec "$PY" -m exposit.cli serve
