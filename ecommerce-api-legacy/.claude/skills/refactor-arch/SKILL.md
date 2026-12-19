---
name: refactor-arch
description: Architectural refactoring of a codebase, organized in phases. Use when the user asks to analyze, audit, or refactor a project's architecture. Phase 1 (project analysis - detects language, framework, dependencies, domain, current architecture, source files, and database tables). Phase 2 (architecture audit - finds anti-patterns and code smells, classifies them by severity with exact file and line, and saves a report to reports/audit-<project-name>.md, then asks the user for confirmation). Phase 3 (refactoring - restructures the project to MVC, fixes the audited problems, and validates that the application still works; runs only after the user confirms).
---

# refactor-arch

A phased skill. Run only the phases defined below, and never modify source code during analysis phases.

## Phases

| Phase | Name | Status |
|-------|------|--------|
| 1 | Project Analysis | Defined |
| 2 | Architecture Audit | Defined |
| 3 | Refactoring (MVC) | Defined |

## Reference files

Read the relevant file(s) **before** executing each phase (paths relative to this skill directory):

| File | Used in | Content |
|------|---------|---------|
| `references/project-analysis.md` | Phase 1 | Heuristics to detect language, framework, database, domain, and map the current architecture |
| `references/anti-patterns-catalog.md` | Phase 2 | Anti-patterns with detection signals and severity classification |
| `references/report-template.md` | Phase 2 | Standard audit report format and confirmation message |
| `references/mvc-guidelines.md` | Phase 3 | Target MVC rules: Models, Views/Routes, Controllers, config, middlewares |
| `references/refactoring-playbook.md` | Phase 3 | Transformation patterns per anti-pattern, with code examples |

---

## Phase 1: Project Analysis

**Goal:** analyze the codebase (current directory, or the path given by the user) and detect its language, framework, current architecture, and related metadata. Read-only.

### Steps

1. **Map files**: list the project structure (ignore `node_modules`, `venv`, `.venv`, `__pycache__`, `.git`, `.claude`, `dist`, `build`, `target`, binary files, and lockfiles).
2. **Detect language**: from predominant file extensions and manifests (`requirements.txt`, `pyproject.toml`, `package.json`, `pom.xml`, `build.gradle`, `go.mod`, `Gemfile`, `composer.json`, `*.csproj`).
3. **Detect framework and version**: read the dependency manifest and confirm via imports in the code (e.g. `from flask import`, `express()`, `@SpringBootApplication`). Report the version when declared; otherwise report the name only.
4. **List dependencies**: direct, relevant dependencies only, comma-separated (exclude the framework itself).
5. **Identify the domain**: infer it from route names, models, and tables (e.g. "E-commerce API (products, orders, users)").
6. **Classify the current architecture**: read the code files and assess:
   - where routes/controllers, business rules, data access, and configuration live;
   - whether layers are actually separated (e.g. MVC, layered, hexagonal) or mixed together;
   - the number of files and each file's responsibilities.
   Verify by reading the code; do not infer from file names alone (a `models.py` may also hold business logic, a `controllers.py` may also hold data access). Summarize in one line, e.g. `Monolithic — everything in 4 files, no layer separation`.
7. **Count analyzed source files**: code files only (exclude configs, docs, and assets).
8. **Detect database tables**: look for `CREATE TABLE`, ORM models (`db.Model`, `@Entity`, `Schema`), and migrations. List the names comma-separated. If there is no database, write `None`.

### Output format

The final output must follow EXACTLY this template (fill in the values; do not change the labels, the alignment, or the `=` lines):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <language>
Framework:     <framework and version>
Dependencies:  <direct dependencies, comma-separated>
Domain:        <application domain (main entities)>
Architecture:  <one-line classification of the current architecture>
Source files:  <N> files analyzed
DB tables:     <tables, comma-separated, or None>
================================
```

### Validation checklist

Before printing the output, confirm each item against the real code:

- [ ] Language detected correctly
- [ ] Framework detected correctly
- [ ] Application domain described correctly
- [ ] Number of analyzed files matches reality (count the code files on disk)

### Rules

- Labels (`Language`, `Framework`, ...) are always in English; values follow the language the user is writing in.
- Do not invent data: if something cannot be detected, write `Not detected`.
- Present the block above as the main output; do not add long text before or after it. If a note is needed, use at most one line after the block.
- Do not modify any project file in this phase.

---

## Phase 2: Architecture Audit

**Goal:** cross the code against the anti-pattern catalog below, classify each finding by severity with the exact file and line, and generate an audit report. Read-only: do not modify project source files. Requires the Phase 1 result (language, framework, files).

### Severity scale (based on MVC and SOLID problems)

- **CRITICAL**: severe architecture or security flaws that break correct operation, expose sensitive data (e.g. hardcoded credentials, SQL Injection), or completely violate separation of responsibilities (e.g. a "God Class" holding database access, complex logic, and routing in the same file).
- **HIGH**: strong MVC or SOLID violations that make maintenance and testing very hard (e.g. heavy business logic inside Controllers, tight coupling without Dependency Injection, mutable global state across the application).
- **MEDIUM**: standardization problems, code duplication, or moderate performance bottlenecks (e.g. N+1 queries, misused middlewares, missing route validations).
- **LOW**: readability improvements, bad variable naming, or loose "magic numbers".

### Anti-pattern catalog

Use `references/anti-patterns-catalog.md` (signals and default severity for every anti-pattern, including deprecated APIs). Adjust severity to the real impact in context, and add findings that are not in the catalog when they fit the scale.

Deprecated APIs: always check, using the versions declared in the dependency manifest. If none are found, state it in one line at the end of the report ("Deprecated APIs: none found for <framework version>").

### Steps

1. Read **every** source file completely, with line numbers (e.g. `cat -n`). Never cite a line you have not seen numbered.
2. Cross each file against the catalog. Group occurrences of the same problem in one finding and list all lines (ranges allowed, e.g. `models.py:47-50, 57-61`).
3. Verify each `File:` reference by checking the cited lines actually contain the problem.
4. Order findings by severity (CRITICAL → LOW).
5. Count the lines of code and the findings per severity.
6. Write the report to `reports/audit-<project-name>.md` at the **repository root** (create `reports/` if needed; `<project-name>` is the project directory name). Then print the summary and the path.
7. **Ask for confirmation** (see "Confirmation gate" below). Stop and wait for the answer; do not start Phase 3 on your own.

### Output format

Follow `references/report-template.md` exactly (template, field rules, ordering, example block). The report goes to `reports/audit-<project-name>.md` at the repository root.

### Rules

- Every finding must have `File:` with exact lines verified in the code; no vague references.
- Do not invent findings; every one must be backed by code you read.
- The summary counts and `Total` must match the number of finding blocks.
- Write Description, Impact, and Recommendation in the language the user is writing in; keep labels and severities in English.
- Do not modify any project source file in this phase; the only file written is the report.

### Confirmation gate

After saving the report, print the summary counts and the report path, then ask the user, for example:

```
Audit complete: <n> findings (CRITICAL <n> | HIGH <n> | MEDIUM <n> | LOW <n>).
Report saved to reports/audit-<project-name>.md

Proceed to Phase 3 (MVC refactoring)? This will modify project files. [y/N]
```

- Proceed to Phase 3 only on an explicit yes. On "no" or no answer, stop and leave the code untouched.
- If the user asks to change the scope (e.g. only some findings), honor it and restate the plan before changing files.

---

## Phase 3: Refactoring (MVC)

**Goal:** restructure the project to the MVC pattern (Model-View-Controller), eliminating the problems found in Phase 2, and validate that the application still works after the changes.

**Precondition:** Phase 2 report exists and the user explicitly confirmed (see "Confirmation gate"). Otherwise, do not start.

### Steps

1. **Baseline (before touching code)**: start the original app, call every original endpoint (derive them from the routes in the code), and record status codes and response shapes. Keep this as the reference for validation. Do this in a scratch directory/port, not by editing project files. If the work will overwrite files, make sure the git working tree is clean or commit/stash first so the change is reversible.
2. **Design the target structure** following `references/mvc-guidelines.md`, based on the Phase 1 stack and Phase 2 findings. Adapt names to the project; for a Flask project the reference is:
   ```
   src/
   ├── config/settings.py        # env-based config (secrets, debug, DB path)
   ├── models/                   # persistence only (parameterized queries)
   ├── views/routes.py           # route registration (Blueprints)
   ├── controllers/              # HTTP in/out, input validation, call services/models
   ├── middlewares/error_handler.py  # global error handling, auth
   └── app.py                    # composition root (app factory, wiring)
   ```
   Keep the original entry command working or update the README with the new one.
3. **Build the CRITICAL checklist (before writing code)**: for every CRITICAL finding in the report, copy its `Recommendation:` and split it into one checkbox per clause (every "and", comma, and parenthetical is a separate item). Example for "Add an authentication middleware/decorator and require the admin role for destructive operations and for role changes":
   - [ ] authentication middleware/decorator exists;
   - [ ] admin role required on **every** destructive route named in the finding's `File:` and `Description:` (users, tasks, categories, ...);
   - [ ] role changes restricted to admin (including at sign-up).
   Also take every endpoint the Description lists (e.g. "delete users, tasks and categories") and list it by method + URL. A CRITICAL is not done until every box is ticked; a partial fix (e.g. login required, but not admin) must be reported as `✗`, never as fixed.

   **Secrets sub-checklist.** For every secret or seed password a CRITICAL finding names, add one box per item, using `references/refactoring-playbook.md` patterns 2 and 2b:
   - [ ] read from the environment, with no literal default (`os.environ.get("X", "<literal>")` and `process.env.X || '<literal>'` are both defects);
   - [ ] no placeholder or known value is accepted (e.g. `change-me`, `admin123`, `123456`, `pk_live_...`);
   - [ ] the app refuses to boot when a required secret is missing or a placeholder (except under the explicit dev flag, where a random value is used);
   - [ ] seed passwords are random (or from env), stored only as hashes, and never written to the repository;
   - [ ] the README and `.env.example` mark each variable as required or optional.
4. **Refactor** applying the matching pattern from `references/refactoring-playbook.md` for each finding, keeping each endpoint's URL, method, and response format unchanged (do not break the public contract), while fixing the findings:
   - CRITICAL: parameterized queries, secrets from environment, remove secret/config from responses, hash passwords with a salted algorithm and stop returning them, **raise the password minimum length when the Recommendation says so**, and protect or remove destructive endpoints with **authorization** (playbook pattern 4: role or owner), not only authentication. Open sign-up plus "any logged-in user" is the same as no protection.
   - Secrets (playbook patterns 2 and 2b): **no literal defaults** for any secret or seed password; **required secrets make the app fail at boot** when they are missing or are a placeholder; seed passwords are generated randomly (or read from env), stored only as hashes, and never written to the repository. Do not replace a literal default with another literal default, and do not replace a boot failure with a 503 or a warning.
   - HIGH: move business rules out of controllers/models, per-request DB connection instead of global state, transactional operations, debug off by default, CORS restricted (config default is an empty list or explicit origins, never `*`), auth where needed.
   - MEDIUM/LOW: remove N+1 and duplication, centralize validation and error handling, use logging, extract constants, fix naming and dead code.
   If a fix necessarily changes the external behavior (e.g. no longer returning `senha`, removing `/admin/query`), list it explicitly in the final output.
5. **Validate**:
   - the application boots without errors;
   - every original endpoint recorded in the baseline still responds with the same status code and compatible response shape (exceptions: the intentional behavior changes listed above);
   - **CRITICAL checklist, proven by running the app, not by reading code**: for each checkbox, make a real request and record the result. Security fixes need a negative test: for every protected route call it anonymously (expect 401), as a freshly self-registered non-privileged account (expect 403), and as the privileged account (expect 2xx); try the privilege-escalation payload (e.g. `PUT /users/<id> {"role": "admin"}` as a regular user) and expect 403; try a weak password and expect 400; confirm no response contains a password hash or secret. If sign-up is open, the "regular account" must come from that sign-up;
   - **Secrets, proven by running the app** (use a clean environment for each run, e.g. `env -i` on POSIX or `Remove-Item Env:NAME` in PowerShell, and restore afterwards):
     - unset each required secret, one at a time, and start the app: expect a non-zero exit, and the error must name the variable;
     - set each required secret to a placeholder (`change-me`, `dev-only-change-me`): expect the same failure;
     - set real values: expect the app to boot and respond on `/health` or an equivalent route;
     - if seed passwords are generated, run the seed twice and confirm the passwords differ and that the database holds only hashes;
     - search the new code for literal secrets and seed passwords, using the values quoted in the findings (e.g. `admin123`, `123456`, `change-me`, `pk_live_`, `dev-only-change-me`) and the patterns `os.environ.get(` and `process.env.`: expect zero matches that are fallbacks;
   - re-run the Phase 2 catalog against the new code and confirm no anti-pattern remains. If any remains, do NOT claim zero: list what is left and why.
6. **Fix and re-validate** until validation passes, or report exactly what fails.
7. **Final audit of the report**: re-read each CRITICAL and HIGH `Recommendation:` word by word against the new code and list any clause not implemented under `## Validation` with `✗`. Update the project README (auth rules, roles, credentials, new env vars, which ones are required) and `.env.example` so docs match the behavior.
8. Print the output below.

### Output format

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<tree of the new structure, with the real file names created>

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Every CRITICAL Recommendation applied in full (401/403/2xx checks run)
  ✓ Required secrets fail at boot when missing or placeholder; no literal secret or seed-password defaults
  ✓ Zero anti-patterns remaining
================================
```

Use `✗` instead of `✓` for any check that failed, and add one line under it explaining the failure or what remains. Optionally add a `## Behavior changes` section before `## Validation` listing intentional contract changes.

### Rules

- Never start without the user's confirmation from Phase 2.
- Only print `✓` for checks you actually ran and observed passing; never assume.
- Apply each CRITICAL Recommendation **in full**: every clause and every endpoint it mentions. Doing the easy half (authentication) and skipping the rest (authorization, minimum password length) is a defect in this phase.
- Authorization is separate from authentication. Never ship a destructive endpoint guarded only by "is logged in" when the report asks for admin/owner, especially when sign-up is public.
- Preserve every original endpoint (URL, method); report any intentional change explicitly.
- A required secret that is missing must stop the boot (non-zero exit, message naming the variable). Changing that behavior is a `## Behavior changes` item, and the README must say which variables are required.
- Never leave a literal secret, placeholder or known seed password as a default, including values named "dev" or "example". Their presence in a report finding means the finding is not fixed.
- Do not delete the original files until the new structure is validated; remove them afterward so no dead duplicate code remains.
- The structure tree must reflect the files actually created, not the reference example.
