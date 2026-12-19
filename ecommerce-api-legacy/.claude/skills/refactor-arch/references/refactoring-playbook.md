# Refactoring Playbook (Phase 3)

Concrete transformation patterns, one per anti-pattern from `anti-patterns-catalog.md`. Every pattern shows **Before** and **After** code. Examples are Python/Flask (sqlite3 or SQLAlchemy); apply the same idea in other stacks. Always keep URLs, methods, and response shapes unless the pattern says otherwise.

**A pattern is applied in full, not in part.** When a finding's Recommendation has several clauses (e.g. "add auth *and* require admin for destructive operations *and* for role changes"), each clause is a separate deliverable. See "Applying a CRITICAL Recommendation" in SKILL.md Phase 3.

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

## 2. Hardcoded credentials → config module with required secrets

Three rules, applied to every secret the Phase 2 findings name (signing keys, admin tokens, gateway keys, DB passwords, SMTP passwords, seed passwords):

1. **No literal default for a secret.** Never `os.environ.get("X", "<literal>")` or `process.env.X || '<literal>'`. A default that works in production is a hardcoded credential, even if it is named "dev-only".
2. **Required secret missing or placeholder → the app refuses to boot.** A secret is required when the finding's Recommendation says the app must fail on boot, or when the app cannot work safely without it. The process must exit with an error that names the variable. Returning 503 later, or logging a warning, does not satisfy this rule. The only exception is an explicit development flag (e.g. `DEBUG=1`), and then the value is random per process, never fixed.
3. **Optional features are disabled explicitly.** If a secret is not required to boot, the feature that needs it must say so clearly (e.g. 503 with a message), and the change is listed under `## Behavior changes`.

Before:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
```
After (`src/config/settings.py`):
```python
import os
import secrets

PLACEHOLDERS = {"", "change-me", "dev-only-change-me"}

def required_secret(name: str, debug: bool) -> str:
    value = os.environ.get(name, "").strip()
    if value and value not in PLACEHOLDERS:
        return value
    if debug:
        # Development only: random per process, never a fixed value.
        return secrets.token_urlsafe(32)
    raise RuntimeError(f"{name} is required. Set it in the environment (see .env.example).")

class Settings:
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    SECRET_KEY = required_secret("SECRET_KEY", DEBUG)
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    PORT = int(os.environ.get("PORT", "5000"))
    CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
    STATUS_PEDIDO = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
```
Importing `Settings` is what runs the check, so `python -m src.app` fails before the server starts.

After (Node, `src/config/settings.js`):
```js
const crypto = require('crypto');

const PLACEHOLDERS = new Set(['', 'change-me', 'dev-only-change-me']);
const devMode = process.env.DEBUG === '1'; // use the project's own dev flag name

function requiredSecret(name) {
    const value = (process.env[name] || '').trim();
    if (value && !PLACEHOLDERS.has(value)) return value;
    if (devMode) return crypto.randomBytes(32).toString('hex'); // development only
    throw new Error(`${name} is required. Set it in the environment (see .env.example).`);
}

const settings = {
    adminToken: requiredSecret('ADMIN_TOKEN'),
    paymentGatewayKey: requiredSecret('PAYMENT_GATEWAY_KEY'),
    // ...
};
```

Document every variable in the README and `.env.example`, and mark each one as required or optional.

## 2b. Seed passwords → random, hashed, never literal

A seed that creates accounts must not contain a readable password, and must not use a fixed fallback such as `admin123`, `123456`, `123` or `senha123`. Use the same rules as above:

- Take the password from its env var if set (`SEED_ADMIN_PASSWORD`, `SEED_USER_PASSWORD`).
- Otherwise generate a random one at seed time with a CSPRNG (`secrets.token_urlsafe(16)` in Python, `crypto.randomBytes(16)` in Node).
- Store only the hash, using the project's password hasher (the same one used at login).
- Show a generated password once, through the logger, and never write it to the repository, the README or `.env.example`.
- If the seed is destructive (it deletes data), it must also refuse to run outside development, unless an explicit `--force` flag is passed.

Before:
```python
("Admin", "admin@loja.com", "admin123", TIPO_ADMIN),
```
After:
```python
admin_pwd = os.environ.get("SEED_ADMIN_PASSWORD") or secrets.token_urlsafe(16)
if not os.environ.get("SEED_ADMIN_PASSWORD"):
    logger.warning("Generated seed admin password (shown once): %s", admin_pwd)
("Admin", "admin@loja.com", hash_password(admin_pwd), TIPO_ADMIN),
```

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

## 4. Unprotected admin / destructive endpoints → authorization by role or owner

Authentication ("who are you?", pattern 8) is **not** authorization ("may you do this?"). If sign-up is open (`POST /users`), a decorator that only checks "has a valid token" gives every anonymous visitor the same power in two requests. Every destructive operation (DELETE, reset, bulk update, role/privilege change) needs an explicit rule, chosen from the table:

| Resource | Rule | Decorator / check |
|----------|------|-------------------|
| Arbitrary SQL / exec endpoint | remove it | n/a (report as behavior change) |
| System-wide or shared data (categories, users, reset-db, any DELETE the report marks "admin") | **role** | `require_admin` on the route |
| Data that belongs to a user (their tasks, orders, profile) | **owner or admin** | ownership check in the service |

Before (login only; any self-registered account can delete anything):
```python
task_bp.add_url_rule('/tasks/<int:task_id>', 'delete_task',
                     require_auth(task_controller.delete_task), methods=['DELETE'])
category_bp.add_url_rule('/categories/<int:cat_id>', 'delete_category',
                         require_auth(category_controller.delete_category), methods=['DELETE'])
```
After, by role (route level, controller untouched):
```python
# middlewares/auth.py
def require_admin(view):
    @wraps(view)
    @require_auth
    def wrapper(*args, **kwargs):
        if not g.current_user.is_admin():
            raise ForbiddenError('Apenas administradores podem realizar esta ação')   # 403
        return view(*args, **kwargs)
    return wrapper

# views/routes.py
task_bp.add_url_rule('/tasks/<int:task_id>', 'delete_task',
                     require_admin(task_controller.delete_task), methods=['DELETE'])
category_bp.add_url_rule('/categories/<int:cat_id>', 'delete_category',
                         require_admin(category_controller.delete_category), methods=['DELETE'])
```
After, by owner or admin (resource-level; the rule lives in the service, which receives the actor):
```python
# controllers/task_controller.py
def delete_task(task_id):
    task_service.delete_task(task_id, actor=g.current_user)     # route wrapped with require_auth
    return jsonify({'message': 'Task deletada com sucesso'}), 200

# services/task_service.py
def delete_task(task_id, actor):
    task = get_task(task_id)                                    # 404 if missing
    if not (actor.is_admin() or task.user_id == actor.id):      # unowned tasks: admin only
        raise ForbiddenError('Você só pode remover suas próprias tasks')
    with transaction('Erro ao deletar'):
        task_repository.delete(task)
```
Privilege fields follow the same rule: only an admin may set `role`/`active`, including at self-registration.
```python
if role != 'user' and not (actor and actor.is_admin()):
    raise ForbiddenError('Apenas administradores podem atribuir papéis')
```
Rules:
- Pick the strictest rule the audit Recommendation states. If it says "require admin", use `require_admin`; use owner-or-admin only when the user asks for it.
- Owner checks are only sound if the owner field cannot be rewritten by a weaker route. If `PUT /tasks/<id>` can change `user_id` without auth/ownership, anyone can take ownership and then delete. Protect the ownership-changing routes too, or use the role rule.
- `DEBUG`-only endpoints (`/admin/reset-db`) additionally return 404 when `DEBUG` is off.
- Verify with three callers per destructive route: anonymous → 401, authenticated non-admin (a freshly self-registered account) → 403, admin → 2xx. Never mark it done from reading the decorator.
- Behavior change to report: clients that were allowed to delete now get 401/403.

## 5. Plaintext / weak password hashing → salted hashing + real minimum length

Before:
```python
senha = hashlib.md5(senha.encode()).hexdigest()          # or stored as plaintext
if len(senha) < 4: ...                                   # magic number, too short
```
After:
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
Move the minimum length to config (`MIN_PASSWORD_LENGTH = 8`) and use it in both the validator and its error message. If the audit says "raise the minimum length", the number must actually change. Seed users must be inserted hashed, with passwords that satisfy the new minimum (update the README credentials). Existing plaintext rows need a one-time migration (hash on first successful login or a script).

## 6. God Class / God File → split by responsibility

Before (`app.py`, one file does everything):
```python
@app.route("/admin/reset-db", methods=["POST"])
def reset_db():
    conn = sqlite3.connect("loja.db")
    conn.execute("DELETE FROM pedidos")
    ...
if __name__ == "__main__":
    app.run(debug=True)
```
After (one responsibility per file):
```python
# models/pedido_model.py        -> def delete_all(conn): conn.execute("DELETE FROM pedidos")
# controllers/admin_controller.py -> def reset_db(): pedido_model.delete_all(get_db()); return jsonify(...), 200
# views/routes.py               -> admin_bp.add_url_rule("/admin/reset-db", "reset_db", require_admin(reset_db), methods=["POST"])
# app.py                        -> create_app() wires config, db, errors, routes
```

Procedure:
1. List every function/route and tag it routing / controller / business / data / config.
2. Create the target files from `mvc-guidelines.md`.
3. Move each function to its layer; leave imports pointing downward only.
4. Delete the original file contents once the new structure is validated.

## 7. Debug / insecure configuration

Before:
```python
app.run(debug=True, host="0.0.0.0")
CORS(app)
```
After:
```python
app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
```
with `HOST` defaulting to `127.0.0.1` and `DEBUG` defaulting to off. Production: serve with gunicorn/waitress, not `app.run`. Restrict CORS: read the allowed origins from config (`CORS_ORIGINS`, comma-separated) and default to an empty list or explicit origins, **never `*`**. Document the variable in the README / `.env.example`; with it unset, cross-origin requests must be refused.

## 8. Missing authN/authZ → token + decorator

Before:
```python
@app.route("/login", methods=["POST"])
def login():
    ...
    return jsonify({"token": "fake-jwt-token-" + str(user.id)})   # nothing verifies it
```
After:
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
`/login` issues a signed, expiring token (`URLSafeTimedSerializer(SECRET_KEY).dumps({"uid": user.id})`); the decorator loads the user from the database on each request, so deactivated users lose access. Apply `require_role("admin")` to destructive and admin routes (pattern 4 decides role vs owner per route). A decorator that only checks "logged in" is not enough for those routes. This is a behavior change (clients must send the token): report it, and keep read-only public routes open if the original contract required it.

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

Before:
```python
# controllers/produto_controller.py
from database import get_db
def listar():
    rows = get_db().execute("SELECT * FROM produtos").fetchall()
    return jsonify([dict(r) for r in rows])
```
After: controllers must not import the DB module. Inject collaborators through function parameters or construct them in the composition root.
```python
# controllers/produto_controller.py
def make_produto_controller(produto_service):
    def listar():
        return jsonify({"dados": produto_service.listar(), "sucesso": True}), 200
    return {"listar": listar}
```
For small Flask apps, a pragmatic form is acceptable: controllers call a service/model module whose functions receive `conn` (obtained via `get_db()` in the controller/service entry only), keeping models free of global lookups.

## 12. Non-atomic operations → transactions

Before (each statement commits on its own; a failure leaves a half-created order, and check-then-act races on stock):
```python
if produto["estoque"] >= qtd:
    cursor.execute("INSERT INTO pedidos ...")
    conn.commit()
    cursor.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (qtd, pid))
    conn.commit()
```
After:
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

Before (the same overdue rule and serialization pasted in six handlers):
```python
for t in tasks:
    overdue = bool(t.due_date and t.status not in ("done", "cancelled") and t.due_date < datetime.utcnow())
    out.append({"id": t.id, "title": t.title, "status": t.status, "overdue": overdue})
```
After (one rule, one serializer, reused everywhere):
```python
# models/task.py
def is_overdue(self, now=None):
    if not self.due_date or self.status in CLOSED_STATUSES:
        return False
    return self.due_date < (now or utcnow())

# controllers/serializers.py
def task_brief(task, now=None):
    return {"id": task.id, "title": task.title, "status": task.status, "overdue": task.is_overdue(now)}
```
- Row→dict mapping: one serializer per response shape; prefer deleting the unused duplicate over keeping both.
- Validation: one `validar_produto(dados, parcial=False)` used by create and update.
- Repeated try/except: removed by the central error handler (pattern 16).

## 15. Missing input validation → validators

Before:
```python
data = request.get_json()
if len(data["title"]) < 3: ...          # TypeError on non-string, 500 on None body
priority = int(request.args["priority"]) # ValueError -> 500
```
After:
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

Before (repeated in every handler):
```python
try:
    db.session.commit()
    return jsonify(obj.to_dict()), 201
except:
    db.session.rollback()
    return jsonify({"error": "Erro interno"}), 500
```
After:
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

Before:
```python
user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
status = db.Column(db.String(50), default="pending")
```
After (SQLAlchemy):
```python
__table_args__ = (db.CheckConstraint("status IN ('pending','in_progress','done','cancelled')", name="ck_tasks_status"),)
user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), index=True)
status = db.Column(db.String(50), default="pending", index=True)
# and PRAGMA foreign_keys=ON on every SQLite connection
```
After (raw SQL):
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

Before / After:
```python
task = Task.query.get(task_id)        →  task = db.session.get(Task, task_id)
created_at = datetime.utcnow()        →  created_at = datetime.now(timezone.utc)
```
| Deprecated | Replacement |
|------------|-------------|
| `@app.before_first_request` | initialize in app factory / `with app.app_context()` at startup |
| `app.json_encoder` / `flask.json.JSONEncoder` | `app.json` provider (`DefaultJSONProvider`) |
| `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| `pkg_resources` | `importlib.metadata` |
| Express `bodyParser.json()` | `express.json()` |
| Node `new Buffer(x)` | `Buffer.from(x)` |

## 19. print() → logging

Before: `print("Enviando email para", user.email)`
After:
```python
import logging
logger = logging.getLogger(__name__)
logger.info("Produto criado id=%s", produto_id)
```
Configure level/format once in the entry point. Do not log passwords or full emails.

## 20. Magic numbers/strings → constants/config

Before:
```python
if len(title) < 3 or len(title) > 200: ...
if status not in ["pending", "in_progress", "done", "cancelled"]: ...
```
After:
```python
# config/constants.py
TASK_STATUSES = ("pending", "in_progress", "done", "cancelled")
MIN_TITLE_LENGTH, MAX_TITLE_LENGTH = 3, 200

if not MIN_TITLE_LENGTH <= len(title) <= MAX_TITLE_LENGTH: ...
if status not in TASK_STATUSES: ...
```
Move every literal (discount tiers, limits, roles, categories, statuses, ports, version) to `config/` and reference it by name, including in error messages.

## 21. Poor naming and dead code

Before: `def get(id): c2 = conn.cursor(); for p in rows: ...`
After: `def buscar_produto(produto_id): itens_cursor = ...`

- Rename shadowing params (`id` → `produto_id`), `cursor2/cursor3` → `itens_cursor` (or remove via JOIN).
- Pick one naming convention and language for functions (e.g. `listar_`, `buscar_`, `criar_`).
- Delete unused imports/functions; standardize routing on Blueprints.

## 22. Side effects that are only printed

Before: `print("ENVIANDO EMAIL: pedido cancelado")` inside a controller, or a service nobody calls.
After: implement the effect or isolate it behind a service: e.g. cancelling an order calls `pedido_service.cancelar(pedido_id)` which, in one transaction, sets the status and restores the stock of each item.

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
    CORS(app, origins=app.config["CORS_ORIGINS"])  # default: empty list, never "*"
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
3. Exercise the fixed behaviors (authorization: for each protected route call it anonymous, as a freshly self-registered non-admin, and as admin: expect 401 / 403 / 2xx): SQL injection payload on login returns 401/400, invalid payloads return 400 (not 500), creating then cancelling an order restores stock.
4. Re-run the catalog against the new code; only print `Zero anti-patterns remaining` if the re-scan is clean, otherwise list what remains.
