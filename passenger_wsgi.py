"""
Phusion Passenger (netcup) WSGI-Einstieg.

Passenger startet diese Datei mit dem System-Python; wir wechseln per
os.execl in die virtuelle Umgebung der App (venv/ im App-Root).
"""
import os
import shutil
import sys

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.path.join(APP_ROOT, "venv", "bin", "python")
# vendor/ ist für genau CPython 3.12 gebaut (cp312-Wheels, PEP-695-Syntax in Deps)
REQUIRED_PYTHON = (3, 12)

if sys.version_info[:2] != REQUIRED_PYTHON:
    # Passenger/Plesk-Interpreter hat die falsche Version -> in Python 3.12 wechseln
    for candidate in (VENV_PYTHON, shutil.which("python3.12")):
        if candidate and os.path.exists(candidate) and os.path.realpath(candidate) != os.path.realpath(sys.executable):
            os.execl(candidate, candidate, *sys.argv)
    raise RuntimeError(
        f"KilaKochen braucht exakt Python {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]} "
        f"(vendor/ enthält cp312-Wheels), läuft aber unter {sys.version.split()[0]}. "
        "Bitte in Plesk die Python-Version 3.12 einstellen und/oder das venv neu anlegen: "
        "python3.12 -m venv venv"
    )

# vendor/ enthält die Python-Module (Wheels, entpackt – kein pip auf dem Server nötig),
# src/ das kilakochen-Package, Repo-Root die config.py
sys.path.insert(0, os.path.join(APP_ROOT, "src"))
sys.path.insert(0, os.path.join(APP_ROOT, "vendor"))
sys.path.insert(0, APP_ROOT)

# Produktion erzwingen. Echte Secrets kommen aus der .env auf dem Server
# (gitignored, wird nicht deployt) bzw. aus den Umgebungsvariablen.
os.environ.setdefault("FLASK_CONFIG", "production")

from werkzeug.middleware.proxy_fix import ProxyFix

from kilakochen import create_app

application = create_app()
# TLS wird bei netcup am Webserver terminiert; ProxyFix sorgt dafür, dass
# url_for(_external=True) und request.is_secure hinter dem Proxy stimmen.
application.wsgi_app = ProxyFix(application.wsgi_app, x_proto=1, x_host=1, x_port=1)
