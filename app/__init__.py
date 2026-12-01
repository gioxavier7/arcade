from flask import Flask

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

    return app
