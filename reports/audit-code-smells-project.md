================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   29 analyzed | ~977 lines of code

## Summary
CRITICAL: 1 | HIGH: 6 | MEDIUM: 6 | LOW: 2

## Findings

### [CRITICAL] Hardcoded credentials/secrets
File: src/config/settings.py:37-38; src/models/seed.py:27-29; README.md:23
Description: Seed passwords fall back to literal values: `SEED_ADMIN_PASSWORD` defaults to "admin123" and `SEED_USER_PASSWORD` to "123456" (settings.py:37-38). `seed_if_empty` uses them to create admin@loja.com, joao@email.com and maria@email.com (seed.py:27-29) on the first boot of any empty database. README.md:23 documents both defaults as development values.
Impact: Any deployment that does not set these variables gets an admin account with a publicly known password. For example, `POST /login {"email":"admin@loja.com","senha":"admin123"}` returns a valid admin token that unlocks every write route and `GET /pedidos`.
Recommendation: Remove the literal defaults. Require both variables from the environment and refuse to start when they are missing or set to a known placeholder, or generate random seed passwords and store only their hashes. Mark them as required in the README and in `.env.example`.

### [HIGH] Debug enabled / insecure configuration
File: src/config/settings.py:28-29; src/app.py:33; src/controllers/sistema_controller.py:33-34
Description: `DEBUG` comes from `FLASK_DEBUG` and is passed straight to `application.run(..., debug=Settings.DEBUG)`, which enables the Werkzeug interactive debugger. `HOST` is also read from the environment (settings.py:29). `resetar_banco` is guarded only by the DEBUG flag (sistema_controller.py:33-34), so turning debug on also unlocks the database wipe endpoint.
Impact: With `FLASK_DEBUG=1` and `HOST=0.0.0.0`, the Werkzeug debugger console is reachable from the network, and its PIN is the only barrier against remote code execution. Any admin can then wipe the database through `POST /admin/reset-db`.
Recommendation: Keep debug off by default and never expose the debugger on a non-local host. Gate the reset endpoint behind its own explicit flag, separate from debug, and keep it out of production.

### [HIGH] Tight coupling / no dependency injection
File: src/services/pedido_service.py:12,32,36,40,55; src/services/produto_service.py:12,16,23,28,37,44; src/services/usuario_service.py:15,19,27; src/services/auth_service.py:15,32; src/services/admin_service.py:10,15; src/controllers/pedido_controller.py:10; src/controllers/usuario_controller.py:14
Description: Services call `get_db()` (which reads Flask's request-scoped `g`) or `current_app` directly in every operation instead of receiving a connection or repository. Controllers read `g.user` to authorize requests.
Impact: Services cannot be unit-tested without a Flask app context and a SQLite file. Swapping the database or stubbing a model means touching every function.
Recommendation: Pass the connection or repository into the services from the composition root (the app factory). Pass the authenticated user from the middleware into the controller as an argument instead of reading `g` inside controllers.

### [HIGH] Business logic in Model
File: src/models/pedido_model.py:58-63, 80-87
Description: `inserir_com_itens` decrements stock per item and raises `ValidationError` (an HTTP-mapped domain error) when stock is insufficient (lines 58-63). `atualizar_status` restores stock when `devolver_estoque` is true (lines 80-87). Both are stock rules that belong in the service layer.
Impact: The stock rules cannot be reused or tested without a database, and the persistence layer produces an HTTP-level error. Changing a rule means changing persistence code.
Recommendation: Leave only SQL in the model. Move the decisions (is there enough stock, is stock returned) into `pedido_service`, and let the model run only the conditional UPDATEs it is given.

### [HIGH] Missing state-transition rules (stock inflation on repeated cancellation)
File: src/services/pedido_service.py:39-51; src/controllers/validators.py:86-90; src/config/settings.py:15
Description: `atualizar_status` accepts any value in `STATUS_PEDIDO`, including moving a cancelled order back to `pendente`. Stock is returned whenever the new status is `cancelado` and the previous one is not (line 45). So cancelado -> pendente -> cancelado returns the stock twice. A delivered order (`entregue`) can also be cancelled, which returns stock that was already shipped.
Impact: Each cancel/revert cycle adds the order's quantities back to `produtos.estoque`. For an order of 2 units, the stock ends up 2 units higher than the sales justify, and repeating the cycle adds more. Admin error or misuse corrupts inventory.
Recommendation: Define an explicit transition map (for example pendente -> aprovado or cancelado, aprovado -> enviado or cancelado, enviado -> entregue, with cancelado terminal) and reject any other transition with 400. Enforce it in the service, not in the validator.

### [HIGH] Non-atomic operations
File: src/services/pedido_service.py:41-46, 16-26; src/models/pedido_model.py:64-68; src/models/seed.py:21-32
Description: (a) `atualizar_status` reads the current status (line 41) and writes it later (line 46) with no transaction and no conditional update. Two concurrent cancellations can both see a non-cancelled status and both return stock. (b) `criar` reads prices and stock (lines 16-24) outside the transaction that inserts the order. The total is computed from those prices, while each item row copies `preco` from `produtos` again at insert time (pedido_model.py:64-68), so a price change in between makes `pedido.total` disagree with the item prices. (c) `seed_if_empty` checks only for products (seed.py:22) and commits every row separately (seed.py:24-32). A crash mid-seed leaves products without users, and the next boot skips the seed.
Impact: Stock can be returned twice under concurrency, totals can disagree with item prices, and a partially seeded database is never repaired.
Recommendation: Change the status with a conditional `UPDATE pedidos SET status = ? WHERE id = ? AND status = ?` inside one transaction, and check the rowcount. Compute the total from the same prices that are written to the items. Seed inside one transaction and check for users as well as products.

### [HIGH] Side effects with no implementation
File: src/services/notification_service.py:7-12
Description: `pedido_criado` logs "Notificação (email/SMS/push) enfileirada" (line 8), but nothing is queued. `pedido_aprovado` logs "preparar envio" (line 12) and does nothing else. Nothing is sent or enqueued.
Impact: Customers never receive order notifications, while the logs state that they were queued. The misleading log message hides the gap from anyone monitoring operations.
Recommendation: Either implement a real queue or sender behind this interface, or log accurately (for example "notification not implemented") until one exists. Remove the "enfileirada" claim.

### [MEDIUM] Sensitive data exposure
File: src/controllers/sistema_controller.py:23-29; src/services/admin_service.py:14-20; src/services/usuario_service.py:28-29
Description: `GET /health` is anonymous and returns row counts for produtos, usuarios and pedidos (`admin_service.status_saude`). A duplicate sign-up returns "Email já cadastrado" (usuario_service.py:29), which reveals whether an email is registered.
Impact: Anyone can read order and user volumes, and can enumerate registered emails through the open sign-up. No password or secret is exposed.
Recommendation: Return only a liveness status from `/health`, moving the counts behind authentication or removing them. Return a generic message on sign-up failure, and consider rate limiting.

### [MEDIUM] Missing input validation
File: src/controllers/validators.py:29-57, 60-68, 93-99; src/controllers/usuario_controller.py:26-27; src/services/auth_service.py:30-33
Description: `validar_usuario` checks only that `senha` is non-empty (line 62). It has no minimum password length and no maximum length for nome, email or senha. `validar_produto` has no size limit for `descricao` (lines 38, 41) and accepts JSON `NaN`/`Infinity`, because `preco < 0` and `estoque < 0` (lines 47-50) do not reject NaN. `parse_preco` accepts "nan" and "inf" through `float()` (line 97). `login` does not type-check `email` or `senha`: non-string values go straight to `check_password_hash` (auth_service.py:33), which expects strings, so a malformed request is likely to fail as an unhandled error (500) instead of a 400.
Impact: Weak passwords are accepted at sign-up, text fields are unbounded, and malformed input may return 500 instead of 400.
Recommendation: Add a minimum password length and a basic policy, add length limits to every text field, reject non-finite numbers (`math.isfinite`), and type-check login fields before using them.

### [MEDIUM] Weak schema
File: src/models/database.py:10, 13, 22, 28-29
Description: `descricao` (line 10) and `categoria` (line 13) are nullable, although the validators always send them. Categories are restricted only in Python (`CATEGORIAS_VALIDAS`), with no CHECK constraint. `usuarios.tipo` (line 22) and `pedidos.status` (line 28) have no CHECK. `pedidos.total` (line 29) is nullable.
Impact: Rows written outside the API (scripts, manual SQL) can hold invalid categories, roles or statuses, or orders with no total.
Recommendation: Add NOT NULL where the API always fills the value, and CHECK constraints for `tipo`, `status` and `categoria`. This needs a migration, since existing databases must be recreated (the README already asks for that after the last schema change).

### [MEDIUM] Code duplication
File: src/controllers/pedido_controller.py:9-11; src/controllers/usuario_controller.py:14-15; src/services/produto_service.py:15-19, 35, 42; src/services/usuario_service.py:18-22; src/services/pedido_service.py:41-43; src/controllers/produto_controller.py:32; src/models/pedido_model.py:50-73, 78-91
Description: The owner-or-admin check is written twice (pedido_controller.py:9-11 and usuario_controller.py:14-15). The "find or raise NotFound" pattern is repeated in `produto_service.buscar`, `usuario_service.buscar` and `pedido_service.atualizar_status`. Product existence is checked in the controller and again in the service on update (produto_controller.py:32 and produto_service.py:35). The try/commit/rollback block is duplicated in two model functions (pedido_model.py:50-73 and 78-91).
Impact: A fix applied to one copy, such as a change to the authorization rule, misses the others.
Recommendation: Create one `require_owner_or_admin` helper in the auth module, a shared `get_or_404` helper for the services, and a single transaction context manager in `database.py`.

### [MEDIUM] Misplaced responsibility
File: src/models/pedido_model.py:112-117; src/services/admin_service.py:9-11
Description: `pedido_model.apagar_tudo` deletes rows from `itens_pedido`, `pedidos`, `produtos` and `usuarios`. The orders model therefore owns persistence for every table, and the admin service reaches the other tables through it.
Impact: Changes to product or user persistence have to go through the orders model, and any schema change touches unrelated code.
Recommendation: Move the reset into `database.py`, or have the admin service call each model's own delete function.

### [MEDIUM] Unbounded list queries
File: src/models/pedido_model.py:26-40; src/models/produto_model.py:17-19; src/models/usuario_model.py:14-15
Description: `pedido_model.listar`, `produto_model.listar` and `usuario_model.listar` load entire tables with no LIMIT or pagination. `GET /pedidos`, `GET /produtos` and `GET /usuarios` return everything in one response.
Impact: Response time and memory use grow with the table size, and a large orders table can stall the server.
Recommendation: Add optional `limit` and `offset` parameters with a server-side maximum page size. Document the change, since the default response would then be paginated.

### [LOW] Magic strings
File: src/models/pedido_model.py:99-101; src/models/database.py:22; src/config/settings.py:15
Description: The sales summary SQL uses literal status strings ('pendente', 'aprovado', 'cancelado') instead of the constants defined at settings.py:12-14. The default user type 'cliente' is a literal in the schema (database.py:22). The statuses "enviado" and "entregue" are literals in settings.py:15 with no named constants.
Impact: Renaming a status means editing both SQL and Python, and a mismatch can go unnoticed.
Recommendation: Pass the status constants as bound parameters in the SQL (for example `SUM(status = ?)`) and add named constants for every status.

### [LOW] Dead code
File: src/models/database.py:14; src/models/produto_model.py:12
Description: The `ativo` column (`INTEGER DEFAULT 1`) is never written, filtered on or documented. It is only copied into the product dict (produto_model.py:12).
Impact: The schema suggests a "disabled product" concept that does not work.
Recommendation: Remove the column (with a migration), or implement soft delete and filter by `ativo` in the listing queries.

Deprecated APIs: none found for Flask 3.1.1 (flask-cors 5.0.1 checked too)

================================
Total: 15 findings
================================
