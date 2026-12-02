import logging
import sqlite3

from werkzeug.security import generate_password_hash

from src.config.settings import TIPO_CLIENTE
from src.errors import ConflictError, NotFoundError
from src.models import usuario_model
from src.models.database import get_db

logger = logging.getLogger(__name__)


def listar():
    return usuario_model.listar(get_db())


def buscar(usuario_id):
    usuario = usuario_model.buscar_por_id(get_db(), usuario_id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return usuario


def criar(nome, email, senha):
    try:
        usuario_id = usuario_model.inserir(get_db(), nome, email, generate_password_hash(senha), TIPO_CLIENTE)
    except sqlite3.IntegrityError:
        raise ConflictError("Email já cadastrado")
    logger.info("Usuário criado id=%s", usuario_id)
    return usuario_id
