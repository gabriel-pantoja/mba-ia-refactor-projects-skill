from flask import g, jsonify

from src.config.settings import TIPO_ADMIN
from src.controllers import validators
from src.errors import ForbiddenError
from src.services import pedido_service


def _exigir_dono_ou_admin(usuario_id):
    if g.user["tipo"] != TIPO_ADMIN and g.user["id"] != usuario_id:
        raise ForbiddenError("Sem permissão")


def criar():
    usuario_id, itens = validators.validar_pedido(validators.corpo_json())
    _exigir_dono_ou_admin(usuario_id)
    resultado = pedido_service.criar(usuario_id, itens)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_todos():
    return jsonify({"dados": pedido_service.listar_todos(), "sucesso": True}), 200


def listar_por_usuario(usuario_id):
    _exigir_dono_ou_admin(usuario_id)
    return jsonify({"dados": pedido_service.listar_por_usuario(usuario_id), "sucesso": True}), 200


def atualizar_status(pedido_id):
    status = validators.validar_status(validators.corpo_json(obrigatorio=False))
    pedido_service.atualizar_status(pedido_id, status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200


def relatorio_vendas():
    return jsonify({"dados": pedido_service.relatorio_vendas(), "sucesso": True}), 200
