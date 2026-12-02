from flask import g, jsonify

from src.config.settings import TIPO_ADMIN
from src.controllers import validators
from src.errors import ForbiddenError
from src.services import auth_service, usuario_service


def listar():
    return jsonify({"dados": usuario_service.listar(), "sucesso": True}), 200


def buscar(usuario_id):
    if g.user["tipo"] != TIPO_ADMIN and g.user["id"] != usuario_id:
        raise ForbiddenError("Sem permissão")
    return jsonify({"dados": usuario_service.buscar(usuario_id), "sucesso": True}), 200


def criar():
    nome, email, senha = validators.validar_usuario(validators.corpo_json())
    usuario_id = usuario_service.criar(nome, email, senha)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    dados = validators.corpo_json(obrigatorio=False)
    usuario, token = auth_service.login(dados.get("email", ""), dados.get("senha", ""))
    return jsonify({"dados": usuario, "token": token, "sucesso": True, "mensagem": "Login OK"}), 200
