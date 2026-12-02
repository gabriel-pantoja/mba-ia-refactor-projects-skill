from flask import jsonify, request

from src.controllers import validators
from src.services import produto_service


def listar():
    return jsonify({"dados": produto_service.listar(), "sucesso": True}), 200


def buscar(produto_id):
    return jsonify({"dados": produto_service.buscar(produto_id), "sucesso": True}), 200


def pesquisar():
    resultados = produto_service.pesquisar(
        request.args.get("q", ""),
        request.args.get("categoria"),
        validators.parse_preco(request.args.get("preco_min"), "preco_min"),
        validators.parse_preco(request.args.get("preco_max"), "preco_max"),
    )
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar():
    dados = validators.validar_produto(validators.corpo_json())
    produto_id = produto_service.criar(dados)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar(produto_id):
    produto_service.buscar(produto_id)
    dados = validators.validar_produto(validators.corpo_json())
    produto_service.atualizar(produto_id, dados)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def remover(produto_id):
    produto_service.remover(produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
