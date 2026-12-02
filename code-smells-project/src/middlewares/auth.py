import functools

from flask import g, request

from src.errors import AuthenticationError, ForbiddenError
from src.services import auth_service


def require_role(*roles):
    """Exige token Bearer válido; se `roles` for informado, restringe por tipo de usuário."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            usuario = auth_service.verificar_token(token) if token else None
            if not usuario:
                raise AuthenticationError("Não autenticado")
            if roles and usuario["tipo"] not in roles:
                raise ForbiddenError("Sem permissão")
            g.user = usuario
            return fn(*args, **kwargs)
        return wrapper
    return decorator
