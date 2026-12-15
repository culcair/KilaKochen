#!/usr/bin/env bash
# Deploy auf dem netcup-Webspace. Per SSH ausführen, z. B.:
#   ssh <user>@<host> "cd /var/www/vhosts/<...>/httpdocs/kilakochen && ./deploy.sh"
set -euo pipefail
cd "$(dirname "$0")"

git pull --ff-only

# Virtuelle Umgebung (erstmalig bzw. falls gefehlt)
if [ ! -d venv ]; then
  python3.12 -m venv venv
fi
# shellcheck disable=SC1091
source venv/bin/activate
pip install -r requirements-prod.txt

# Statische Dateien in die Dokument-Root kopieren
rm -rf public/static
cp -r src/kilakochen/static public/static

# Datenbank-Migrationen ausführen
export FLASK_APP=passenger_wsgi.py
flask db upgrade

# Passenger-App neu starten
touch tmp/restart.txt

echo "Deploy OK"
