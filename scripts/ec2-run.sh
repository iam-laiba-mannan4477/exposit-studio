#!/usr/bin/env bash
# Start (or update) the studio on EC2. From the repo folder:  bash scripts/ec2-run.sh
#   - EXPOSIT_IMAGE set (e.g. yourhub/exposit-studio:2026-12-14): log in to Docker Hub if needed, `docker compose pull`, `up -d`. No build.
#   - EXPOSIT_IMAGE not set: `docker compose up -d --build` (slow on 2 vCPU; building on the laptop is faster).
set -euo pipefail
cd "$(dirname "$0")/.."
git pull --ff-only || echo "(git pull skipped)"
[ -f .env ] || { echo "No .env here. From the laptop run scripts/sync-to-ec2.ps1 first."; exit 1; }
if [ -n "${EXPOSIT_IMAGE:-}" ]; then
  case "$EXPOSIT_IMAGE" in */*) HUBUSER="${EXPOSIT_IMAGE%%/*}";; *) HUBUSER="";; esac
  # logged in already? (~/.docker/config.json holds an auth entry for Docker Hub)
  if ! grep -q 'index.docker.io' "${HOME}/.docker/config.json" 2>/dev/null; then
    echo "Docker Hub login for the PRIVATE repo (use an access token as the password, not your account password):"
    docker login ${HUBUSER:+-u "$HUBUSER"}
  fi
  docker compose pull
  docker compose up -d
else
  docker compose up -d --build
fi
docker compose ps
echo
echo "On your laptop:  ssh -i <key.pem> -L 8600:localhost:8600 ubuntu@<EC2-public-ip>   then open http://localhost:8600"
echo "Logs (Ctrl+C to leave them; the studio keeps running):"
docker compose logs -f --tail=50
