#!/usr/bin/env bash
# Post-Deploy-Schritte – KEIN git pull hier. Wird ausgeführt von deploy.sh
# (manuell per SSH) oder vom git-Hook nach einem Plesk-Git-Pull
# (scripts/install-server-hooks.sh).
set -euo pipefail
cd "$(dirname "$0")/.."

# Module ohne pip: vendor/ + src-Layout + Repo-Root (config.py) auf den Pfad
export PYTHONPATH="$PWD/vendor:$PWD/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"

if [ -x venv/bin/python ]; then
  PY=venv/bin/python
elif command -v python3.11 >/dev/null 2>&1; then
  PY=python3.11
else
  PY=python3
fi

# Statische Dateien in die Dokument-Root kopieren
rm -rf public/static
cp -r src/kilakochen/static public/static

# Datenbank-Migrationen
export FLASK_APP=passenger_wsgi.py
CURRENT="$("$PY" -m flask db current 2>/dev/null || true)"
if [ -z "$CURRENT" ]; then
  # Frische DB (kein Alembic-Stempel): Schema direkt aus den Modellen erzeugen
  # und als aktuell stempeln – die Init-Migration erwartet eine bestehende
  # Alt-Datenbank und schlägt auf einer leeren DB fehl.
  "$PY" -c "from kilakochen import create_app, db; app=create_app(); ctx=app.app_context(); ctx.push(); db.create_all(); ctx.pop()"
  "$PY" -m flask db stamp head
else
  "$PY" -m flask db upgrade
fi

# Passenger-App neu starten
touch tmp/restart.txt

echo "Post-Deploy OK"
