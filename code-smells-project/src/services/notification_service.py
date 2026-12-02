"""Notificações de pedido. Ponto único para integrar email/SMS/push reais."""
import logging

logger = logging.getLogger(__name__)


def pedido_criado(pedido_id, usuario_id):
    logger.info("Notificação (email/SMS/push) enfileirada: pedido=%s usuario=%s", pedido_id, usuario_id)


def pedido_aprovado(pedido_id):
    logger.info("Pedido %s aprovado; preparar envio", pedido_id)


def pedido_cancelado(pedido_id):
    logger.info("Pedido %s cancelado; estoque devolvido", pedido_id)
