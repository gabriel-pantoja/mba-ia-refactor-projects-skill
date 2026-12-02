from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer

from src.errors import AuthenticationError, ForbiddenError, ValidationError
from src.repositories import user_repository


def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='auth-token')


def issue_token(user):
    return _serializer().dumps({'uid': user.id})


def authenticate(token):
    """Returns the active user owning the token or raises AuthenticationError."""
    try:
        payload = _serializer().loads(token, max_age=current_app.config['TOKEN_MAX_AGE_SECONDS'])
    except BadSignature:
        raise AuthenticationError('Token inválido ou expirado')
    user = user_repository.get(payload.get('uid'))
    if not user or not user.active:
        raise AuthenticationError('Token inválido ou expirado')
    return user


def login(email, password):
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    user = user_repository.get_by_email(email)
    if not user or not user.check_password(password):
        raise AuthenticationError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    return user, issue_token(user)
