# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Estrutura (MVC)

```
src/
├── app.js            # composition root (wiring + listen)
├── config/           # settings.js (env + constantes)
├── database/         # connection.js (wrapper + transações), schema.js
├── models/           # persistência (queries parametrizadas)
├── services/         # regras de negócio (checkout, relatório, usuários, senha, gateway)
├── controllers/      # entrada/saída HTTP e validação
├── routes/           # URL + método -> controller
├── middlewares/      # adminAuth, errorHandler, asyncHandler
└── utils/            # logger, erros
```

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `PORT` | `3000` | Porta HTTP |
| `DB_PATH` | `:memory:` | Caminho do SQLite |
| `ADMIN_TOKEN` | _(vazio)_ | Token das rotas admin (`Authorization: Bearer <token>`). Sem ele, as rotas retornam 503 |
| `PAYMENT_GATEWAY_KEY` | _(vazio)_ | Chave do gateway de pagamento |
| `SEED_DATA` | `1` | `0` desativa os dados iniciais |
| `SEED_USER_PASSWORD` | aleatória | Senha do usuário seed |
| `LOG_LEVEL` | `info` | `error`, `warn`, `info`, `debug` |

Rotas protegidas: `GET /api/admin/financial-report` e `DELETE /api/users/:id`.
