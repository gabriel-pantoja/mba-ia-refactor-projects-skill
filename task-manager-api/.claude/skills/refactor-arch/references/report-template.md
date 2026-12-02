# Audit Report Template (Phase 2)

The audit report is saved to `reports/audit-<project-name>.md` at the repository root (create `reports/` if needed; `<project-name>` is the project directory name).

## Template

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <project-name>
Stack:   <language> + <framework> <version>
Files:   <N> analyzed | ~<L> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [<SEVERITY>] <Anti-pattern name>
File: <file>:<line or range>[, <more lines>][; <other file>:<lines>]
Description: <what was found, concretely>
Impact: <consequence for security, maintenance, tests, or performance>
Recommendation: <how to fix>

(... one block per finding ...)

Deprecated APIs: <none found for <framework version> | see findings above>

================================
Total: <N> findings
================================
```

## Field rules

| Field | Rule |
|-------|------|
| Project | Project directory name |
| Stack | Language + framework (+ version) from Phase 1 |
| Files | Number of source files analyzed + approximate total lines (`wc -l`) |
| Summary | Counts per severity; must equal the number of blocks of each severity |
| Heading | `### [CRITICAL\|HIGH\|MEDIUM\|LOW] <Anti-pattern name>` using catalog names |
| File | `file:line`, `file:start-end`, or comma-separated list; `;` separates files. Every line must be verified in the code |
| Description | Concrete: what, where, how (mention function names/endpoints) |
| Impact | Real consequence, ideally with a one-line attack/failure example |
| Recommendation | Actionable fix pointing to the playbook pattern |
| Total | Equals the number of finding blocks |

## Ordering and quality

- Order: CRITICAL → HIGH → MEDIUM → LOW. Within a severity, put the most impactful first.
- At least 5 findings when the code supports them; never invent findings to reach a number.
- Labels and severities in English; Description/Impact/Recommendation in the user's language.

## Example block

```
### [CRITICAL] Hardcoded credentials/secrets
File: app.py:7; controllers.py:289
Description: SECRET_KEY fixed in code ('minha-chave-super-secreta-123') and also returned by /health.
Impact: Anyone with repository access can forge signed sessions/tokens.
Recommendation: Read the secret from an environment variable via config module; never return it in responses.
```

## Confirmation message (end of Phase 2)

```
Audit complete: <n> findings (CRITICAL <n> | HIGH <n> | MEDIUM <n> | LOW <n>).
Report saved to reports/audit-<project-name>.md

Proceed to Phase 3 (MVC refactoring)? This will modify project files. [y/N]
```

Stop and wait for an explicit yes.
