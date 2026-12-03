from functools import wraps

from flask import current_app, g, request

from src.config.constants import ADMIN_ROLE
from src.errors import AuthenticationError, ForbiddenError
from src.services import auth_service

FORBIDDEN_MESSAGE = 'Você não tem permissão para realizar esta ação'
ADMIN_ONLY_MESSAGE = 'Apenas administradores podem realizar esta ação'


def _token_from_header():
    header = request.headers.get('Authorization', '')
    if header.startswith('Bearer '):
        return header[len('Bearer '):].strip()
    return None


def _authenticate(token):
    config = current_app.config
    return auth_service.authenticate(token, config['SECRET_KEY'], config['TOKEN_MAX_AGE_SECONDS'])


def require_auth(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = _token_from_header()
        if not token:
            raise AuthenticationError('Autenticação necessária')
        g.current_user = _authenticate(token)
        return view(*args, **kwargs)
    return wrapper


def require_roles(*roles, message=FORBIDDEN_MESSAGE):
    """Authentication plus authorization: the caller must hold one of the given roles."""
    def decorator(view):
        @wraps(view)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.current_user.role not in roles:
                raise ForbiddenError(message)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def require_admin(view):
    return require_roles(ADMIN_ROLE, message=ADMIN_ONLY_MESSAGE)(view)


def require_self_or_roles(param, *roles):
    """Allow the user identified by the `param` URL argument, or any of the given roles."""
    def decorator(view):
        @wraps(view)
        @require_auth
        def wrapper(*args, **kwargs):
            user = g.current_user
            if user.id != kwargs.get(param) and user.role not in roles:
                raise ForbiddenError(FORBIDDEN_MESSAGE)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def optional_auth(view):
    """Identifies the caller when a token is sent; anonymous calls pass through."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = _token_from_header()
        g.current_user = _authenticate(token) if token else None
        return view(*args, **kwargs)
    return wrapper
