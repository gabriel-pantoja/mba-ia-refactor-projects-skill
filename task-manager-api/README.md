# task-manager-api

API de Task Manager em Python/Flask, organizada em MVC (`src/`).

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env                       # defina SECRET_KEY (obrigatória, exceto com DEBUG=true)
flask --app src.app db upgrade             # cria/atualiza o schema (migrations/)
DEBUG=true python -m src.seed              # opcional: dados de exemplo (APAGA os dados existentes)
python -m src.app                          # http://127.0.0.1:5000
pytest                                     # testes
```

Bancos criados antes das migrations (via `create_all`): rode `flask --app src.app db stamp head`
só se o schema já tiver os constraints novos; caso contrário recrie o banco.

## Estrutura

```
src/
├── app.py            # composition root (create_app)
├── config/           # settings (env) e constants
├── models/           # schema SQLAlchemy
├── repositories/     # acesso a dados
├── services/         # regras de negócio, validação, auth, notificações
├── controllers/      # entrada/saída HTTP
├── views/routes.py   # URL -> controller (+ regras de acesso por rota)
├── middlewares/      # auth, rate limit e error handler
└── seed.py
migrations/           # Alembic (Flask-Migrate)
tests/                # pytest
```

## Autenticação e autorização

`POST /login` devolve um token assinado; envie `Authorization: Bearer <token>`.
`/login` tem rate limit (10/min por IP e por email).

| Acesso | Rotas |
|--------|-------|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users` (cadastro; `role` ≠ `user` exige token de admin) |
| admin | `GET /users`, `DELETE /users/<id>`, `DELETE /tasks/<id>`, `DELETE /categories/<id>` |
| admin ou manager | `POST/PUT /categories`, `GET /reports/summary` |
| o próprio usuário ou admin | `GET /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>`, `PUT /users/<id>` (`role`/`active` só admin) |
| autenticado | demais rotas de `/tasks` e `GET /categories`; `PUT /tasks/<id>` só para o responsável pela task, admin/manager (tasks sem responsável: qualquer autenticado) |

Regras extras: senha mínima de 8 caracteres; o último admin ativo não pode ser removido, desativado ou rebaixado.
Listagens aceitam `?limit=` (padrão 100, máx. 500) e `?offset=`.

## Configuração (.env)

`SECRET_KEY` (obrigatória fora de DEBUG), `DEBUG`, `HOST`, `PORT`, `DATABASE_URI`,
`CORS_ORIGINS` (lista separada por vírgula; vazio = CORS desligado), `TOKEN_MAX_AGE_SECONDS`,
`RATELIMIT_ENABLED`, `SMTP_*` (opcional), `SEED_ADMIN_PASSWORD` / `SEED_USER_PASSWORD`.

## Seed

`python -m src.seed` só roda com `DEBUG=true` (ou `--force`). Contas: `joao@email.com` (admin),
`maria@email.com` (user), `pedro@email.com` (manager). As senhas vêm de `SEED_ADMIN_PASSWORD` /
`SEED_USER_PASSWORD` ou são geradas aleatoriamente e exibidas no log uma única vez.
