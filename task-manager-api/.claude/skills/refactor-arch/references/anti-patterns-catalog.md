# Anti-Pattern Catalog (Phase 2)

Each entry: detection signals and default severity. Severity scale is based on MVC and SOLID problems; adjust to real impact in context.

## Severity scale

- **CRITICAL**: severe architecture/security flaws that break correct operation, expose sensitive data (hardcoded credentials, SQL Injection), or completely violate separation of responsibilities (a "God Class" holding database access, complex logic, and routing in one file).
- **HIGH**: strong MVC or SOLID violations that make maintenance and testing very hard (heavy business logic in Controllers, tight coupling without Dependency Injection, mutable global state across the application).
- **MEDIUM**: standardization problems, duplication, or moderate performance bottlenecks (N+1 queries, misused middlewares, missing route validations).
- **LOW**: readability improvements, bad naming, loose "magic numbers".

## CRITICAL

### SQL Injection
- Signals: SQL built with `+`, f-strings, `%`, `.format()`, or template literals including request/user values; `cursor.execute("..." + x)`, `db.query(\`... ${req.body.x}\`)`.
- Not a finding: parameterized queries (`?`, `%s` with a params tuple, `$1`), ORM query builders with bound values.

### Hardcoded credentials / secrets
- Signals: `SECRET_KEY = "..."`, passwords, API keys, tokens, DB URLs with credentials as literals in source; secrets in seed/default config.
- Check also: same secret repeated in several files.

### Sensitive data exposure
- Signals: responses containing `senha`/`password`, `secret_key`, tokens, internal paths, config, or stack traces; serializers that dump whole rows.

### Unprotected admin / destructive endpoints
- Signals: routes like `/admin/*`, `/reset`, `/query`, `/exec` with no auth; endpoints executing client-provided SQL/code/commands; delete-all operations reachable by anyone.
- Also flag: DELETE/PUT on shared or other users' resources (users, tasks, categories) reachable anonymously, or guarded only by a "logged in" check while sign-up is open; role/privilege fields settable through create/update endpoints.

### Plaintext passwords
- Signals: password stored or compared with `=`/`==` without hashing; seeds with readable passwords; `WHERE senha = '...'`.

### God Class / God File
- Signals: one file/class mixing routing, DB access, business rules, and bootstrap; files over ~300 lines owning several domains; route handlers executing SQL directly.

## HIGH

### Debug enabled / insecure configuration
- Signals: `debug=True`, `DEBUG = True`, `host="0.0.0.0"` with debug, permissive `CORS(app)` on everything, or a CORS origins setting whose default is `*` (configurable but still open by default), verbose error output in production config.

### Missing authentication / authorization
- Signals: no auth decorator/middleware; role field (`tipo`, `role`) never checked; login returns no token/session.

### Business logic in Controller / Model
- Signals: controllers with calculations, state-transition rules, notifications; models with discounts, stock rules, formatting for HTTP; logic untestable without framework and DB.

### Global mutable state
- Signals: module-level `db_connection = None` + `global`, shared caches, mutable singletons, counters shared across requests.

### Tight coupling / no dependency injection
- Signals: controllers importing the DB module/connection directly; `get_db()` called inside handlers; layers instantiating their own collaborators.

### Non-atomic operations
- Signals: check-then-update stock without transaction; multi-step writes without rollback; early returns leaving pending changes; no `try/except` with `rollback`.

### Side effects with no implementation
- Signals: code that only prints what it "should" do (`print("Devolver estoque")`, fake email/SMS) while the real action is missing.

## MEDIUM

### N+1 queries
- Signals: `execute` inside a `for` loop over rows; nested cursors per row/item.

### Code duplication
- Signals: same row→dict mapping repeated; copy-pasted list/get functions; same validation block in create and update.

### Missing input validation
- Signals: no type/format/range checks; `float(x)` on query params without handling; `dados.get(...)` on a possibly `None` body; no existence checks for referenced ids.

### Leaky / repeated error handling
- Signals: `except Exception as e: return ... str(e)`; the same try/except in every handler; no global error handler.

### Weak schema
- Signals: no `NOT NULL`, `UNIQUE` (e.g. email), `FOREIGN KEY`, or indexes; `PRAGMA foreign_keys` never enabled.

### Deprecated APIs
- Signals: APIs deprecated/removed in the detected version, e.g. Flask `before_first_request`, `flask.json.JSONEncoder`, `app.json_encoder`; Express `body-parser` for built-ins, `res.send(status)`; Python `datetime.utcnow()`, `pkg_resources`, `collections.Mapping`; Node `new Buffer()`, `request` package.
- Always check against the version found in Phase 1. If none: report "Deprecated APIs: none found for <framework version>".

### Misused middleware
- Signals: auth/validation repeated in handlers instead of middleware; middleware order issues; global middleware that should be scoped.

## LOW

### print() / console.log instead of logging
- Signals: `print(`, `console.log(` used for logs; no levels or structure; PII (emails) in logs.

### Magic numbers / strings
- Signals: unnamed literals for limits, rates, thresholds, statuses, categories, ports, versions.

### Poor naming
- Signals: shadowing builtins (`id`, `type`, `list`), `cursor2`/`data1`, one-letter names, mixed languages or inconsistent prefixes (`get_` vs `listar_`).

### Dead code and style inconsistency
- Signals: unused imports/variables/functions, commented-out code, mixed routing styles (`add_url_rule` and `@app.route`), unreachable branches.

## Grouping and citing rules

- One finding per distinct problem; list all occurrences as line ranges.
- Cite only lines you read with line numbers.
- Add findings outside this catalog when they fit the scale.
