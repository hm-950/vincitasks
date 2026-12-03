"""VinciTasks : API de gestion de tâches (fil rouge du module CI/CD M1)."""
from flask import Flask

from app.config import Config
from app.db import init_db
from app.routes import bp

# En-têtes posés sur toutes les réponses, erreurs 404 comprises (alertes ZAP)
EN_TETES_SECURITE = {
    # Le navigateur respecte le Content-Type annoncé (ZAP 10021)
    "X-Content-Type-Options": "nosniff",
    # API JSON : rien à charger. frame-ancestors, form-action et base-uri ne
    # retombent pas sur default-src : il faut les fermer un par un (ZAP 10038, 10055)
    "Content-Security-Policy": (
        "default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
    ),
    # Pas de données de tâches dans un cache partagé ou du navigateur
    "Cache-Control": "no-store",
    # Réponses lisibles seulement par la même origine (ZAP 90004)
    "Cross-Origin-Resource-Policy": "same-origin",
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    init_db(app)
    app.register_blueprint(bp)

    @app.after_request
    def ajouter_en_tetes_securite(response):
        response.headers.update(EN_TETES_SECURITE)
        return response

    return app
