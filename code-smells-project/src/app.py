"""Composition root: cria e conecta a aplicação."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.middlewares.error_handler import register_error_handlers
from src.models import seed
from src.models.database import get_db, init_db, init_schema
from src.views.routes import register_routes

logger = logging.getLogger(__name__)


def create_app(config=Settings):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = Flask(__name__)
    app.config.from_object(config)
    CORS(app, origins=app.config["CORS_ORIGINS"])
    init_db(app)
    register_error_handlers(app)
    register_routes(app)
    with app.app_context():
        init_schema()
        seed.seed_if_empty(get_db())
    return app


if __name__ == "__main__":
    application = create_app()
    logger.info("Servidor em http://%s:%s", Settings.HOST, Settings.PORT)
    application.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
