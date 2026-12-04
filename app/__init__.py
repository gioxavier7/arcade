from flask import Flask, app

from app.config import Config
from app.persistence.database import db

def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)

    from app.persistence import models

    with app.app_context():
        db.create_all()

    from app.routes.catalog_routes import catalog_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.library_routes import library_bp
    from app.routes.review_routes import review_bp

    app.register_blueprint(review_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(library_bp)

    return app
