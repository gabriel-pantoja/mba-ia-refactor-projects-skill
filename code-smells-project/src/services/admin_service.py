import logging

from src.models import pedido_model, produto_model, usuario_model
from src.models.database import get_db

logger = logging.getLogger(__name__)


def resetar_banco():
    pedido_model.apagar_tudo(get_db())
    logger.warning("Banco de dados resetado")


def status_saude():
    conn = get_db()
    return {
        "produtos": produto_model.contar(conn),
        "usuarios": usuario_model.contar(conn),
        "pedidos": pedido_model.contar(conn),
    }
