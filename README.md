# KilaKochen - Kochplaner für den Kinderladen

KilaKochen ist eine Flask-basierte Webapplikation zur Verwaltung und Bereitstellung von Kochplänen für einen Kinderladen. Die Anwendung ermöglicht es, Rezepte zu verwalten, Wochenpläne zu erstellen und diese als PDF zu exportieren.

**Version:** 1.5.0 ✅

Diese Applikation ist der Nachfolger einer ursprünglichen PHP-Implementierung.

## 🚨 Wichtige Sicherheitshinweise

> **Hinweis für Entwickler:** In der Entwicklung wird ein Standard-SECRET_KEY verwendet. Bitte setzen Sie für die Produktion eine eigene, sichere SECRET_KEY Umgebungsvariable!

> **Neuerungen:** Alle kritischen Sicherheitsprobleme (P0) wurden behoben.heoben. Siehe [Dokumentation](docs/P0_KRITISCHE_FIXES_PLAN.md) für Details.

## Features

- **Wochenplan-Verwaltung:** Erstellung und Bearbeitung von Speiseplänen für die gesamte Woche.
- **Rezept-Datenbank:** Speicherung von Rezepten inklusive Kategorien (Hauptspeise, Beilage, Nachtisch).
- **Allergen-Management:** Verfolgung von Allergenen in Rezepten und Zutaten.
- **PDF-Export:** Generierung von druckbaren Wochenplänen als PDF (via WeasyPrint).
- **Statistiken:** Übersicht über die Häufigkeit der verwendeten Rezepte.
- **Benutzerverwaltung & Sicherheit:** Authentifizierungssystem für Administratoren und Köche mit rollenbasierter Zugriffskontrolle, Passwort-Stärkenprüfung und Rate-Limiting.
- **Einkaufsliste:** Unterstützung bei der Erstellung von Einkaufslisten basierend auf den Plänen.
- **Health-Checks:** `/health`, `/readiness` Endpunkte für Monitoring und Kubernetes.
- **Performance:** Optimierte Datenbankabfragen (Bulk-Loading, Eager Loading).

## Technologien

- **Backend:** Python mit [Flask](https://flask.palletsprojects.com/)
- **Datenbank:** SQLAlchemy (standardmäßig SQLite, MySQL-Unterstützung via PyMySQL vorhanden)
- **Frontend:** Jinja2 Templates mit Bootstrap 5 (Custom Build via npm/Sass)
- **Formulare:** Flask-WTF
- **Migrationen:** Flask-Migrate (Alembic)
- **PDF-Erzeugung:** Flask-WeasyPrint
- **Sicherheit:** Flask-Talisman (CSP, HTTPS), Flask-Limiter (Rate-Limiting), Passwort-Stärkenprüfung
- **Monitoring:** Health-Check Endpunkte (/health, /readiness)
- **Testing:** pytest mit pytest-cov (62% Abdeckung)

## Installation

### Voraussetzungen

- Python 3.8+
- pip (Python Paketmanager)

### Schritte

1. Repository klonen oder herunterladen.
2. Virtuelle Umgebung erstellen und aktivieren:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Unter Windows: venv\Scripts\activate
   ```
3. Abhängigkeiten installieren:
   ```bash
   pip install -r requirements.txt
   npm install
   ```
4. Assets bauen:
   ```bash
   npm run build
   ```
5. Datenbank initialisieren:
   - Über das Web-Interface: Starten Sie die App (`flask run`) und rufen Sie die Seite auf. Wenn die Datenbank fehlt, werden Sie zum Setup-Assistenten geleitet.
   - Über CLI (empfohlen für Migrationen):
     ```bash
     flask db upgrade
     ```

## Tests

Um die automatisierten Tests auszuführen, nutzen Sie `pytest`:

```bash
pytest
```

## Konfiguration

Die Anwendung nutzt Umgebungsvariablen für die Konfiguration. Diese können in einer `.env`-Datei im Wurzelverzeichnis hinterlegt werden.

### 🔒 Erforderliche Umgebungsvariablen (Produktion)

- `SECRET_KEY`: **Erforderlich für Produktion.** Ein langer, zufälliger String für die Sitzungssicherheit (mindestens 32 Zeichen).
  - *In Entwicklung:* Wird automatisch generiert (mit Warnung)

### 📧 Optionale Umgebungsvariablen

- `DATABASE_URL`: Verbindungs-String für die Datenbank (Standard: `sqlite:///app.db`)
- `ADMINS`: Admin-E-Mail-Adressen (kommagetrennt, z.B. `admin1@example.com,admin2@example.com`)
- `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USERNAME`, `MAIL_PASSWORD`: Einstellungen für den E-Mail-Versand
- `FLASK_APP`: Sollte auf `kilakochen` gesetzt sein (Standard)
- `FLASK_DEBUG`: Aktiviert den Debug-Modus (Standard: `false` in `.flaskenv`)
- `FLASK_CONFIG`: Konfigurationsumgebung (`development`, `testing`, `staging`, `production`)
- `FLASK_FORCE_HTTPS`: Erzwingt HTTPS-Umleitung in Produktion (Standard: `false`)

## 🏥 Health-Checks

Die Anwendung stellt folgende Health-Check Endpunkte bereit:

- **`GET /health`** – Einfacher Liveness-Check
- **`GET /readiness`** – Readiness-Check (prüft Datenbankverbindung)
- **`GET /health/detailed`** – Detaillierter Status aller Komponenten

Beispiel:
```bash
curl http://localhost:5000/health
# → {"status": "ok", "message": "Application is running", "timestamp": "..."}

curl http://localhost:5000/readiness
# → {"status": "ready", "database": "connected", ...}
```

### 📄 .env-Beispieldatei

```bash
# Erforderlich für Produktion
SECRET_KEY=your-very-secure-secret-key-here-at-least-32-characters

# Optional
DATABASE_URL=sqlite:////path/to/your/database.db
ADMINS=admin@kinderladen.de,webmaster@kinderladen.de
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@example.com
MAIL_PASSWORD=your-email-password

# Flask-Konfiguration
FLASK_APP=kilakochen
FLASK_DEBUG=false
FLASK_FORCE_HTTPS=true
```

**Hinweis:** In der Entwicklung können Sie ohne explizite SECRET_KEY starten – es wird eine Standard-Key verwendet und eine Warnung ausgegeben.

## Starten der Anwendung

Im aktivierten virtuellen Umfeld:

```bash
flask run
```

Die Anwendung ist standardmäßig unter `http://127.0.0.1:5000` erreichbar.

## Projektstruktur

- `src/kilakochen/`: Hauptpaket der Anwendung.
  - `_version.py`: Zentrale Versionsverwaltung (aus pyproject.toml)
  - `__init__.py`: Flask-App-Factory und Konfiguration
  - `auth/`: Authentifizierung (Login/Logout) mit Rate-Limiting
  - `health/`: Health-Check Endpunkte (/health, /readiness)
  - `recipe/`: Verwaltung von Rezepten
  - `ingredient/`: Verwaltung von Zutaten
  - `main/`: Hauptlogik (Wochenpläne, Index, Statistiken) mit Bulk-Loading
  - `user/`: Benutzer-Verwaltung
  - `utils/`: Zentrale Utility-Funktionen (get_date, get_week)
  - `models.py`: Datenbankmodelle
  - `config.py`: Konfigurationsumgebungen (Dev/Prod/Staging/Testing)
  - `templates/`: HTML-Templates
- `docs/`: Projekt-Dokumentation
  - `ANALYSE.md`: Vollständige Projektanalyse
  - `P0_KRITISCHE_FIXES_PLAN.md`: Detaillierter Plan für kritische Fixes (✅ erledigt)
  - `P1_HOCHPRIORITAER_PLAN.md`: Detaillierter Plan für hochprioritäre Fixes (✅ erledigt)
  - `ER_DIAGRAMM.md`: Entity-Relationship-Diagramm der Datenbank
- `migrations/`: Datenbank-Migrationsskripte (Alembic)
- `tests/`: Automatisierte Tests (mit pytest-cov)

## 📚 Dokumentation

- [Projektanalyse](docs/ANALYSE.md) – Vollständige Bewertung und Empfehlungen
- [P0 Kritische Fixes Plan](docs/P0_KRITISCHE_FIXES_PLAN.md) – Umsetzung der Priorität-0-Probleme
- [ER-Diagramm](docs/ER_DIAGRAMM.md) – Datenbankmodell-Visualisierung
