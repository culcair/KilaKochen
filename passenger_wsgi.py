"""
Phusion Passenger (netcup) WSGI-Einstieg.

Passenger startet diese Datei mit dem System-Python; wir wechseln per
os.execl in die virtuelle Umgebung der App (venv/ im App-Root).
"""
import os
import sys

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.path.join(APP_ROOT, "venv", "bin", "python")

if os.path.exists(VENV_PYTHON) and os.path.realpath(sys.executable) != os.path.realpath(VENV_PYTHON):
    os.execl(VENV_PYTHON, VENV_PYTHON, *sys.argv)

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
