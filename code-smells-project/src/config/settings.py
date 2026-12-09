"""Configuração centralizada. Segredos e flags vêm do ambiente."""
import os
import secrets

# Constantes de domínio
TIPO_CLIENTE = "cliente"
TIPO_ADMIN = "admin"

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"

STATUS_PENDENTE = "pendente"
STATUS_CANCELADO = "cancelado"
STATUS_APROVADO = "aprovado"
STATUS_PEDIDO = (STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO)

NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200

# (faturamento mínimo exclusivo, percentual de desconto) em ordem decrescente
DESCONTO_FAIXAS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))

VERSAO_API = "1.0.0"
TOKEN_MAX_AGE_SECONDS = 8 * 3600


class Settings:
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    # Sem SECRET_KEY no ambiente, gera uma chave efêmera (tokens expiram ao reiniciar).
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    # Lista de origens separadas por vírgula; vazio = nenhuma origem cruzada permitida.
    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
    # Senhas dos usuários de exemplo (apenas dados iniciais de desenvolvimento).
    SEED_ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD", "admin123")
    SEED_USER_PASSWORD = os.environ.get("SEED_USER_PASSWORD", "123456")
