"""Regras de negócio de pedidos e relatório de vendas."""
from src.config.settings import (
    DESCONTO_FAIXAS, STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE,
)
from src.errors import NotFoundError, ValidationError
from src.models import pedido_model, produto_model, usuario_model
from src.models.database import get_db
from src.services import notification_service


def criar(usuario_id, itens):
    conn = get_db()
    if not usuario_model.buscar_por_id(conn, usuario_id):
        raise NotFoundError("Usuário não encontrado")

    produtos = produto_model.buscar_por_ids(conn, [i["produto_id"] for i in itens])
    total = 0
    for item in itens:
        produto = produtos.get(item["produto_id"])
        if produto is None:
            raise ValidationError(f"Produto {item['produto_id']} não encontrado")
        if produto["estoque"] < item["quantidade"]:
            raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
        total += produto["preco"] * item["quantidade"]

    pedido_id = pedido_model.inserir_com_itens(conn, usuario_id, itens, total, STATUS_PENDENTE)
    notification_service.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def listar_todos():
    return pedido_model.listar(get_db())


def listar_por_usuario(usuario_id):
    return pedido_model.listar(get_db(), usuario_id)


def atualizar_status(pedido_id, novo_status):
    conn = get_db()
    status_atual = pedido_model.buscar_status(conn, pedido_id)
    if status_atual is None:
        raise NotFoundError("Pedido não encontrado")

    cancelando = novo_status == STATUS_CANCELADO and status_atual != STATUS_CANCELADO
    pedido_model.atualizar_status(conn, pedido_id, novo_status, devolver_estoque=cancelando)

    if novo_status == STATUS_APROVADO:
        notification_service.pedido_aprovado(pedido_id)
    if cancelando:
        notification_service.pedido_cancelado(pedido_id)


def relatorio_vendas():
    resumo = pedido_model.resumo_vendas(get_db())
    faturamento = resumo["faturamento"]
    desconto = 0
    for minimo, percentual in DESCONTO_FAIXAS:
        if faturamento > minimo:
            desconto = faturamento * percentual
            break
    total_pedidos = resumo["total_pedidos"]
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": resumo["pendentes"],
        "pedidos_aprovados": resumo["aprovados"],
        "pedidos_cancelados": resumo["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
