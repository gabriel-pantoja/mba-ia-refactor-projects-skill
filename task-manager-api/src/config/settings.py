"""Environment-based configuration. No secrets live in source code."""
import logging
import os
import secrets

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

PLACEHOLDER_SECRETS = ('', 'change-me', 'changeme', 'secret')


def _env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')


def _secret_key(debug):
    key = os.environ.get('SECRET_KEY', '').strip()
    if key.lower() in PLACEHOLDER_SECRETS:
        if not debug:
            raise RuntimeError('SECRET_KEY must be set to a strong random value '
                               '(or run with DEBUG=true for an ephemeral development key)')
        logger.warning('SECRET_KEY not set: using an ephemeral key (tokens expire on restart)')
        return secrets.token_hex(32)
    return key


class Settings:
    DEBUG = _env_bool('DEBUG', False)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URI', 'sqlite:///tasks.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = _secret_key(DEBUG)

    # Schema is managed by migrations (`flask --app src.app db upgrade`); opt in to create_all for throwaway DBs.
    AUTO_CREATE_SCHEMA = _env_bool('AUTO_CREATE_SCHEMA', False)

    HOST = os.environ.get('HOST', '127.0.0.1')
    PORT = int(os.environ.get('PORT', '5000'))
    # Explicit allow-list; empty (default) disables cross-origin access.
    CORS_ORIGINS = [o.strip() for o in os.environ.get('CORS_ORIGINS', '').split(',') if o.strip()]

    TOKEN_MAX_AGE_SECONDS = int(os.environ.get('TOKEN_MAX_AGE_SECONDS', str(8 * 3600)))
    RATELIMIT_ENABLED = _env_bool('RATELIMIT_ENABLED', True)
    RATELIMIT_STORAGE_URI = os.environ.get('RATELIMIT_STORAGE_URI', 'memory://')

    # SMTP is optional: when SMTP_HOST is empty, notifications are only logged.
    SMTP_HOST = os.environ.get('SMTP_HOST', '')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
    SMTP_USER = os.environ.get('SMTP_USER', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
