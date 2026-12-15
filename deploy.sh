#!/usr/bin/env bash
# Deploy auf dem netcup-Webspace. Per SSH ausführen, z. B.:
#   ssh <user>@<host> "cd /var/www/vhosts/<...>/httpdocs/kilakochen && ./deploy.sh"
# Voraussetzung: vendor/ (Python-Module) wurde einmalig per SCP hochgeladen –
# auf dem Server wird nichts per pip installiert (siehe docs/DEPLOY_NETCUP.md).
set -euo pipefail
cd "$(dirname "$0")"

git pull --ff-only

# Module ohne pip: vendor/ + src-Layout + Repo-Root (config.py) auf den Pfad
export PYTHONPATH="$PWD/vendor:$PWD/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"

if [ -x venv/bin/python ]; then
  PY=venv/bin/python
elif command -v python3.12 >/dev/null 2>&1; then
  PY=python3.12
else
  PY=python3
fi

# Statische Dateien in die Dokument-Root kopieren
rm -rf public/static
cp -r src/kilakochen/static public/static

# Datenbank-Migrationen
export FLASK_APP=passenger_wsgi.py
"$PY" -m flask db upgrade

# Passenger-App neu starten
touch tmp/restart.txt

echo "Deploy OK"
