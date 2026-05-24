#!/usr/bin/env bash
# Switch Kate's Deepgram TTS voice on the droplet (audition / lock-in).
# Female (Aura-1): stella luna asteria athena hera
# Female (Aura-2): thalia callista
# Male (skip for Kate): arcas orion
# Usage: switch-kate-voice.sh <voice>
set -euo pipefail

VOICE="${1:-}"
ENV_FILE="${NOVA_ROOT:-/root/nova}/.env.local"

case "$VOICE" in
  stella)   MODEL="aura-stella-en" ;;
  luna)     MODEL="aura-luna-en" ;;
  asteria)  MODEL="aura-asteria-en" ;;
  athena)   MODEL="aura-athena-en" ;;
  hera)     MODEL="aura-hera-en" ;;
  thalia)   MODEL="aura-2-thalia-en" ;;
  callista) MODEL="aura-2-callista-en" ;;
  arcas)    MODEL="aura-arcas-en" ;;
  orion)    MODEL="aura-orion-en" ;;
  *)
    echo "Usage: $0 stella|luna|asteria|athena|hera|thalia|callista|arcas|orion" >&2
    exit 1
    ;;
esac

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing $ENV_FILE" >&2
  exit 1
fi

export PATH="/root/.nvm/versions/node/v24.15.0/bin:${PATH}"

python3 - "$ENV_FILE" "$MODEL" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
model = sys.argv[2]
text = path.read_text(encoding="utf-8")
key = "NOVA_DEEPGRAM_TTS_MODEL"
line = f"{key}={model}"
if re.search(rf"^{re.escape(key)}=", text, flags=re.M):
    text = re.sub(rf"^{re.escape(key)}=.*$", line, text, flags=re.M)
else:
    text = text.rstrip() + "\n" + line + "\n"
path.write_text(text, encoding="utf-8")
print(f"Set {key}={model}")
PY

# Ensure batch TTS path stays on Deepgram.
if grep -q '^NOVA_TTS=' "$ENV_FILE"; then
  sed -i 's/^NOVA_TTS=.*/NOVA_TTS=deepgram/' "$ENV_FILE"
else
  echo "NOVA_TTS=deepgram" >>"$ENV_FILE"
fi

cd "${NOVA_ROOT:-/root/nova}"
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

pm2 restart nova-voice --update-env
pm2 save >/dev/null 2>&1 || true
echo "Kate voice audition: ${MODEL} (pm2 restarted)"
