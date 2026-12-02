# Project Analysis Heuristics (Phase 1)

How to detect language, framework, database, domain, and current architecture. Always confirm manifest evidence with real imports in the code. Read-only.

## 1. Ignore list

`.git`, `.claude`, `node_modules`, `venv`, `.venv`, `env`, `__pycache__`, `dist`, `build`, `target`, `vendor`, `.idea`, `.vscode`, `coverage`, binaries, images, lockfiles (`package-lock.json`, `yarn.lock`, `poetry.lock`), and generated DB files (`*.db`, `*.sqlite`).

## 2. Language detection

Decide by manifest first, then by the dominant source extension.

| Evidence | Language |
|----------|----------|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python |
| `package.json`, `*.js`, `*.mjs`, `*.cjs` | JavaScript (Node.js) |
| `tsconfig.json`, `*.ts` | TypeScript |
| `pom.xml`, `build.gradle`, `*.java` | Java |
| `go.mod`, `*.go` | Go |
| `Gemfile`, `*.rb` | Ruby |
| `composer.json`, `*.php` | PHP |
| `*.csproj`, `*.cs` | C# |

If several languages exist, report the one holding the application code; mention the others only if relevant.

## 3. Framework detection (manifest + import)

| Framework | Manifest evidence | Code evidence |
|-----------|-------------------|---------------|
| Flask | `flask` | `from flask import`, `Flask(__name__)`, `@app.route`, `add_url_rule`, `Blueprint` |
| FastAPI | `fastapi` | `FastAPI()`, `@app.get(` |
| Django | `django` | `manage.py`, `settings.py`, `urls.py`, `models.Model` |
| Express | `express` | `require('express')`, `app.get(`, `express.Router()` |
| NestJS | `@nestjs/core` | `@Controller`, `@Injectable` |
| Koa / Fastify | `koa` / `fastify` | `new Koa()`, `fastify()` |
| Spring Boot | `spring-boot-starter-*` | `@SpringBootApplication`, `@RestController` |
| Gin / Echo | `gin-gonic/gin` / `labstack/echo` | `gin.Default()`, `echo.New()` |
| Rails | `rails` | `config/routes.rb`, `ApplicationController` |
| Laravel | `laravel/framework` | `artisan`, `routes/web.php` |

Version: take it from the manifest (`flask==3.1.1`, `"express": "^4.18.2"` → report `4.18.2`/`4.x`). If undeclared, report the name only. Report only direct, relevant dependencies in `Dependencies` (exclude the framework itself).

## 4. Database detection

| Signal | Database / access style |
|--------|-------------------------|
| `import sqlite3`, `sqlite3.connect`, `require('sqlite3')`, `better-sqlite3`, `*.db` | SQLite (raw SQL) |
| `psycopg2`, `pg`, `postgres://` | PostgreSQL |
| `mysql`, `mysql2`, `pymysql` | MySQL |
| `pymongo`, `mongoose`, `mongodb://` | MongoDB |
| `redis` | Redis |
| `SQLAlchemy`, `flask_sqlalchemy`, `db.Model` | ORM (SQLAlchemy) |
| `sequelize`, `typeorm`, `prisma`, `@Entity` | ORM (JS/TS/Java) |

Table discovery, in order: `CREATE TABLE` statements, ORM model classes (`class X(db.Model)`, `@Entity`, `sequelize.define`), `__tablename__`, migration files, `db.createCollection`. List names exactly as defined. No database → `None`.

## 5. Domain identification

Infer from route paths, model/table names, and entity names. Format: `<Kind> (<main entities>)`, e.g. `E-commerce API (produtos, pedidos, usuários)`, `Task manager API (tasks, users, categories)`. Do not rely on the repository name or README alone.

## 6. Architecture mapping

For each source file, record its responsibilities by looking for these markers:

| Responsibility | Markers |
|----------------|---------|
| Routing | `@app.route`, `add_url_rule`, `router.get(`, `app.get(`, URL tables |
| Controller / handler | functions reading `request`/`req`, returning `jsonify`/`res.json` |
| Business logic | calculations, rules, state transitions, side effects (notifications) |
| Data access | `cursor.execute`, `db.query`, ORM calls, SQL strings |
| Config | `app.config[...]`, `process.env`, constants for keys/ports/paths |
| Bootstrap | `app.run`, `app.listen`, `if __name__ == "__main__"` |

Then classify:

| Classification | Criteria |
|----------------|----------|
| Single-file monolith | one file holds routing + logic + data access |
| Monolith without layers | several files, but each mixes responsibilities |
| Nominal layering | files named `controllers`/`models`, but logic/SQL/config leak across them |
| Layered / MVC | routes, controllers, services/models, config are separate and dependencies point one way |
| Modular / hexagonal | domain isolated from infrastructure via interfaces/ports |

Verify by reading code. A file named `models.py` containing business rules and HTTP-shaped dicts is not a model layer. Summarize in one line (e.g. `Monolithic — 4 files, nominal layers (controllers/models) with business logic and SQL mixed`).

## 7. Source file count

Count only application source files (`.py`, `.js`, `.ts`, `.java`, ...). Exclude tests only if clearly unrelated to the analysis, plus configs, docs, assets, and everything in the ignore list. State the number you actually counted on disk.

## 8. Entry point and how to run

Find the entry point (`app.py`, `main.py`, `server.js`, `index.js`, `Application.java`) and the run command (README, `package.json` scripts, `if __name__`), plus the port. Phase 3 needs this to boot the app.
