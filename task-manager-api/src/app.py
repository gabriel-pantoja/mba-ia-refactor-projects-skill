"""Composition root. Run with: python -m src.app"""
import logging

from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate

from src import models  # noqa: F401  (registers tables on the metadata)
from src.config.settings import Settings
from src.database import db, enable_sqlite_foreign_keys
from src.middlewares.error_handler import register_error_handlers
from src.middlewares.rate_limit import limiter
from src.views.routes import register_routes


def create_app(config_object=Settings):
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    app = Flask(__name__)
    app.config.from_object(config_object)

    CORS(app, origins=app.config['CORS_ORIGINS'])
    db.init_app(app)
    Migrate(app, db)
    limiter.init_app(app)
    register_error_handlers(app)
    register_routes(app)

    with app.app_context():
        enable_sqlite_foreign_keys(db.engine)
        if app.config.get('AUTO_CREATE_SCHEMA'):
            db.create_all()
    return app


if __name__ == '__main__':
    application = create_app()
    application.run(debug=application.config['DEBUG'],
                    host=application.config['HOST'],
                    port=application.config['PORT'])
