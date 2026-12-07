from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_migrate import Migrate
from werkzeug.middleware.proxy_fix import ProxyFix
from app.config import Config
from app.persistence.database import db

csrf = CSRFProtect()
migrate = Migrate()

def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY não configurada. "
            "Defina a variável de ambiente SECRET_KEY."
        )

    if (
        app.config.get("TESTING")
        and not (test_config or {}).get("WTF_CSRF_ENABLED", False)
    ):
        app.config["WTF_CSRF_ENABLED"] = False

    if app.config.get("TRUST_PROXY"):
        # um único proxy na frente (o do provedor de hospedagem)
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return jsonify({
            "error": "Token CSRF inválido ou ausente."
        }), 400

    from app.persistence import models
    from app.routes.catalog_routes import catalog_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.library_routes import library_bp
    from app.routes.review_routes import review_bp
    from app.routes.page_routes import pages_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(library_bp)
    app.register_blueprint(review_bp)
    app.register_blueprint(pages_bp)

    return app