# Deploy auf Plesk per Git (Phusion Passenger)

Branch: `deploy/netcup` (enthält `passenger_wsgi.py`, `public/`, `deploy.sh`,
`scripts/post-deploy.sh`, `scripts/install-server-hooks.sh`, `scripts/vendor-deps.sh`).

**Kein pip auf dem Server:** Die Python-Module liegen entpackt in `vendor/`
(lokal mit `./scripts/vendor-deps.sh` gebaut, einmalig per SCP hochgeladen) und
werden über `sys.path`/`PYTHONPATH` eingebunden.

## Ablauf im Überblick

`git push` auf Branch `deploy/netcup` → Webhook bei GitHub/Codeberg →
Plesk pullt ins Deployment-Verzeichnis → git-Hook auf dem Server →
`scripts/post-deploy.sh` (statische Dateien kopieren, Datenbank-Schema
bei Bedarf erzeugen bzw. migrieren, `touch tmp/restart.txt`) →
Passenger startet die App neu.

## 1. Repository vorbereiten und pushen

```bash
git push origin deploy/netcup   # oder github
```

## 2. Plesk: Git-Verbindung einrichten

Hinweis: Die App ist **pfad-unabhängig** – `passenger_wsgi.py`, `deploy.sh` und
`scripts/*.sh` arbeiten alle relativ zum eigenen Speicherort. Auf diesem
Webspace ist die Application root `/flask_app`; im Code muss nichts angepasst
werden.

Websites & Domains → Domain → **Git** → Repository hinzufügen:

- **Remote Git repository** wählen (GitHub/Codeberg) oder eigene URL + Zugangsdaten.
  Empfohlen: SSH – den von Plesk angezeigten SSH-Key (Repository Settings) als
  **Deploy Key** bei GitHub/Codeberg hinterlegen (read-only reicht).
- **Branch:** `deploy/netcup`
- **Deployment-Modus:** *Automatic deployment* – Plesk zeigt in den
  **Repository Settings** eine **Webhook-URL**. Diese bei GitHub/Codeberg unter
  *Webhooks* eintragen (Push-Events, Content-Type egal). Jeder Push auf den
  Branch pullt Plesk automatisch.
- **Deployment-Pfad (lokaler Pfad):** z. B. `/flask_app`
  (Verzeichnis vorher anlegen; Plesk checkt das Repo dort aus).

## 3. Plesk: Dokument-Root auf `public/` setzen

Websites & Domains → Domain → **Hosting & DNS → Hosting Settings** →
Document root: `/flask_app/public`

Damit sind `app.db`, `.env`, `config.py`, `vendor/` etc. **nicht** öffentlich
erreichbar. Passenger liefert vorhandene Dateien unter `public/` (also
`public/static/...`) direkt aus, alles andere geht an die App.

## 4. Plesk: Phusion Passenger (Python) aktivieren

Domain-Karte → **Python**:

- **Enable Python** aktivieren
- **Python-Version:** exakt **3.12** (muss zu `vendor/` passen – cp312-Wheels,
  einige Deps nutzen PEP-695-Syntax). Falls Plesk ein venv mit älterer Version
  angelegt hat: per SSH `rm -rf <venv-pfad>` und `python3.12 -m venv venv`
  in `/flask_app` neu anlegen.
- **Application root:** `/flask_app` (enthält `passenger_wsgi.py`)
- **Startup file:** `passenger_wsgi.py`
- **Virtualenv:** das von Plesk angelegte Virtualenv genügt – es bleibt leer,
  die Module kommen aus `vendor/`. **Nicht** auf „Run Pip Install" klicken.
  `passenger_wsgi.py` wechselt automatisch in `venv/bin/python` bzw.
  `python3.12`, falls Passenger mit einer anderen Version startet.

## 5. Einmalig auf dem Server (per SSH)

```bash
cd /flask_app
# lokal: ./scripts/vendor-deps.sh  ->  dann vendor/ per rsync hochladen:
#   ./scripts/sync-vendor.sh <user>@<host> /flask_app
# (erstmalig und bei jedem Update; Fallback ohne rsync auf dem Server:
#  tar czf - vendor | ssh <user>@<host> 'tar xzf - -C /flask_app')
cp .env.example .env            # FLASK_CONFIG=production, SECRET_KEY=<secrets.token_hex(32)>
python3.12 -m venv venv         # optional: Ziel für den Interpreter-Wechsel in passenger_wsgi.py
./scripts/install-server-hooks.sh   # git-Hooks für automatisches Post-Deploy
./deploy.sh                     # erster Lauf (oder erster Push nach Webhook-Einrichtung)
```

**Schreibrechte** (Plesk: Dateien → Berechtigungen, Besitzer = Webserver-/SSH-Benutzer):
`/flask_app` muss schreibbar sein für `logs/`, `tmp/restart.txt`, `app.db`
(SQLite) und `public/static/` (wird von `post-deploy.sh` neu befüllt).

## 6. SSL / HTTPS

Domain → **SSL/TLS Certificates** → Let's Encrypt (SSL It). Danach:
Talisman erzwingt HTTPS (`ProductionConfig`). Damit hinter dem Proxy keine
Redirect-Schleife entsteht, muss `X-Forwarded-Proto: https` gesetzt werden:
- `public/.htaccess` setzt den Header (wirkt, wenn Apache TLS terminiert).
- Läuft nginx vor Apache (Plesk-Standard), in **Apache & nginx Settings →
  Additional nginx directives** ergänzen: `proxy_set_header X-Forwarded-Proto $scheme;`

## 7. Folge-Deploys

```bash
git push origin deploy/netcup
```

Plesk pullt per Webhook, der Hook führt `scripts/post-deploy.sh` aus
(Log: `logs/deploy.log`). Manuell testen: Git → **Pull Updates**, oder per SSH
`./deploy.sh`. App-Neustart: `touch tmp/restart.txt` oder Restart-Button der
Python-Karte.

## 8. Troubleshooting

- **SSH: „Too many authentication failures“** (Server beendet nach zu vielen
  Auth-Versuchen, weil der ssh-agent alle Keys anbietet): nur den richtigen Key
  nutzen, z. B. `ssh -o IdentitiesOnly=yes -i ~/.ssh/<key> <user>@<host>` oder
  `ssh-add -D` (Agent leeren) und nur den Plesk-Key laden. Komfortabel über
  `~/.ssh/config`:
  ```
  Host plesk
      HostName 202.61.233.126
      User <dein-user>
      IdentityFile ~/.ssh/<keyfile>
      IdentitiesOnly yes
  ```
  Dann reicht `ssh plesk` — und die Skripte mit Alias:
  `./scripts/sync-vendor.sh plesk /flask_app`, `ssh plesk "cd /flask_app && ./deploy.sh"`.

- **Push läuft, aber nichts passiert:** Webhook-URL korrekt eingetragen?
  GitHub/Codeberg → Settings → Webhooks → Delivery prüfen. In Plesk Git →
  **Pull Updates** manuell klicken.
- **Alte Version nach Push:** Hook-Probleme → `logs/deploy.log` prüfen;
  Hooks liegen in `.git/hooks/post-merge` bzw. `post-checkout`
  (neu installieren mit `./scripts/install-server-hooks.sh`).
- **Passenger-Traceback mit `SyntaxError: invalid syntax` (z. B. `type WarningAction = ...` in
  `vendor/deprecated/classic.py`):** der Interpreter ist älter als Python 3.12.
  Prüfen: `ssh plesk "python3 --version"`. Fix: in Plesk Python-Version **3.12**
  einstellen, venv mit `python3.12 -m venv venv` neu anlegen (altes venv vorher
  löschen), dann `touch /flask_app/tmp/restart.txt`. `passenger_wsgi.py` re-exekt
  automatisch in `python3.12`, sobald vorhanden.
- **500 nach Deploy:** `logs/kilakochen.log` (App) und die Apache/Passenger-Logs
  der Domain-Karte prüfen. Häufig: `vendor/` fehlt oder wurde für eine andere
  Python-Version/Architektur gebaut → `scripts/vendor-deps.sh` anpassen
  (`--python-version`, `--python-platform`) und mit `./scripts/sync-vendor.sh <user>@<host> /flask_app` neu synchronisieren.
- **Redirect-Loop auf https:** `X-Forwarded-Proto` fehlt → siehe Abschnitt 6.
- **`app.db` öffentlich erreichbar?** Document root prüfen (Abschnitt 3) –
  muss auf `/flask_app/public` zeigen.
- **Erstes Deploy / frische Datenbank:** `post-deploy.sh` erkennt eine leere DB
  (kein Alembic-Stempel) und erzeugt das Schema per `db.create_all()` +
  `flask db stamp head`. Die Init-Migration (`drop_table ...`) erwartet eine
  bestehende Alt-DB und läuft nur auf bereits gestempelten Datenbanken via
  `flask db upgrade`. Alternativ im Browser einmalig die Setup-Route
  (`/setup`, `main.setup_db`) aufrufen.
- **Statische Dateien 404:** `public/static` wird von `post-deploy.sh` befüllt;
  danach `touch tmp/restart.txt`.
