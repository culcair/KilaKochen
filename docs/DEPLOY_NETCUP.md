# Deploy bei netcup mit Phusion Passenger

Branch: `deploy/netcup` (enthält `passenger_wsgi.py`, `public/`, `deploy.sh`,
`.env.example`, `requirements-prod.txt` für Python 3.12).

## 1. Voraussetzungen

- netcup Webhosting mit SSH-Zugang (im SCP freischalten) und SCP-Zugang.
- Domain im SCP vorhanden; Python 3.12 im SCP auswählbar.
- Lokal: Branch `deploy/netcup` auf den Server bringen (git clone / Push auf
  GitHub oder Codeberg, dann `git pull` auf dem Server).

## 2. Erst-Setup auf dem Server (per SSH)

```bash
# ins Webspace-Verzeichnis wechseln, z. B. /var/www/vhosts/<hosting>/httpdocs/
cd /var/www/vhosts/<hosting>/httpdocs/
git clone <repo-url> kilakochen
cd kilakochen
git checkout deploy/netcup

python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements-prod.txt

# Secrets anlegen (gitignored, wird nie deployt)
cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # als SECRET_KEY in .env eintragen
# .env: FLASK_CONFIG=production, SECRET_KEY=<token_hex>

# statische Dateien in die Dokument-Root kopieren + Migrationen + Restart
./deploy.sh
```

Hinweis: `deploy.sh` macht `git pull --ff-only`, `pip install`, kopiert
`src/kilakochen/static` nach `public/static`, führt `flask db upgrade` aus
(`FLASK_APP=passenger_wsgi.py`) und touched `tmp/restart.txt`.

## 3. Konfiguration im netcup SCP

Pro Domain bzw. Subdomain:

1. **Dokument-Root** auf `<app-root>/public` setzen (damit `app.db`, `.env`,
   `config.py` etc. NICHT direkt aus dem Web erreichbar sind).
2. **Phusion Passenger aktivieren**, **App-Root** = Repo-Root (`.../kilakochen`),
   **Startdatei** = `passenger_wsgi.py`, **Python-Version** = 3.12.
3. **Let's Encrypt** aktivieren. TLS terminiert am Apache; `public/.htaccess`
   setzt `X-Forwarded-Proto: https`, damit Flask-Talisman (Force-HTTPS in
   `ProductionConfig`) nicht in eine Redirect-Schleife läuft.
4. `tmp/restart.txt` nach Konfigurationsänderungen anfassen, damit Passenger
   die App neu startet.

## 4. Folge-Deploys

```bash
ssh <user>@<host> "cd /var/www/vhosts/<hosting>/httpdocs/kilakochen && ./deploy.sh"
```

## 5. Betrieb

- **Neustart der App:** `touch tmp/restart.txt`
- **Logs:** `logs/kilakochen.log` (rotierend, 10 Backups) im App-Root;
  Passenger-/Apache-Fehler liegen in den netcup-SCP-Logs bzw. den Apache-Logs.
- **Backup:** `app.db` (SQLite, liegt im App-Root) regelmäßig sichern
  (`scp` oder netcup-Backup). Vor Migrationen zusätzlich Kopie anlegen.
- **Health-Checks:** `/health` und `/readiness`.

## 6. Bekannte Einschränkungen

- **PDF-Export (WeasyPrint):** benötigt Systembibliotheken (libpango, cairo),
  die auf Sharedhosting nicht installierbar sind. Der PDF-Export kann daher
  fehlschlagen; alle übrigen Funktionen sind davon nicht betroffen.
- **Rate-Limiter** nutzt `memory://` (pro Prozess); bei mehreren
  Passenger-Prozessen gelten die Limits je Prozess.
- **Python-Version:** `pyproject.toml` verlangt auf diesem Branch
  `requires-python = ">=3.12"` (main bleibt bei >=3.15). `requirements-prod.txt`
  ist mit `uv export --no-dev --no-emit-project --python 3.12` erzeugt.

## 7. Troubleshooting

- **Weiße Seite / 500:** `logs/kilakochen.log` prüfen; Passenger-Startfehler
  stehen in den Apache-Logs. Häufig: fehlendes `SECRET_KEY` in `.env`
  (`ProductionConfig` wirft sonst ValueError), fehlende Migrationen
  (`flask db upgrade` via `deploy.sh`).
- **Redirect-Loop auf https:** `X-Forwarded-Proto` wird nicht gesetzt →
  `public/.htaccess` prüfen (AllowOverride für `FileInfo` nötig).
- **Statische Dateien 404:** `deploy.sh` kopiert `src/kilakochen/static`
  nach `public/static` – nach manuellem Kopieren `touch tmp/restart.txt`.
- **App startet nicht nach git pull:** `touch tmp/restart.txt`, ggf.
  `pip install -r requirements-prod.txt` im venv wiederholen.
