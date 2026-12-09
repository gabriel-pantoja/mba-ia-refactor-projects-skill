# code-smells-project

API de E-commerce em Python/Flask, refatorada para MVC (desafio `refactor-arch`).

## Como rodar

```bash
pip install -r requirements.txt
python -m src.app
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado no primeiro boot, com produtos e usuários de exemplo (apague um `loja.db` antigo: o schema ganhou constraints).

## Configuração (variáveis de ambiente)

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `SECRET_KEY` | aleatória a cada boot | Assina os tokens de login |
| `FLASK_DEBUG` | `0` | `1` habilita debug e `POST /admin/reset-db` |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Endereço do servidor |
| `DB_PATH` | `loja.db` | Arquivo SQLite |
| `CORS_ORIGINS` | vazio | Origens permitidas, separadas por vírgula (vazio = CORS desligado) |
| `SEED_ADMIN_PASSWORD` / `SEED_USER_PASSWORD` | valores de desenvolvimento | Senhas dos usuários de exemplo |

## Autenticação

`POST /login` devolve `token`; envie `Authorization: Bearer <token>`. Rotas de escrita em produtos, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `/relatorios/vendas` e `/admin/reset-db` exigem usuário `admin`; `POST /pedidos`, `GET /usuarios/<id>` e `GET /pedidos/usuario/<id>` exigem o próprio usuário (ou admin).

## Estrutura

`src/config` (settings) · `src/models` (SQL parametrizado) · `src/services` (regras de negócio) · `src/controllers` (HTTP + validação) · `src/views/routes.py` (rotas) · `src/middlewares` (auth, erros) · `src/app.py` (composition root).
