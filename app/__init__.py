from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect, CSRFError
from app.config import Config
from app.persistence.database import db

csrf = CSRFProtect()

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

    # testes 
    if (
        app.config.get("TESTING")
        and not (test_config or {}).get("WTF_CSRF_ENABLED", False)
    ):
        app.config["WTF_CSRF_ENABLED"] = False

    db.init_app(app)
    csrf.init_app(app)

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return jsonify({
            "error": "Token CSRF inválido ou ausente."
        }), 400

    from app.persistence import models

    with app.app_context():
        db.create_all()

    from app.routes.catalog_routes import catalog_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.library_routes import library_bp
    from app.routes.review_routes import review_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(library_bp)
    app.register_blueprint(review_bp)

    return app