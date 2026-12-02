import logging
from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event

from src.errors import AppError

db = SQLAlchemy()
logger = logging.getLogger(__name__)


def enable_sqlite_foreign_keys(engine):
    """SQLite ignores FOREIGN KEY constraints unless the PRAGMA is set per connection."""
    if engine.dialect.name != 'sqlite':
        return

    @event.listens_for(engine, 'connect')
    def _set_pragma(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()


@contextmanager
def transaction(error_message):
    """Commit on success; rollback and raise a 500 AppError on any failure."""
    try:
        yield db.session
        db.session.commit()
    except AppError:
        db.session.rollback()
        raise
    except Exception:
        db.session.rollback()
        logger.exception(error_message)
        raise AppError(error_message, 500)
