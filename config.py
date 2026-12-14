import os
import warnings
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, ".env"))


class BaseConfig:
    """Basiskonfiguration für alle Umgebungen (P1-11)."""
    
    # SECRET_KEY: In Produktion erforderlich, in Entwicklung Fallback
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-CHANGE-IN-PRODUCTION"
    
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL"
    ) or "sqlite:///" + os.path.join(basedir, "app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    MAIL_SERVER = os.environ.get("MAIL_SERVER")
    MAIL_PORT = int(os.environ.get("MAIL_PORT") or 25)
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS") is not None
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    
    ADMINS = os.environ.get("ADMINS", "").split(",") or ["webmaster@kinderladen-jakobistrasse.de"]
    LANGUAGES = ["en", "de"]
    MS_TRANSLATOR_KEY = os.environ.get("MS_TRANSLATOR_KEY")
    
    # Session-Sicherheit (basierend auf FLASK_FORCE_HTTPS)
    FLASK_FORCE_HTTPS = os.environ.get("FLASK_FORCE_HTTPS", "false").lower() == "true"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", str(FLASK_FORCE_HTTPS))
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE") or "Lax"
    SESSION_COOKIE_HTTPONLY = os.environ.get("SESSION_COOKIE_HTTPONLY", "true").lower() == "true"
    REMEMBER_COOKIE_SECURE = os.environ.get("REMEMBER_COOKIE_SECURE", str(FLASK_FORCE_HTTPS))
    
    CONTENT_SECURITY_POLICY = os.environ.get("CONTENT_SECURITY_POLICY")
    UMAMI_SCRIPT_URL = os.environ.get("SIMPLE_ANALYTICS_SCRIPT_URL")
    UMAMI_SITE_ID = os.environ.get("SIMPLE_ANALYTICS_SITE_ID")


class DevelopmentConfig(BaseConfig):
    """Konfiguration für Entwicklungsumgebung (P1-11)."""
    
    DEBUG = True
    TESTING = False
    SQLALCHEMY_ECHO = True  # SQL-Queries in Konsole ausgeben
    FLASK_FORCE_HTTPS = False
    
    # In Entwicklung: Standard-SECRET_KEY erlauben mit Warnung
    if BaseConfig.SECRET_KEY == "dev-secret-key-CHANGE-IN-PRODUCTION":
        warnings.warn(
            "DEVELOPMENT MODE: Standard SECRET_KEY wird verwendet. "
            "Für Produktion bitte SECRET_KEY Umgebungsvariable setzen!",
            UserWarning,
            stacklevel=2
        )


class TestingConfig(BaseConfig):
    """Konfiguration für Tests (P1-11)."""
    
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    FLASK_FORCE_HTTPS = False
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_ECHO = False


class StagingConfig(BaseConfig):
    """Konfiguration für Staging-Umgebung (P1-11)."""
    
    DEBUG = False
    TESTING = False
    FLASK_FORCE_HTTPS = True
    SESSION_COOKIE_SECURE = True


class ProductionConfig(BaseConfig):
    """Konfiguration für Produktionsumgebung (P1-11)."""
    
    DEBUG = False
    TESTING = False
    FLASK_FORCE_HTTPS = True
    SESSION_COOKIE_SECURE = True
    
    # In Produktion: SECRET_KEY muss gesetzt sein
    if BaseConfig.SECRET_KEY == "dev-secret-key-CHANGE-IN-PRODUCTION":
        raise ValueError(
            "SECRET_KEY muss für Produktion explizit gesetzt sein! "
            "Bitte Umgebungsvariable SECRET_KEY konfigurieren."
        )


# Config-Selektion über Umgebungsvariable
config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "staging": StagingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}


def get_config():
    """Gibt die Config-Klasse basierend auf FLASK_CONFIG zurück."""
    env = os.environ.get("FLASK_CONFIG", "development")
    return config_by_name.get(env, DevelopmentConfig)


# Standard-Config für Abwärtskompatibilität
Config = get_config()
