#!/usr/bin/env bash
# Baut das vendor/-Verzeichnis lokal für den Server.
#
# Ziel-Python-Version: muss zur Python-Version in Plesk passen.
#   PYTHON_VERSION=3.11 ./scripts/vendor-deps.sh   (Standard: 3.11)
#
# Ergebnis auf den Server laden (erstmalig und bei Updates) mit:
#   ./scripts/sync-vendor.sh <user>@<host> /flask_app   (rsync, inkrementell)
# Fallback ohne rsync: scp -r vendor <user>@<host>:/flask_app/
#
# Bei Wechsel der Zielversion: PYTHON_VERSION=3.12 ./scripts/vendor-deps.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_VERSION="${PYTHON_VERSION:-3.11}"

# requirements-prod.txt passend zur Zielversion exportieren
uv export --no-dev --no-emit-project --python "$PYTHON_VERSION" -o requirements-prod.txt

rm -rf vendor
uv pip install \
  --python-version "$PYTHON_VERSION" \
  --python-platform x86_64-unknown-linux-gnu \
  --only-binary=:all: \
  --target vendor \
  -r requirements-prod.txt

echo "vendor/ gebaut für Python $PYTHON_VERSION: $(du -sh vendor | cut -f1)"
