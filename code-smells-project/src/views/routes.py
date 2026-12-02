"""Tabela de rotas: URL + método -> controller (com middleware de auth por rota)."""
from flask import Blueprint

from src.config.settings import TIPO_ADMIN
from src.controllers import pedido_controller, produto_controller, sistema_controller, usuario_controller
from src.middlewares.auth import require_role

admin_only = require_role(TIPO_ADMIN)
autenticado = require_role()

produtos_bp = Blueprint("produtos", __name__)
produtos_bp.add_url_rule("/produtos", "listar", produto_controller.listar, methods=["GET"])
produtos_bp.add_url_rule("/produtos/busca", "pesquisar", produto_controller.pesquisar, methods=["GET"])
produtos_bp.add_url_rule("/produtos/<int:produto_id>", "buscar", produto_controller.buscar, methods=["GET"])
produtos_bp.add_url_rule("/produtos", "criar", admin_only(produto_controller.criar), methods=["POST"])
produtos_bp.add_url_rule("/produtos/<int:produto_id>", "atualizar", admin_only(produto_controller.atualizar), methods=["PUT"])
produtos_bp.add_url_rule("/produtos/<int:produto_id>", "remover", admin_only(produto_controller.remover), methods=["DELETE"])

usuarios_bp = Blueprint("usuarios", __name__)
usuarios_bp.add_url_rule("/usuarios", "listar", admin_only(usuario_controller.listar), methods=["GET"])
usuarios_bp.add_url_rule("/usuarios/<int:usuario_id>", "buscar", autenticado(usuario_controller.buscar), methods=["GET"])
usuarios_bp.add_url_rule("/usuarios", "criar", usuario_controller.criar, methods=["POST"])
usuarios_bp.add_url_rule("/login", "login", usuario_controller.login, methods=["POST"])

pedidos_bp = Blueprint("pedidos", __name__)
pedidos_bp.add_url_rule("/pedidos", "criar", autenticado(pedido_controller.criar), methods=["POST"])
pedidos_bp.add_url_rule("/pedidos", "listar_todos", admin_only(pedido_controller.listar_todos), methods=["GET"])
pedidos_bp.add_url_rule("/pedidos/usuario/<int:usuario_id>", "listar_por_usuario", autenticado(pedido_controller.listar_por_usuario), methods=["GET"])
pedidos_bp.add_url_rule("/pedidos/<int:pedido_id>/status", "atualizar_status", admin_only(pedido_controller.atualizar_status), methods=["PUT"])
pedidos_bp.add_url_rule("/relatorios/vendas", "relatorio_vendas", admin_only(pedido_controller.relatorio_vendas), methods=["GET"])

sistema_bp = Blueprint("sistema", __name__)
sistema_bp.add_url_rule("/", "index", sistema_controller.index, methods=["GET"])
sistema_bp.add_url_rule("/health", "health", sistema_controller.health, methods=["GET"])
sistema_bp.add_url_rule("/admin/reset-db", "resetar_banco", admin_only(sistema_controller.resetar_banco), methods=["POST"])


def register_routes(app):
    for bp in (produtos_bp, usuarios_bp, pedidos_bp, sistema_bp):
        app.register_blueprint(bp)
