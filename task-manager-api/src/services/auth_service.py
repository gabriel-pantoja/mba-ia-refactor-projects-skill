from itsdangerous import BadSignature, URLSafeTimedSerializer

from src.errors import AuthenticationError, ForbiddenError, ValidationError
from src.repositories import user_repository


def _serializer(secret_key):
    return URLSafeTimedSerializer(secret_key, salt='auth-token')


def issue_token(user, secret_key):
    return _serializer(secret_key).dumps({'uid': user.id})


def authenticate(token, secret_key, max_age):
    """Returns the active user owning the token or raises AuthenticationError."""
    try:
        payload = _serializer(secret_key).loads(token, max_age=max_age)
    except BadSignature:
        raise AuthenticationError('Token inválido ou expirado')
    user = user_repository.get(payload.get('uid'))
    if not user or not user.active:
        raise AuthenticationError('Token inválido ou expirado')
    return user


def login(email, password, secret_key):
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha são obrigatórios')
    user = user_repository.get_by_email(email)
    if not user or not user.check_password(password):
        raise AuthenticationError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    return user, issue_token(user, secret_key)
