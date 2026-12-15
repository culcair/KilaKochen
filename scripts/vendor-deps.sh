#!/usr/bin/env bash
# Baut das vendor/-Verzeichnis lokal für den netcup-Server
# (Python 3.12, Linux x86_64, glibc >= 2.17 / manylinux2014).
#
# Ergebnis auf den Server laden (erstmalig und bei Updates) mit:
#   ./scripts/sync-vendor.sh <user>@<host> /flask_app   (rsync, inkrementell)
# Fallback ohne rsync: scp -r vendor <user>@<host>:/flask_app/
#
# Bei anderer Python-Version auf dem Server die Versionsnummern unten anpassen.
set -euo pipefail
cd "$(dirname "$0")/.."

uv pip install \
  --python-version 3.12 \
  --python-platform x86_64-unknown-linux-gnu \
  --only-binary=:all: \
  --target vendor \
  -r requirements-prod.txt

echo "vendor/ gebaut: $(du -sh vendor | cut -f1)"
