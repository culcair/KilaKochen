import logging
from logging.handlers import SMTPHandler, RotatingFileHandler
import os
from flask import Flask, request, current_app, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_babel import Babel, lazy_gettext as _l
from flask_bootstrap import Bootstrap5
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import MetaData, exc
from config import Config
from flask_wtf import CSRFProtect


from kilakochen._version import __version__


def get_locale():
    return request.accept_languages.best_match(current_app.config["LANGUAGES"])


migrate = Migrate()
login = LoginManager()
login.login_view = "auth.login"
login.login_message = _l("Please log in to access this page.")
babel = Babel()
talisman = Talisman()
bootstrap = Bootstrap5()
csrf = CSRFProtect()

# Rate-Limiter für Schutz vor Brute-Force-Angriffen (P1-8)
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"  # In Produktion: Redis verwenden
)

metadata = MetaData(
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
)

db = SQLAlchemy(metadata=metadata)


def create_app(config_class=None):
    """
    Erstellt und konfiguriert die Flask-Anwendung (P1-11).
    
    Args:
        config_class: Konfigurationsklasse oder None für automatische Selektion
                     basierend auf FLASK_CONFIG Umgebungsvariable
    """
    from config import get_config
    
    if config_class is None:
        config_class = get_config()
    
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.logger.info(app.config["SQLALCHEMY_DATABASE_URI"])
    db.init_app(app)
    migrate.init_app(app, db)
    login.init_app(app)
    babel.init_app(app, locale_selector=get_locale)
    bootstrap.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    if not app.testing and not app.debug:
        talisman.init_app(app)

    from kilakochen.errors import bp as errors_bp

    app.register_blueprint(errors_bp)

    from kilakochen.health import bp as health_bp

    app.register_blueprint(health_bp)

    from kilakochen.user import bp as user_bp

    app.register_blueprint(user_bp, url_prefix="/user")

    from kilakochen.auth import bp as auth_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")

    from kilakochen.recipe import bp as bp

    app.register_blueprint(bp, url_prefix="/recipe")

    from kilakochen.ingredient import bp as bp

    app.register_blueprint(bp, url_prefix="/ingredient")

    from kilakochen.main import bp as main_bp

    app.register_blueprint(main_bp)

    from kilakochen.cli import bp as cli_bp

    app.register_blueprint(cli_bp)

    if app.config["CONTENT_SECURITY_POLICY"]:
        talisman.content_security_policy = app.config["CONTENT_SECURITY_POLICY"]

    app.config["VERSION"] = __version__

    @app.before_request
    def check_db():
        # Im Testing-Modus überspringen wir den Check oder regeln das anders
        if app.testing:
            return

        # Statische Dateien und die Setup-Route selbst müssen erreichbar sein
        if request.endpoint in ["static", "main.setup_db"]:
            return

        # Wir prüfen nur, ob die User-Tabelle existiert
        try:
            from kilakochen.models import User
            db.session.query(User).first()
        except exc.OperationalError:
            # Datenbank oder Tabellen fehlen
            return redirect(url_for("main.setup_db"))
        except Exception as e:
            # Andere Fehler sollten geloggt werden
            current_app.logger.error(f"Datenbankfehler: {e}")
            return redirect(url_for("main.setup_db"))

    if not app.debug and not app.testing:
        if app.config["MAIL_SERVER"]:
            auth = None
            if app.config["MAIL_USERNAME"] or app.config["MAIL_PASSWORD"]:
                auth = (app.config["MAIL_USERNAME"], app.config["MAIL_PASSWORD"])
            secure = None
            if app.config["MAIL_USE_TLS"]:
                secure = ()
            mail_handler = SMTPHandler(
                mailhost=(app.config["MAIL_SERVER"], app.config["MAIL_PORT"]),
                fromaddr="no-reply@" + app.config["MAIL_SERVER"],
                toaddrs=app.config["ADMINS"],
                subject="KiLa Kochen Failure",
                credentials=auth,
                secure=secure,
            )
            mail_handler.setLevel(logging.ERROR)
            app.logger.addHandler(mail_handler)

        # Absoluter Pfad (unabhängig vom cwd, z. B. unter Phusion Passenger)
        logs_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "logs",
        )
        os.makedirs(logs_dir, exist_ok=True)
        file_handler = RotatingFileHandler(
            os.path.join(logs_dir, "kilakochen.log"), maxBytes=10240, backupCount=10
        )
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s: %(message)s " "[in %(pathname)s:%(lineno)d]"
            )
        )
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)

        app.logger.setLevel(logging.INFO)
        app.logger.info("kilakochen startup")

    return app


from kilakochen import models
from kilakochen.models import (
    User,
    Recipe,
    RecipeCategory,
    Ingredient,
    Allergen,
    IngredientsGroup,
    Unit,
    RecipeIngredient,
    MealPlan,
)


def main():
    """Konsolen-Einstieg (pyproject [project.scripts] kilakochen = "kilakochen:main")."""
    create_app().run()
