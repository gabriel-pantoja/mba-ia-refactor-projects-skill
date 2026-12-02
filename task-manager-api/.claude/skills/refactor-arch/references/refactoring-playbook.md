# Refactoring Playbook (Phase 3)

Concrete transformation patterns, one per anti-pattern from `anti-patterns-catalog.md`. Examples are Python/Flask + sqlite3; apply the same idea in other stacks. Always keep URLs, methods, and response shapes unless the pattern says otherwise.

Order of work: config → database/connection → models → controllers → routes → error handler → entry point. Validate after each step when possible.

---

## 1. SQL Injection → parameterized queries

Before:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```
After:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
```
Dynamic filters: build the SQL with fixed fragments and a params list.
```python
query, params = "SELECT * FROM produtos WHERE 1=1", []
if termo:
    query += " AND (nome LIKE ? OR descricao LIKE ?)"
    params += [f"%{termo}%"] * 2
if categoria:
    query += " AND categoria = ?"
    params.append(categoria)
cursor.execute(query, params)
```
Never interpolate table/column names from user input; whitelist them.

## 2. Hardcoded credentials → config module

Before:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
```
After (`src/config/settings.py`):
```python
import os

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    PORT = int(os.environ.get("PORT", "5000"))
    CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
    STATUS_PEDIDO = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
```
In production the secret must come from the environment (fail fast if missing when `DEBUG` is off). Document variables in the README / `.env.example`.

## 3. Sensitive data exposure → minimal responses

Before: `/health` returns `secret_key`, `debug`, `db_path`.
After:
```python
return jsonify({"status": "ok", "database": "connected"}), 200
```
For entities, use explicit serializers that omit sensitive fields (`senha`, tokens).
```python
def usuario_to_dict(row):
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
```
Behavior change: responses no longer include `senha`/`secret_key` — list it in the Phase 3 output.

## 4. Unprotected admin / destructive endpoints

- Arbitrary SQL endpoint (`/admin/query`): remove it. Behavior change to report.
- Destructive endpoints (`/admin/reset-db`): require admin auth (pattern 12) and enable only when `DEBUG`/dev flag is on.
```python
@admin_bp.route("/admin/reset-db", methods=["POST"])
@require_role("admin")
def reset_db():
    if not current_app.config["DEBUG"]:
        abort(404)
    ...
```

## 5. Plaintext passwords → hashing

```python
from werkzeug.security import generate_password_hash, check_password_hash

# create
senha_hash = generate_password_hash(senha)
cursor.execute("INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)", (nome, email, senha_hash, tipo))

# login
row = cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
if row and check_password_hash(row["senha"], senha):
    return usuario_to_dict(row)
```
Seed users must be inserted hashed. Existing plaintext rows need a one-time migration (hash on first successful login or a script).

## 6. God Class / God File → split by responsibility

Before: `app.py` registers routes, runs SQL (`/admin/*`), and boots the server.
After: move SQL to models, handlers to controllers, route table to `views/routes.py`, boot to `app.py`.

Procedure:
1. List every function/route and tag it routing / controller / business / data / config.
2. Create the target files from `mvc-guidelines.md`.
3. Move each function to its layer; leave imports pointing downward only.
4. Delete the original file contents once the new structure is validated.

## 7. Debug / insecure configuration

```python
app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
```
with `HOST` defaulting to `127.0.0.1` and `DEBUG` defaulting to off. Production: serve with gunicorn/waitress, not `app.run`. Restrict CORS origins via config when possible.

## 8. Missing authN/authZ → token + decorator

```python
# middlewares/auth.py
import functools
from flask import request, g, jsonify
from itsdangerous import URLSafeTimedSerializer

def require_role(*roles):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            token = request.headers.get("Authorization", "").removeprefix("Bearer ")
            user = verify_token(token)          # returns dict or None
            if not user:
                return jsonify({"erro": "Não autenticado"}), 401
            if roles and user["tipo"] not in roles:
                return jsonify({"erro": "Sem permissão"}), 403
            g.user = user
            return fn(*a, **kw)
        return wrapper
    return decorator
```
`/login` issues the token. Apply `@require_role("admin")` to write/admin routes. This is a behavior change (clients must send the token): report it, and keep read-only public routes open if the original contract required it.

## 9. Business logic in Controller/Model → service layer

Before (model): `criar_pedido` validates stock, computes total, inserts, decrements stock; `relatorio_vendas` holds discount tiers.
After:
```python
# services/pedido_service.py
def criar_pedido(conn, usuario_id, itens):
    produtos = produto_model.buscar_por_ids(conn, [i["produto_id"] for i in itens])
    total = 0
    for item in itens:
        p = produtos.get(item["produto_id"])
        if p is None:
            raise NotFoundError(f"Produto {item['produto_id']} não encontrado")
        if p["estoque"] < item["quantidade"]:
            raise ValidationError(f"Estoque insuficiente para {p['nome']}")
        total += p["preco"] * item["quantidade"]
    return pedido_model.inserir_com_itens(conn, usuario_id, itens, total)
```
Models only persist; controllers only call the service and map errors. Rule constants (discount tiers) go to config:
```python
DESCONTO_FAIXAS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))
```
Notifications (email/SMS/push) go to a `notification_service` that logs (or integrates); do not leave `print` placeholders in controllers.

## 10. Global mutable state → per-request connection

Before:
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect(db_path, check_same_thread=False)
    return db_connection
```
After:
```python
from flask import g, current_app
import sqlite3

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db(app):
    app.teardown_appcontext(close_db)
```
Schema creation and seeding move to `init_schema()` called once from the entry point, not from `get_db()`.

## 11. Tight coupling / no DI

Controllers must not import the DB module. Inject collaborators through function parameters or construct them in the composition root.
```python
# controllers/produto_controller.py
def make_produto_controller(produto_service):
    def listar():
        return jsonify({"dados": produto_service.listar(), "sucesso": True}), 200
    return {"listar": listar}
```
For small Flask apps, a pragmatic form is acceptable: controllers call a service/model module whose functions receive `conn` (obtained via `get_db()` in the controller/service entry only), keeping models free of global lookups.

## 12. Non-atomic operations → transactions

```python
def inserir_com_itens(conn, usuario_id, itens, total):
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)", (usuario_id, total))
        pedido_id = cur.lastrowid
        for i in itens:
            cur.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (i["quantidade"], i["produto_id"], i["quantidade"]),
            )
            if cur.rowcount == 0:
                raise ValidationError("Estoque insuficiente")
            cur.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                "SELECT ?, id, ?, preco FROM produtos WHERE id = ?",
                (pedido_id, i["quantidade"], i["produto_id"]),
            )
        conn.commit()
        return pedido_id
    except Exception:
        conn.rollback()
        raise
```
The conditional `UPDATE ... WHERE estoque >= ?` removes the check-then-act race. Cancelling an order must restore stock inside a transaction, and status transitions must be validated.

## 13. N+1 queries → JOIN / batch

Before: loop over pedidos, query itens per pedido, query produto per item.
After:
```python
rows = conn.execute("""
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id
""", (usuario_id, usuario_id)).fetchall()

pedidos = {}
for r in rows:
    ped = pedidos.setdefault(r["id"], {
        "id": r["id"], "usuario_id": r["usuario_id"], "status": r["status"],
        "total": r["total"], "criado_em": r["criado_em"], "itens": []})
    if r["produto_id"] is not None:
        ped["itens"].append({
            "produto_id": r["produto_id"], "produto_nome": r["produto_nome"] or "Desconhecido",
            "quantidade": r["quantidade"], "preco_unitario": r["preco_unitario"]})
return list(pedidos.values())
```
One function serves both "all orders" and "orders by user" (also removes duplication).

## 14. Code duplication → shared helpers

- Row→dict mapping: one `produto_to_dict(row)` / `dict(row)` per entity.
- Validation: one `validar_produto(dados, parcial=False)` used by create and update.
- Repeated try/except: removed by the central error handler (pattern 16).

## 15. Missing input validation → validators

```python
def validar_produto(dados):
    if not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    for campo in ("nome", "preco", "estoque"):
        if campo not in dados:
            raise ValidationError(f"{campo.capitalize()} é obrigatório")
    if not isinstance(dados["preco"], (int, float)) or dados["preco"] < 0:
        raise ValidationError("Preço inválido")
    if not isinstance(dados["estoque"], int) or dados["estoque"] < 0:
        raise ValidationError("Estoque inválido")
    if not 2 <= len(dados["nome"]) <= 200:
        raise ValidationError("Nome deve ter entre 2 e 200 caracteres")
    if dados.get("categoria", "geral") not in settings.CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida")
```
Also validate: existence of referenced ids (usuario, produto, pedido), positive quantities, email format/uniqueness, safe `float()` parsing of query params, `None` JSON bodies (`request.get_json(silent=True) or {}`).

## 16. Leaky / repeated error handling → central handler

```python
# middlewares/error_handler.py
import logging
from flask import jsonify

logger = logging.getLogger(__name__)

class AppError(Exception):
    status_code = 500
class ValidationError(AppError):
    status_code = 400
class NotFoundError(AppError):
    status_code = 404

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return jsonify({"erro": str(e), "sucesso": False}), e.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        logger.exception("Unhandled error")
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500
```
Controllers drop their `try/except`; they raise `AppError` subclasses.

## 17. Weak schema → constraints and indexes

```sql
CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  senha TEXT NOT NULL,
  tipo TEXT NOT NULL DEFAULT 'cliente',
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS itens_pedido (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  pedido_id INTEGER NOT NULL REFERENCES pedidos(id),
  produto_id INTEGER NOT NULL REFERENCES produtos(id),
  quantidade INTEGER NOT NULL CHECK (quantidade > 0),
  preco_unitario REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_itens_pedido_pedido ON itens_pedido(pedido_id);
CREATE INDEX IF NOT EXISTS idx_pedidos_usuario ON pedidos(usuario_id);
```
`CREATE TABLE IF NOT EXISTS` does not alter an existing DB file: delete/migrate the local dev DB or add a migration step, and say so.

## 18. Deprecated APIs → current equivalents

| Deprecated | Replacement |
|------------|-------------|
| `@app.before_first_request` | initialize in app factory / `with app.app_context()` at startup |
| `app.json_encoder` / `flask.json.JSONEncoder` | `app.json` provider (`DefaultJSONProvider`) |
| `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| `pkg_resources` | `importlib.metadata` |
| Express `bodyParser.json()` | `express.json()` |
| Node `new Buffer(x)` | `Buffer.from(x)` |

## 19. print() → logging

```python
import logging
logger = logging.getLogger(__name__)
logger.info("Produto criado id=%s", produto_id)
```
Configure level/format once in the entry point. Do not log passwords or full emails.

## 20. Magic numbers/strings → constants/config

Move literals (discount tiers, name length limits, categories, statuses, ports, version) to `config/settings.py` or module-level named constants/enums, and reference them by name.

## 21. Poor naming and dead code

- Rename shadowing params (`id` → `produto_id`), `cursor2/cursor3` → `itens_cursor` (or remove via JOIN).
- Pick one naming convention and language for functions (e.g. `listar_`, `buscar_`, `criar_`).
- Delete unused imports/functions; standardize routing on Blueprints.

## 22. Side effects that are only printed

Implement the effect or isolate it behind a service: e.g. cancelling an order calls `pedido_service.cancelar(pedido_id)` which, in one transaction, sets the status and restores the stock of each item.

---

## Entry point (composition root)

```python
# src/app.py
from flask import Flask
from flask_cors import CORS
from src.config.settings import Settings
from src.models.database import init_db, init_schema
from src.views.routes import register_routes
from src.middlewares.error_handler import register_error_handlers

def create_app():
    app = Flask(__name__)
    app.config.from_object(Settings)
    CORS(app)
    init_db(app)
    register_error_handlers(app)
    register_routes(app)
    with app.app_context():
        init_schema()
    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
```

## Validation recipe (after refactoring)

1. Boot: start the app, confirm no traceback and the port responds.
2. Smoke-test every original endpoint (same method/URL) and compare status codes and JSON keys with the Phase 3 baseline.
3. Exercise the fixed behaviors: SQL injection payload on login returns 401/400, invalid payloads return 400 (not 500), creating then cancelling an order restores stock.
4. Re-run the catalog against the new code; only print `Zero anti-patterns remaining` if the re-scan is clean, otherwise list what remains.
