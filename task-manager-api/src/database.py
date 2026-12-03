import logging
from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

from src.errors import AppError, ConflictError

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
def transaction(error_message, conflict_message=None):
    """Commit on success; rollback on failure.

    A unique-constraint race becomes a 409 (when conflict_message is given); anything
    else becomes a 500 AppError.
    """
    try:
        yield db.session
        db.session.commit()
    except AppError:
        db.session.rollback()
        raise
    except IntegrityError:
        db.session.rollback()
        logger.exception(error_message)
        if conflict_message:
            raise ConflictError(conflict_message)
        raise AppError(error_message, 500)
    except Exception:
        db.session.rollback()
        logger.exception(error_message)
        raise AppError(error_message, 500)


def commit(error_message, conflict_message=None):
    """Commit changes already staged on the session (same error mapping as transaction)."""
    with transaction(error_message, conflict_message):
        pass
