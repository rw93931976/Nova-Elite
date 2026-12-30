#!/usr/bin/env bash
# One schooling tick — slot chosen by America/Chicago hour (every 2h cron).
set -euo pipefail

NOVA_ROOT="${NOVA_ROOT:-/root/nova}"
NODE_BIN="${NODE_BIN:-/root/.nvm/versions/node/v24.15.0/bin/node}"
PY="${NOVA_PYTHON:-/root/nova/.venv/bin/python3}"
[[ -x "$PY" ]] || PY=python3

cd "$NOVA_ROOT"
set -a
source .env 2>/dev/null || true
source .env.local 2>/dev/null || true
set +a
export NOVA_AUTONOMOUS_SCHOOLING=1

H=$(TZ=America/Chicago date +%H)
H=$((10#$H))

# 12 runs/day @ 0,2,4,...,22 — six lane types, two hours apart
case "$H" in
  00|16) SLOT=reception-playlist ;;
  08|22) SLOT=emotion ;;
  10|14) SLOT=search ;;
  20)    SLOT=vision ;;
  *)     SLOT=business ;;
esac

export SCHOOLING_SLOT="$SLOT"
echo "[schooling-hourly] Chicago hour=${H} slot=${SLOT} at $(date -u +%Y-%m-%dT%H:%MZ)"

if [[ "$SLOT" == "reception-playlist" ]]; then
  "$PY" scripts/reception_playlist_ingest.py --approved-only --text-fallback
elif [[ "$SLOT" == "vision" ]]; then
  "$PY" scripts/reception_playlist_ingest.py --approved-only --text-fallback --try-vision
else
  "$NODE_BIN" scripts/autonomous_schooling.cjs
fi

# Keep Control Room scorecard fresh
"$NODE_BIN" scripts/sync_ssu_dashboard.cjs 2>/dev/null || true
