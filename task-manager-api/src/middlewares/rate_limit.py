"""Brute-force protection for /login (per client IP and per target email)."""
from flask import request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from src.config.constants import LOGIN_RATE_LIMIT

limiter = Limiter(get_remote_address)


def _login_email_key():
    data = request.get_json(silent=True)
    email = data.get('email') if isinstance(data, dict) else None
    return f'login:{str(email).lower()}' if email else get_remote_address()


def limit_login(view):
    view = limiter.limit(LOGIN_RATE_LIMIT, key_func=_login_email_key)(view)
    return limiter.limit(LOGIN_RATE_LIMIT)(view)
