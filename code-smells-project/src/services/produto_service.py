import logging
import sqlite3

from src.errors import ConflictError, NotFoundError
from src.models import produto_model
from src.models.database import get_db

logger = logging.getLogger(__name__)


def listar():
    return produto_model.listar(get_db())


def buscar(produto_id):
    produto = produto_model.buscar_por_id(get_db(), produto_id)
    if not produto:
        raise NotFoundError("Produto não encontrado")
    return produto


def pesquisar(termo, categoria, preco_min, preco_max):
    return produto_model.pesquisar(get_db(), termo, categoria, preco_min, preco_max)


def criar(dados):
    produto_id = produto_model.inserir(
        get_db(), dados["nome"], dados["descricao"], dados["preco"], dados["estoque"], dados["categoria"]
    )
    logger.info("Produto criado id=%s", produto_id)
    return produto_id


def atualizar(produto_id, dados):
    buscar(produto_id)
    produto_model.atualizar(
        get_db(), produto_id, dados["nome"], dados["descricao"], dados["preco"], dados["estoque"], dados["categoria"]
    )


def remover(produto_id):
    buscar(produto_id)
    try:
        produto_model.remover(get_db(), produto_id)
    except sqlite3.IntegrityError:
        raise ConflictError("Produto possui pedidos associados e não pode ser removido")
    logger.info("Produto removido id=%s", produto_id)
