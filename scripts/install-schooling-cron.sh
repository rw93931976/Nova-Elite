#!/usr/bin/env bash
# SSU schooling: 12 runs/day, every 2 hours America/Chicago (six lane types).
set -euo pipefail

NOVA_ROOT="${NOVA_ROOT:-/root/nova}"
HOURLY="${NOVA_ROOT}/scripts/schooling-hourly.sh"
CRON_FILE="/etc/cron.d/nova-schooling"

cat >"$CRON_FILE" <<EOF
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
CRON_TZ=America/Chicago

# Every 2 hours — business · AEO · emotion · reception playlist · vision (see schooling-hourly.sh)
0 0,2,4,6,8,10,12,14,16,18,20,22 * * * root ${HOURLY} >> ${NOVA_ROOT}/nova-data/schooling-cron.log 2>&1
EOF

chmod 644 "$CRON_FILE"
chmod +x "$HOURLY"
echo "Installed ${CRON_FILE} — 12 runs/day at 0,2,4,6,8,10,12,14,16,18,20,22 Chicago"
echo "Lanes: business (6x) · search/AEO (2x) · emotion (2x) · reception-playlist (2x) · vision (1x)"
