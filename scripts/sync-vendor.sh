#!/usr/bin/env bash
# vendor/ per rsync auf den Server spielen – erstmalig UND bei Updates
# (inkrementell, komprimiert, --delete räumt veraltete Dateien auf).
#
# Nutzung:
#   ./scripts/sync-vendor.sh <user>@<host> [ziel-app-root]
#   ./scripts/sync-vendor.sh christian@host.example.com /flask_app
#
# Voraussetzung: vendor/ lokal gebaut (./scripts/vendor-deps.sh),
# rsync lokal und auf dem Server installiert (bei Plesk/Sharedhosting Standard).
# Fallback ohne rsync auf dem Server: tar over ssh, siehe docs/DEPLOY_PLESK.md.
set -euo pipefail
cd "$(dirname "$0")/.."

TARGET="${1:?Usage: $0 <user>@<host> [ziel-app-root]}"
DEST="${2:-/flask_app}"

if [ ! -d vendor ]; then
  echo "vendor/ fehlt – zuerst ./scripts/vendor-deps.sh ausführen." >&2
  exit 1
fi

rsync -az --delete \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  vendor/ "$TARGET:$DEST/vendor/"

echo "vendor/ synchronisiert nach $TARGET:$DEST/vendor/"
