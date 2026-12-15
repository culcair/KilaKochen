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
# vendor/ ist für genau die Ziel-Python-Version gebaut (cp311-Wheels, siehe
# scripts/vendor-deps.sh -> PYTHON_VERSION)
REQUIRED_PYTHON = (3, 11)

if sys.version_info[:2] != REQUIRED_PYTHON:
    # Passenger/Plesk-Interpreter hat die falsche Version -> in Ziel-Version wechseln
    exe = f"python{REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]}"
    for candidate in (VENV_PYTHON, shutil.which(exe)):
        if candidate and os.path.exists(candidate) and os.path.realpath(candidate) != os.path.realpath(sys.executable):
            os.execl(candidate, candidate, *sys.argv)
    raise RuntimeError(
        f"KilaKochen braucht exakt Python {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]} "
        f"(vendor/ enthält cp{REQUIRED_PYTHON[0]}{REQUIRED_PYTHON[1]}-Wheels), läuft aber unter {sys.version.split()[0]}. "
        f"Bitte in Plesk die Python-Version {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]} einstellen "
        f"und/oder das venv neu anlegen: {exe} -m venv venv"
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
