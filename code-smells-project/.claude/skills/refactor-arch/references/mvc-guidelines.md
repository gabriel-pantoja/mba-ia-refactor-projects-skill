# MVC Architecture Guidelines (Phase 3 target)

Target pattern for the refactored project. Adapt names to the stack; keep the responsibilities.

## Reference structure (Flask/Python)

```
src/
├── config/
│   └── settings.py          # env-based configuration
├── models/                  # persistence and domain data
│   ├── produto_model.py
│   ├── usuario_model.py
│   └── pedido_model.py
├── views/
│   └── routes.py            # route registration (Blueprints), URL → controller
├── controllers/             # request/response flow
│   ├── produto_controller.py
│   ├── usuario_controller.py
│   └── pedido_controller.py
├── middlewares/
│   └── error_handler.py     # global error handling (+ auth if needed)
└── app.py                   # composition root / entry point
```

Node/Express equivalent: `src/config/`, `src/models/`, `src/routes/` (views), `src/controllers/`, `src/middlewares/`, `src/app.js` + `server.js`. Java/Spring: `config`, `model`/`repository`, `controller`, `exception handler`.

## Layer responsibilities

### Config (`config/`)
- Single source of configuration: secret key, debug flag, DB path/URL, port, constants (categories, statuses, limits, rates).
- Read from environment with safe defaults for development only; no secrets in code; never expose config in responses.

### Models (`models/`)
- Own data and persistence: schema, queries (always parameterized), row↔entity mapping, transactions.
- Do not know about HTTP (`request`, `jsonify`, status codes).
- Hold domain rules that belong to the data (e.g. stock check inside the order transaction); if rules grow, extract a `services/` layer between controllers and models.
- Receive the DB connection/session by injection or per-request context, never from a module-level global.

### Views / Routes (`views/` or `routes/`)
- Map URL + HTTP method → controller function, grouped by domain (Blueprints/Routers).
- Zero logic: no SQL, no validation, no business rules.
- Attach route-level middleware (auth, validation).
- For JSON APIs, serialization (shaping responses) may live in small serializer helpers next to the controller or model.

### Controllers (`controllers/`)
- Orchestrate the flow: read/validate request input, call models/services, translate results into HTTP responses and status codes.
- No SQL and no direct DB access; no business rules beyond input validation and orchestration.
- Do not catch generic exceptions to leak `str(e)`; raise domain errors handled centrally.

### Middlewares (`middlewares/`)
- Centralized error handler (domain errors → status codes, generic message for unexpected errors, logging).
- Authentication/authorization, request logging, CORS config.

### Composition root (`app.py`)
- Creates the app (app factory), loads config, registers DB lifecycle, blueprints, and error handlers. Contains no business logic and no routes of its own.
- The only place that wires concrete dependencies together.

## Dependency rule

```
views/routes → controllers → (services) → models → database
config is read by all; nothing depends on app.py
```

- Dependencies point inward/downward only; models never import controllers; controllers never import routes.
- No layer imports `flask.request` except controllers (and views for decorators).
- No circular imports.

## Checklist for a valid MVC result

- [ ] Directory structure with config, models, views/routes, controllers, middlewares, entry point
- [ ] Configuration in a config module, no hardcoded secrets/limits; no config default of `*` (e.g. CORS origins)
- [ ] Models abstract all data access (parameterized queries, no global connection)
- [ ] Routes only map URLs to controllers
- [ ] Controllers hold the request flow, no SQL
- [ ] Error handling centralized
- [ ] Clear entry point (`python -m src.app` or documented command)
- [ ] App boots; original endpoints respond with the same URL/method/shape (except documented intentional changes)

## Preserve the public contract

Keep URLs, methods, status codes, and response JSON shapes unchanged unless a finding requires the change (e.g. stop returning passwords, remove arbitrary-SQL endpoint). List every intentional change in the Phase 3 output.
