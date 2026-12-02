from flask import current_app, jsonify

from src.config.settings import VERSAO_API
from src.errors import NotFoundError
from src.services import admin_service


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": VERSAO_API,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health():
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": admin_service.status_saude(),
        "versao": VERSAO_API,
    }), 200


def resetar_banco():
    if not current_app.config["DEBUG"]:
        raise NotFoundError("Recurso não encontrado")
    admin_service.resetar_banco()
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
