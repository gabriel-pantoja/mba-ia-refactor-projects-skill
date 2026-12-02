from functools import wraps

from flask import g, request

from src.errors import AuthenticationError, ForbiddenError
from src.services import auth_service


def _token_from_header():
    header = request.headers.get('Authorization', '')
    if header.startswith('Bearer '):
        return header[len('Bearer '):].strip()
    return None


def require_auth(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = _token_from_header()
        if not token:
            raise AuthenticationError('Autenticação necessária')
        g.current_user = auth_service.authenticate(token)
        return view(*args, **kwargs)
    return wrapper


def require_admin(view):
    @wraps(view)
    @require_auth
    def wrapper(*args, **kwargs):
        if not g.current_user.is_admin():
            raise ForbiddenError('Apenas administradores podem realizar esta ação')
        return view(*args, **kwargs)
    return wrapper


def optional_auth(view):
    """Identifies the caller when a token is sent; anonymous calls pass through."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = _token_from_header()
        g.current_user = auth_service.authenticate(token) if token else None
        return view(*args, **kwargs)
    return wrapper
