# task-manager-api

API de Task Manager em Python/Flask, organizada em MVC (`src/`).

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env        # defina SECRET_KEY
python -m src.seed          # popula o banco (usuários, categorias, tasks)
python -m src.app           # http://127.0.0.1:5000
```

## Estrutura

```
src/
├── app.py            # composition root (create_app)
├── config/           # settings (env) e constants
├── models/           # schema SQLAlchemy
├── repositories/     # acesso a dados
├── services/         # regras de negócio e validação
├── controllers/      # entrada/saída HTTP
├── views/routes.py   # URL -> controller
├── middlewares/      # auth e error handler
└── seed.py
```

## Autenticação

`POST /login` devolve um token assinado; envie `Authorization: Bearer <token>`.
Exigem autenticação: `DELETE /tasks/<id>`, `DELETE /categories/<id>`, `PUT /users/<id>`
(admin para outros usuários, `role` e `active`), `DELETE /users/<id>` (admin).
Criar usuário com `role` diferente de `user` exige token de admin.

Usuários do seed: `joao@email.com`/`1234` (admin), `maria@email.com`/`abcd`, `pedro@email.com`/`pass`.
