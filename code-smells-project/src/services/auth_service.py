"""Emissão e verificação de tokens assinados e verificação de senha."""
from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash

from src.config.settings import TOKEN_MAX_AGE_SECONDS
from src.errors import AuthenticationError, ValidationError
from src.models import usuario_model
from src.models.database import get_db

_SALT = "auth-token"


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=_SALT)


def emitir_token(usuario):
    return _serializer().dumps({"id": usuario["id"], "tipo": usuario["tipo"]})


def verificar_token(token):
    try:
        return _serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
    except BadSignature:
        return None


def login(email, senha):
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    row = usuario_model.buscar_row_por_email(get_db(), email)
    if not row or not check_password_hash(row["senha"], senha):
        raise AuthenticationError("Email ou senha inválidos")
    usuario = {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
    return usuario, emitir_token(usuario)
