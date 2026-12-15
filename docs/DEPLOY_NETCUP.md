# Deploy bei netcup (SCP) mit Phusion Passenger

Für **Plesk** (Git-Webhook-Deployment) siehe stattdessen `docs/DEPLOY_PLESK.md`.

Branch: `deploy/netcup` (enthält `passenger_wsgi.py`, `public/`, `deploy.sh`,
`scripts/vendor-deps.sh`, `.env.example`, `requirements-prod.txt`).

**Wichtig:** Auf dem Webspace wird **nichts per pip installiert**. Die Python-Module
liegen entpackt in `vendor/` (lokal gebaut, einmalig per SCP hochgeladen) und werden
über `sys.path` bzw. `PYTHONPATH` eingebunden.

## 1. Voraussetzungen

- netcup Webhosting mit SSH-Zugang (im SCP freischalten) und SCP-Zugang.
- Domain im SCP vorhanden; Python 3.12 im SCP auswählbar.
- Server-Architektur: Linux **x86_64, glibc >= 2.17** (manylinux2014-Wheels).
  `vendor/` ist dafür gebaut (`scripts/vendor-deps.sh`).
- Lokal: Branch `deploy/netcup` (Push auf GitHub/Codeberg, auf dem Server `git pull`).

## 2. Erst-Setup auf dem Server (per SSH)

```bash
# ins Webspace-Verzeichnis wechseln, z. B. /var/www/vhosts/<hosting>/httpdocs/
cd /var/www/vhosts/<hosting>/httpdocs/
git clone <repo-url> kilakochen
cd kilakochen
git checkout deploy/netcup

# Python-Module hochladen (lokal: ./scripts/vendor-deps.sh ausführen, dann):
#   ./scripts/sync-vendor.sh <user>@<host> /var/www/vhosts/<hosting>/httpdocs/kilakochen

# Secrets anlegen (gitignored, wird nie deployt)
cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # als SECRET_KEY in .env eintragen
# .env: FLASK_CONFIG=production, SECRET_KEY=<token_hex>

# statische Dateien kopieren + Migrationen + Restart
./deploy.sh
```

`deploy.sh` macht: `git pull --ff-only`, `PYTHONPATH=vendor:src:.`, kopiert
`src/kilakochen/static` nach `public/static`, führt `flask db upgrade` aus
(`FLASK_APP=passenger_wsgi.py`, Python 3.12) und touched `tmp/restart.txt`.

## 3. Konfiguration im netcup SCP

Pro Domain bzw. Subdomain:

1. **Dokument-Root** auf `<app-root>/public` setzen (damit `app.db`, `.env`,
   `config.py`, `vendor/` etc. NICHT direkt aus dem Web erreichbar sind).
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

`vendor/` nur neu synchronisieren, wenn sich Abhängigkeiten ändern
(Anderungen an `pyproject.toml`/`uv.lock` → lokal `./scripts/vendor-deps.sh`
neu ausführen und `./scripts/sync-vendor.sh <user>@<host> <app-root>`).

## 5. Betrieb

- **Neustart der App:** `touch tmp/restart.txt`
- **Logs:** `logs/kilakochen.log` (rotierend, 10 Backups) im App-Root;
  Passenger-/Apache-Fehler in den netcup-SCP-Logs bzw. Apache-Logs.
- **Backup:** `app.db` (SQLite, liegt im App-Root) regelmäßig sichern
  (`scp` oder netcup-Backup). Vor Migrationen zusätzlich Kopie anlegen.
- **Health-Checks:** `/health` und `/readiness`.

## 6. Bekannte Einschränkungen

- **PDF-Export (WeasyPrint):** die Python-Seite ist in `vendor/` enthalten, aber
  WeasyPrint braucht zusätzlich Systembibliotheken (libpango, cairo), die auf
  Sharedhosting nicht nachinstallierbar sind. Der PDF-Export kann daher
  fehlschlagen; alle übrigen Funktionen sind davon nicht betroffen.
- **Rate-Limiter** nutzt `memory://` (pro Prozess); bei mehreren
  Passenger-Prozessen gelten die Limits je Prozess.
- **Python-Version:** `vendor/` ist für **CPython 3.12, x86_64, manylinux2014**
  gebaut. Bei anderer Server-Python-Version `scripts/vendor-deps.sh` anpassen
  (`--python-version`, ggf. `--python-platform aarch64-unknown-linux-gnu`).

## 7. Troubleshooting

- **Weiße Seite / 500:** `logs/kilakochen.log` prüfen; Passenger-Startfehler
  stehen in den Apache-Logs. Häufig: fehlendes `SECRET_KEY` in `.env`
  (`ProductionConfig` wirft sonst ValueError), fehlendes `vendor/`
  (ImportError beim Start), fehlende Migrationen (`./deploy.sh`).
- **ImportError / undefined symbol bei .so-Dateien:** `vendor/` wurde für eine
  andere Architektur/Python-Version gebaut → `scripts/vendor-deps.sh` mit
  passenden `--python-version`/`--python-platform` neu bauen und hochladen.
- **Redirect-Loop auf https:** `X-Forwarded-Proto` wird nicht gesetzt →
  `public/.htaccess` prüfen (AllowOverride für `FileInfo` nötig).
- **Statische Dateien 404:** `deploy.sh` kopiert `src/kilakochen/static`
  nach `public/static` – danach `touch tmp/restart.txt`.
- **App startet nicht nach git pull:** `touch tmp/restart.txt`.
