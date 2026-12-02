"""Validação e normalização de entrada HTTP."""
import re

from flask import request

from src.config.settings import (
    CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN, STATUS_PEDIDO,
)
from src.errors import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _eh_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _eh_inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def corpo_json(obrigatorio=True):
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict) or (obrigatorio and not dados):
        raise ValidationError("Dados inválidos")
    return dados


def validar_produto(dados):
    if "nome" not in dados:
        raise ValidationError("Nome é obrigatório")
    if "preco" not in dados:
        raise ValidationError("Preço é obrigatório")
    if "estoque" not in dados:
        raise ValidationError("Estoque é obrigatório")

    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    descricao = dados.get("descricao", "")
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str) or not isinstance(descricao, str) or not isinstance(categoria, str):
        raise ValidationError("Nome, descrição e categoria devem ser texto")
    if not _eh_numero(preco):
        raise ValidationError("Preço deve ser numérico")
    if not _eh_inteiro(estoque):
        raise ValidationError("Estoque deve ser um inteiro")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(list(CATEGORIAS_VALIDAS)))
    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def validar_usuario(dados):
    nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not all(isinstance(v, str) for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha devem ser texto")
    if not _EMAIL_RE.match(email):
        raise ValidationError("Email inválido")
    return nome, email, senha


def validar_pedido(dados):
    usuario_id, itens = dados.get("usuario_id"), dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not _eh_inteiro(usuario_id):
        raise ValidationError("Usuario ID inválido")
    if not itens or not isinstance(itens, list):
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    for item in itens:
        if (not isinstance(item, dict) or not _eh_inteiro(item.get("produto_id"))
                or not _eh_inteiro(item.get("quantidade")) or item["quantidade"] <= 0):
            raise ValidationError("Cada item requer produto_id e quantidade inteira positiva")
    return usuario_id, itens


def validar_status(dados):
    status = dados.get("status", "")
    if status not in STATUS_PEDIDO:
        raise ValidationError("Status inválido")
    return status


def parse_preco(valor, campo):
    if valor in (None, ""):
        return None
    try:
        return float(valor)
    except ValueError:
        raise ValidationError(f"{campo} inválido")
