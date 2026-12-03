================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   38 analyzed (30 with code) | ~1319 lines of code

## Summary
CRITICAL: 1 | HIGH: 2 | MEDIUM: 9 | LOW: 3

## Findings

### [CRITICAL] Unprotected admin / destructive endpoints
File: views/routes.py:15, 19, 37, 38
Description: `POST /tasks`, `PUT /tasks/<id>`, `POST /categories` and `PUT /categories/<id>` have no authentication at all. Any anonymous client can create tasks, rewrite or reassign any task (status, user_id, due_date) and create or rewrite shared categories. Only the DELETE routes (lines 20, 27, 39) and `PUT /users/<id>` (line 26) are protected.
Impact: `curl -X PUT /tasks/1 -d '{"status":"cancelled","user_id":null}'` works without a token, so shared data can be tampered with or filled with junk by anyone who can reach the API.
Recommendation: Wrap these routes with `require_auth`. Restrict `PUT /tasks/<id>` to the assignee or an admin/manager, and restrict category creation and edits to admin/manager (playbook pattern 4: role or owner). Cover every route listed in File, and run 401 (anonymous) / 403 (regular user) / 2xx (privileged) checks.

### [HIGH] Sensitive data exposure
File: views/routes.py:23, 25, 28, 32, 33; controllers/user_controller.py:9-18; services/report_service.py:62
Description: `GET /users`, `GET /users/<id>`, `GET /users/<id>/tasks` and `GET /reports/*` are anonymous. They return the name, email, role and active flag of every user, and their tasks. `/reports/user/<id>` also returns the user's email.
Impact: Anonymous enumeration of all accounts, emails and roles, including who the admins are. This is ideal input for phishing and targeted brute force.
Recommendation: Require authentication for the user and report reads. Limit the full user list and the email field to admin, and let regular users read only their own profile.

### [HIGH] Debug enabled / insecure configuration
File: config/settings.py:17-22, 28, 33; ../.env.example:2
Description: (1) `.env.example` ships `SECRET_KEY=change-me`; copying it verbatim gives a publicly known signing key. (2) When `SECRET_KEY` is missing, `_secret_key()` generates a random key at import time (line 28), so each worker process gets a different key and tokens fail across workers or restarts. (3) `CORS_ORIGINS` defaults to `*` (line 33).
Impact: With the placeholder key, anyone can forge `{'uid': 1}` tokens signed with `change-me` and become the admin.
Recommendation: Fail fast (refuse to start) when `SECRET_KEY` is missing or equals the placeholder outside DEBUG; leave the example value empty. Default CORS to an explicit allow-list.

### [MEDIUM] Missing input validation
File: services/user_service.py:34-35, 68; services/task_service.py:60, 76, 97; services/category_service.py:29, 41; services/validation.py:69-74; repositories/task_repository.py:24
Description: `name`, `description` and `role` types are not checked in create. `description` accepts any JSON type, and is not length-checked against `String(300)` for categories. Names are not length-checked against `String(100)`. `tags` strings are stored unvalidated. The search `q` is embedded in a LIKE pattern without escaping `%` and `_`.
Impact: A non-string or oversized value reaches the DB layer and ends as a generic 500 instead of a 400, or is stored with unexpected types.
Recommendation: Add `validation.description`, `validation.max_length` and type checks in the `validation` module and use them in create and update; escape LIKE wildcards in the repository.

### [MEDIUM] Side effects with unsafe implementation (email header injection)
File: services/notification_service.py:20, 28-32; services/task_service.py:65, 104
Description: The email is built as `f'Subject: {subject}\n\n{body}'` with `task.title` and `user.name` taken from client input, and titles are only length-checked, so CR/LF is accepted. The SMTP send also runs synchronously inside the request (timeout 10 s) after the commit.
Impact: A title such as `x\nBcc: victim@...` injects headers into the outgoing email. A slow SMTP server blocks the HTTP worker for up to 10 s per assignment.
Recommendation: Build the message with `email.message.EmailMessage` (which rejects header newlines) and reject control characters in titles. Send via a background thread or queue.

### [MEDIUM] Non-atomic operations (check-then-write races)
File: services/user_service.py:45-46, 71-74
Description: The email uniqueness check is done by SELECT before INSERT/UPDATE. Two concurrent requests both pass the check, and the second one hits the `UNIQUE` constraint inside `transaction()`, which converts the `IntegrityError` into a 500.
Impact: Under concurrency a duplicate email returns `500 Erro ao criar usuário` instead of `409`.
Recommendation: Keep the check but also catch `IntegrityError` in `transaction()` (or in the service) and map it to `ConflictError`.

### [MEDIUM] Tight coupling / no dependency injection
File: services/auth_service.py:1, 9, 19; services/notification_service.py:5, 11
Description: The service layer imports `flask.current_app` to read `SECRET_KEY`, `TOKEN_MAX_AGE_SECONDS` and the SMTP settings.
Impact: The services cannot be unit-tested or reused without a Flask app context.
Recommendation: Pass configuration into the services (constructor or parameters, wired in `app.py`), as in playbook pattern for composition root.

### [MEDIUM] Unbounded list endpoints (no pagination)
File: repositories/task_repository.py:13-14, 21-32; repositories/user_repository.py:13-14; services/task_service.py:14-15, 25-28; controllers/user_controller.py:9-11
Description: `GET /tasks`, `/tasks/search`, `/users` and `/users/<id>/tasks` load and serialize every row.
Impact: Response time and memory grow linearly with data; one request on a large table can exhaust the worker.
Recommendation: Add `limit`/`offset` (with a capped maximum) in the repositories and expose them as optional query parameters, keeping the default response shape compatible.

### [MEDIUM] Weak schema
File: models/user.py:15; models/category.py:10; app.py:26
Description: `users.role` has no `CHECK` constraint (only `tasks` has them), `categories.name` is not unique, and the schema is created by `db.create_all()` at startup with no migrations.
Impact: Invalid roles or duplicate categories can be written by any code path that skips the service validation, and schema changes cannot be applied to existing databases.
Recommendation: Add the `CHECK` and `UNIQUE` constraints and introduce Flask-Migrate (Alembic).

### [MEDIUM] Missing brute-force protection on login
File: services/auth_service.py:28-36; controllers/user_controller.py:42-49
Description: `POST /login` has no rate limiting, lockout or delay. With the minimum password length of 8 and no throttling, passwords can be guessed online.
Impact: Unlimited credential-guessing against known emails (see the exposure finding above).
Recommendation: Add rate limiting (for example Flask-Limiter) per IP and per email on `/login`.

### [MEDIUM] Hardcoded credentials in seed (destructive, unguarded)
File: seed.py:13-15, 43-46
Description: The seed hardcodes the passwords of three accounts, including the admin (`admin-1234`), which are also published in the README. `seed_data()` deletes all tasks, users and categories without any confirmation or environment check.
Impact: If the seed is run against a non-dev database, it wipes the data and leaves an admin with a publicly known password.
Recommendation: Read seed passwords from environment variables (or generate and print them once), and refuse to run unless `DEBUG` is on or an explicit `--force` flag is passed.

### [MEDIUM] No automated tests
File: src/ (no test directory or test files in the project)
Description: The project has no test suite although the layers (services, repositories, validation) were designed to be testable.
Impact: Behavior (including authorization rules) is not protected against regressions.
Recommendation: Add pytest tests using an in-memory SQLite `create_app` config: auth matrix (401/403/2xx), validation, and service unit tests.

### [LOW] Magic numbers / strings
File: models/task.py:9, 16, 17; models/user.py:15; services/report_service.py:36; services/task_service.py:48; services/user_service.py:35; repositories/task_repository.py:70, 75
Description: Status, role and priority literals (`'pending'`, `'done'`, `'user'`, `3`, the CHECK-constraint string) are repeated even though `config/constants.py` defines them.
Impact: A change to the status set needs edits in several files, and a miss produces silent inconsistency.
Recommendation: Use `TASK_STATUSES`, `DEFAULT_PRIORITY` and role constants everywhere, and build the CHECK constraint from them.

### [LOW] Dead code and style inconsistency
File: requirements.txt:4-5; services/category_service.py:44-45; services/task_service.py:100-101; services/user_service.py:5, 85-86
Description: `marshmallow` and `requests` are declared but never imported. `with transaction(...): pass` blocks are used only to commit, which is misleading. `itsdangerous` and `sqlalchemy` are imported but not declared directly. Imports in `user_service.py` are out of order (line 5 after local imports).
Impact: Confusing dependencies and a larger attack surface; the commit-only idiom hides intent.
Recommendation: Remove the unused dependencies and declare the used ones. Add a `commit()` helper in `database.py` instead of the empty `with` blocks.

### [LOW] Admin self-lockout
File: services/user_service.py:61-65, 90-95
Description: An admin can delete their own account, or set their own `active=False` or role, with no check that another admin remains.
Impact: The system can end up with no admin, and then destructive routes can no longer be used.
Recommendation: Reject deleting, deactivating or demoting the last remaining admin.

Deprecated APIs: none found for Flask 3.0.0 / Flask-SQLAlchemy 3.1.1 (the code already uses a timezone-aware `utcnow()` helper and `db.session.get`; `Model.query` is legacy in SQLAlchemy 2.x but not deprecated in Flask-SQLAlchemy 3.1).

================================
Total: 15 findings
================================
