"""
Health-Check Endpunkte für Betriebsbereitschaft (P1-12).

Endpunkte:
- /health: Einfacher Liveness-Check
- /readiness: Readiness-Check (Datenbank-Verbindung)
- /health/detailed: Detaillierter Status aller Komponenten
"""
from datetime import datetime, timezone
from flask import jsonify
from sqlalchemy import text

from kilakochen import db
from kilakochen.health import bp


@bp.route("/health")
def health():
    """
    Einfacher Health-Check (Liveness).
    Prüft, ob die Anwendung läuft.
    """
    return jsonify({
        "status": "ok",
        "message": "Application is running",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@bp.route("/readiness")
def readiness():
    """
    Readiness-Check für Kubernetes/Container-Orchestrierung.
    Prüft, ob die Anwendung bereit ist, Anfragen zu bearbeiten.
    """
    try:
        # Prüfe Datenbankverbindung
        db.session.execute(text("SELECT 1"))
        
        return jsonify({
            "status": "ready",
            "message": "Application is ready to accept requests",
            "database": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 200
    except Exception as e:
        return jsonify({
            "status": "not_ready",
            "message": "Application is not ready",
            "database": "disconnected",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 503


@bp.route("/health/detailed")
def health_detailed():
    """
    Detaillierter Health-Check mit allen Komponenten.
    """
    health_status = {
        "status": "ok",
        "application": "running",
        "database": check_database(),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    # Wenn eine Komponente fehlschlägt, Status auf "degraded" setzen
    if health_status["database"]["status"] == "error":
        health_status["status"] = "degraded"
    
    status_code = 200 if health_status["status"] == "ok" else 503
    return jsonify(health_status), status_code


def check_database():
    """Prüft die Datenbankverbindung."""
    try:
        db.session.execute(text("SELECT 1"))
        return {"status": "ok", "message": "Database connected"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
