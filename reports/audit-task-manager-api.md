================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 7 | LOW: 4

## Findings

### [CRITICAL] Hardcoded credentials/secrets
File: app.py:13; services/notification_service.py:7-10
Description: `SECRET_KEY = 'super-secret-key-123'` is fixed in app.py. NotificationService hardcodes the SMTP host, user (`taskmanager@gmail.com`) and password (`senha123`) in its constructor.
Impact: Anyone with repository access can forge signed sessions and use the SMTP account. The values can't be rotated without a code change.
Recommendation: Read all secrets from environment variables through a `config/settings.py` module (python-dotenv is already a dependency). Provide a `.env.example` and fail fast, or use a dev-only default, when they are missing.

### [CRITICAL] Sensitive data exposure
File: models/user.py:16-25; routes/user_routes.py:33, 85-86, 129, 209-210
Description: `User.to_dict()` includes the `password` hash (user.py:21). It is returned by GET /users/<id>, POST /users, PUT /users/<id> and POST /login.
Impact: A single unauthenticated `GET /users/1` leaks the MD5 hash, which can be cracked in milliseconds.
Recommendation: Remove `password` from the serializer, and use a separate, explicit serializer for each response shape.

### [CRITICAL] Plaintext passwords (weak hashing)
File: models/user.py:29, 32; routes/user_routes.py:64, 115; seed.py:19, 26, 33
Description: Passwords are hashed with unsalted MD5 (`hashlib.md5`). The minimum length is 4 characters, and the seed users have trivial passwords ('1234', 'abcd', 'pass').
Impact: MD5 without salt is reversible through rainbow tables, so any leaked hash means a compromised account.
Recommendation: Use `werkzeug.security.generate_password_hash` / `check_password_hash` (salted PBKDF2/scrypt), raise the minimum length, and move the constants into config.

### [CRITICAL] Unprotected admin / destructive endpoints
File: routes/user_routes.py:42-90, 92-132, 134-151; routes/task_routes.py:225-238; routes/report_routes.py:211-222
Description: Any anonymous caller can delete users (which cascades to deleting all their tasks), delete tasks and categories, and set `role='admin'` through POST /users or PUT /users/<id>.
Impact: `curl -X PUT /users/2 -d '{"role":"admin"}'` gives immediate privilege escalation, and `curl -X DELETE /users/1` destroys data.
Recommendation: Add an authentication middleware/decorator and require the admin role for destructive operations and for role changes (see HIGH: Missing authentication).

### [HIGH] Missing authentication / authorization
File: routes/user_routes.py:185-211; app.py:18-20; models/user.py:34-38
Description: No route is protected. POST /login returns the fake token `'fake-jwt-token-' + str(user.id)` (user_routes.py:210), which nothing verifies, and `User.is_admin()` is never called.
Impact: The `role` field has no effect and the token is trivially forgeable.
Recommendation: Issue and verify a real signed token (for example `itsdangerous`, which Flask already uses, or PyJWT) in a `middlewares/auth.py`, and apply it via decorators.

### [HIGH] Debug enabled / insecure configuration
File: app.py:34, 15, 11
Description: `app.run(debug=True, host='0.0.0.0')` exposes the Werkzeug debugger on every interface. `CORS(app)` allows any origin. The database URI is a relative literal (`sqlite:///tasks.db`) rather than config.
Impact: The Werkzeug debugger allows remote code execution when reachable.
Recommendation: Read `DEBUG`, `HOST`, `PORT`, `DATABASE_URI` and the CORS origins from the environment, with debug off by default.

### [HIGH] Business logic in Controller / Model
File: routes/task_routes.py:30-39, 71-80, 96-144, 166-213, 281-287; routes/user_routes.py:61-72, 114-125, 171-180; routes/report_routes.py:30-43, 53-68, 119-135
Description: Route handlers hold the validation rules, the overdue calculation, the statistics and the completion rate. The overdue rule is copy-pasted in 6 places, even though `Task.is_overdue()` (models/task.py:50-60) already exists and is never used.
Impact: The rules can't be tested without Flask and the database, and changing the rule means editing 6 places.
Recommendation: Create `services/` (task_service, user_service, report_service) holding the rules, and keep the controllers limited to HTTP input and output. Use `Task.is_overdue()` everywhere.

### [HIGH] Tight coupling / no dependency injection
File: routes/task_routes.py:1-5, 14, 42, 147; routes/user_routes.py:2-4, 81; routes/report_routes.py:2-5, 183; app.py:3-6, 30-31; seed.py:2
Description: Handlers import `db` and the model classes directly and run queries and commits themselves. There is no repository or service layer. `app.py` creates tables at import time (app.py:30-31), and seed.py imports the global `app`. The Flask object is module-level, with no app factory.
Impact: Handlers can't be unit-tested in isolation, and the app can't be instantiated with a different config (for example for tests).
Recommendation: Introduce an app factory (`create_app`) and a repository/service layer, and make the controllers depend on the services.

### [HIGH] Side effects with no implementation / unused service
File: services/notification_service.py:4-48; routes/task_routes.py:126-154, 156-223
Description: `NotificationService` is never imported or called. Creating or assigning a task (`user_id`) never notifies anyone. The service also keeps its notifications in an in-memory list (line 6), which is mutable state that is lost on restart.
Impact: The notification feature in the domain isn't wired up, and `send_email` would use the hardcoded SMTP credentials and block the request if it were called.
Recommendation: Either wire the service into the task service (on assignment/overdue) with configuration injected, or remove it. Move the credentials into the environment.

### [MEDIUM] N+1 queries
File: routes/task_routes.py:41-57; routes/report_routes.py:55-56, 162-164; routes/user_routes.py:22
Description: In GET /tasks, `User.query.get` and `Category.query.get` run for every task. In /reports/summary a `Task.query.filter_by(user_id=...)` runs for every user. In GET /categories a `count()` runs for every category. In GET /users, `len(u.tasks)` triggers a lazy load per user.
Impact: The number of queries grows linearly with the data (1 + 2N for /tasks).
Recommendation: Use `joinedload`/`selectinload` and aggregated queries (`GROUP BY`).

### [MEDIUM] Code duplication
File: routes/task_routes.py:17-28, 71-80, 110, 177, 140-144, 209-213; routes/user_routes.py:61, 106, 162-180; utils/helpers.py:19-23, 57-108, 110-116; models/task.py:38-48
Description: The task serialization in GET /tasks and GET /users/<id>/tasks duplicates `Task.to_dict()`. The create and update validations are two separate copies. `helpers.process_task_data`, `validate_email`, the `VALID_*` constants and `Task.validate_status/validate_priority` already exist but are not used. The email regex is repeated.
Impact: The copies drift apart; the duplicates already differ (for example `parse_date` accepts two formats, while the routes accept one).
Recommendation: Keep a single validator and serializer, and reuse them from the services.

### [MEDIUM] Missing input validation
File: routes/task_routes.py:113, 167, 182, 261, 264; routes/user_routes.py:115, 125; routes/report_routes.py:180, 196-203
Description: There are no type checks: `priority` as a string raises TypeError, `len(data['title'])` fails on a non-string, `int(priority)` / `int(user_id)` on the query string fail on non-numeric input, and `PUT /categories/<id>` indexes a possibly `None` body. `active` and `color` are not validated (`is_valid_color` is never used).
Impact: Bad input yields an HTTP 500 (or an unhandled exception) instead of a 400.
Recommendation: Centralize the validation in a schema layer (marshmallow is already a dependency) and return 400 with clear messages.

### [MEDIUM] Leaky / repeated error handling
File: routes/task_routes.py:62-63, 136-138, 151-154, 204-205, 221-223, 236-238; routes/user_routes.py:87-90, 130-132, 149-151; routes/report_routes.py:186-188, 207-209, 221-223
Description: Bare `except:` clauses and the same try/commit/rollback block are repeated in each handler, and there is no global error handler. `get_tasks` swallows every error as a generic 500.
Impact: Real errors are hidden (even KeyboardInterrupt is caught by the bare clauses), and the behavior is inconsistent.
Recommendation: Add `middlewares/error_handler.py` with `@app.errorhandler`, application exceptions that map to status codes, and a transaction helper.

### [MEDIUM] Weak schema
File: models/task.py:11-14, 17-19; models/category.py:7-11; routes/report_routes.py:211-222
Description: There are no indexes on `user_id`, `category_id` or `status`, which are the filtered columns. There are no CHECK constraints for status or priority, and no `ON DELETE` rules. SQLite foreign keys are never enabled with PRAGMA, so deleting a category leaves tasks pointing to a nonexistent `category_id`.
Impact: Dangling references and data that is inconsistent with the validation rules.
Recommendation: Add indexes, `ondelete='SET NULL'` (or an explicit cascade), and enable `PRAGMA foreign_keys=ON` on the engine.

### [MEDIUM] Deprecated APIs
File: models/task.py:15-16, 52; models/category.py:11; models/user.py:14; routes/task_routes.py:31, 42, 50, 67, 72, 117, 122, 158, 188, 195, 215, 227, 285; routes/user_routes.py:29, 94, 134, 155, 172; routes/report_routes.py:35, 42, 45, 71, 105, 133, 192, 213; utils/helpers.py:38; seed.py:66-75; services/notification_service.py:35
Description: `datetime.utcnow()` is deprecated since Python 3.12. `Model.query.get(id)` is legacy API in SQLAlchemy 2.x (the version brought in by Flask-SQLAlchemy 3.1.1).
Impact: Deprecation warnings today and a possible break in a future major version. `utcnow()` also returns naive datetimes.
Recommendation: Use `datetime.now(timezone.utc)` and `db.session.get(Model, id)`.

### [MEDIUM] Misplaced responsibility (Categories inside the reports module)
File: routes/report_routes.py:157-223
Description: The CRUD for `/categories` lives in `report_routes.py` and the `report_bp` blueprint, although it has nothing to do with reports.
Impact: It is hard to find, and it couples two domains in one file.
Recommendation: Create a dedicated category controller and routes, keeping the URLs unchanged.

### [LOW] print() instead of logging
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; utils/helpers.py:39-41; services/notification_service.py:21, 24
Description: `print` is used for operational logs, with no level or structure. The e-mail address is printed in the notification service.
Impact: Logs can't be filtered or routed, and they include PII.
Recommendation: Use the `logging` module with levels, and avoid logging personal data.

### [LOW] Magic numbers / strings
File: routes/task_routes.py:96-99, 110, 113, 177, 182; routes/user_routes.py:64, 71, 115, 120, 210; routes/report_routes.py:45, 83-89, 180; models/task.py:39; utils/helpers.py:64, 75, 84
Description: Unnamed literals: the statuses list repeated 4 times, roles, the 3/200 title limits, the 1-5 priority range, the 4-character minimum password, the 7-day window, the default color and the priority labels. The constants declared at helpers.py:110-116 are never used.
Impact: Changing a rule means finding all the copies.
Recommendation: Centralize them in `config/constants.py` and use them everywhere.

### [LOW] Dead code and unused imports
File: app.py:7; routes/task_routes.py:6-7; routes/user_routes.py:5-6; routes/report_routes.py:7-8; utils/helpers.py:3-7, 9-12, 25-34, 36-41, 52-55; models/task.py:3, 38-48, 50-60; models/user.py:34-38
Description: Unused imports (`os`, `sys`, `json`, `time`, `hashlib`, `math`, `format_date`, `calculate_percentage`). Unused helpers (`format_date`, `sanitize_string`, `generate_id`, `log_action`, `is_valid_color`). Unused model methods (`validate_status`, `validate_priority`, `is_overdue`, `is_admin`).
Impact: It adds noise and suggests logic that isn't actually used.
Recommendation: Remove it, or use it in place of the duplicates (see Code duplication).

### [LOW] Poor naming
File: routes/report_routes.py:24-28, 77-89; routes/task_routes.py:16-17, 41-57; routes/user_routes.py:14-15
Description: Variables such as `p1`..`p5` (mapped to labels by position), `t`, `u`, `cat` and `d`. Error messages are in Portuguese while the code and field names are in English.
Impact: The code is less readable.
Recommendation: Use descriptive names, and keep the API messages as they are (the contract).

Deprecated APIs: see findings above

================================
Total: 20 findings
================================
