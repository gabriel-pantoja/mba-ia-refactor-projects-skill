# Análise Manual

Análise feita lendo o código de cada projeto antes de criar a skill. Todas as linhas citadas foram conferidas no código. Escala de severidade: a definida em [Definição de Severidades](#definição-de-severidades).

## Projeto 1 — `code-smells-project` (Python/Flask, API de E-commerce)

Arquitetura: 4 arquivos (`app.py`, `controllers.py`, `models.py`, `database.py`, 780 linhas). Há camadas só no nome: `models.py` mistura SQL, regra de negócio e serialização, e `app.py` executa SQL direto.

| # | Severidade | Problema | Onde | Por que é relevante |
|---|-----------|----------|------|---------------------|
| 1 | CRITICAL | **SQL Injection**: todas as queries são montadas por concatenação de strings | `models.py:28, 47-50, 109-111, 140, 174, 279-281, 289-297` | `POST /login` com `' OR '1'='1' --` autentica sem senha; qualquer dado pode ser lido ou apagado. |
| 2 | CRITICAL | **Credenciais hardcoded e vazadas**: `SECRET_KEY` fixa, devolvida pelo `/health` | `app.py:7`, `controllers.py:285-289` | Segredo no repositório e exposto a qualquer cliente sem autenticação. |
| 3 | CRITICAL | **Endpoints destrutivos sem autenticação**: `/admin/query` executa SQL arbitrário e `/admin/reset-db` apaga tudo | `app.py:47-57, 59-78` | Qualquer cliente de rede destrói ou exfiltra o banco com uma requisição. |
| 4 | CRITICAL | **Senhas em texto puro**, devolvidas em `/usuarios` | `database.py:76-78`, `models.py:83, 99, 110, 128` | Lista as senhas de todos os usuários, incluindo o admin. |
| 5 | HIGH | **Regra de negócio no model/controller** (cálculo de pedido, estoque, faixas de desconto, notificações via `print`) | `models.py:133-169, 256-262`, `controllers.py:208-210, 247-250` | Regras não testáveis sem banco; viola SRP e a separação MVC. |
| 6 | HIGH | **Estado global mutável**: conexão única compartilhada entre threads, schema criado dentro de `get_db()` | `database.py:4-11` | Concorrência insegura; impossível trocar por banco de teste. |
| 7 | HIGH | **Pedido não atômico**: checa e debita estoque em passos separados, sem rollback; cancelar não devolve estoque (só imprime) | `models.py:133-169`, `controllers.py:247-250` | Estoque negativo em pedidos concorrentes; estado inconsistente após falha. |
| 8 | MEDIUM | **N+1 queries** ao listar pedidos (pedido → itens → produto) | `models.py:171-201, 203-233` | Queries crescem com pedidos × itens. |
| 9 | MEDIUM | **Duplicação**: mapeamento row→dict repetido, listagem de pedidos copiada, validação de criar/atualizar produto repetida | `models.py:12-21, 31-40, 304-313`, `controllers.py:28-50, 72-90` | Correções precisam ser replicadas; já há divergência entre criar e atualizar. |
| 10 | MEDIUM | **Validação ausente**: tipo de `preco`, `quantidade` negativa, email sem formato/unicidade, `float()` sem tratamento | `controllers.py:43-46, 118-121, 146-165, 188-206` | Entrada inválida gera 500 ou corrompe o estoque. |
| 11 | LOW | **`print()` no lugar de logging** (inclui email do usuário) | `controllers.py:8, 57, 161, 179, 208-210` | Sem níveis nem controle em produção. |
| 12 | LOW | **Magic numbers/strings**: faixas de desconto, limites de nome, categorias, status | `models.py:257-262`, `controllers.py:47-52, 242` | Difícil de alterar e de entender a intenção. |
| 13 | LOW | **Nomes ruins e código morto**: `id` sombreia builtin, `cursor2`/`cursor3`, `sqlite3` e `os` sem uso | `controllers.py:14, 56`, `models.py:2, 187, 191`, `database.py:2` | Leitura mais difícil. |

## Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

Arquitetura: `God Class`. `AppManager.js` (141 linhas) cria o banco, define todas as rotas, processa pagamento e monta relatório; `utils.js` guarda config, cache global e a "criptografia". Não há controllers, models nem camada de acesso a dados.

| # | Severidade | Problema | Onde | Por que é relevante |
|---|-----------|----------|------|---------------------|
| 1 | CRITICAL | **Credenciais hardcoded**: senha de banco e chave `pk_live_...` do gateway de pagamento no código | `utils.js:2-5` | Chave de produção do gateway exposta no repositório. |
| 2 | CRITICAL | **God Class**: `AppManager` mistura inicialização do banco, seed, roteamento, regras de checkout, pagamento e relatório | `AppManager.js:4-139` | Impossível testar ou evoluir uma parte sem tocar nas outras; violação total de MVC. |
| 3 | CRITICAL | **Número do cartão registrado em log** em texto puro, junto com a chave do gateway | `AppManager.js:45` | Vazamento de dado de pagamento (PCI) em qualquer coletor de logs. |
| 4 | HIGH | **Hash de senha falso**: `badCrypto` repete 2 caracteres do base64 da senha e corta em 10; senha padrão `123456` quando não informada | `utils.js:17-23`, `AppManager.js:68` | Não é hash; senhas triviais de recuperar e previsíveis. |
| 5 | HIGH | **Rotas sem autenticação**: relatório financeiro e `DELETE /api/users/:id` abertos | `AppManager.js:80, 131-137` | Qualquer cliente lê faturamento e apaga usuários. |
| 6 | HIGH | **Checkout não atômico e lógica na rota**: usuário é criado antes do pagamento, matrícula e pagamento são inserts separados, erro do audit log é ignorado; exclusão de usuário deixa matrículas e pagamentos órfãos | `AppManager.js:43-64, 57-61, 131-136` | Falhas deixam dados inconsistentes; regra de negócio presa no callback da rota (callback hell). |
| 7 | HIGH | **Estado global mutável**: `globalCache` e `totalRevenue` exportados e modificados de qualquer lugar | `utils.js:9-15, 25` | Acoplamento oculto e estado compartilhado entre requisições. |
| 8 | MEDIUM | **N+1 e contagem manual de callbacks** no relatório (cursos → matrículas → usuário → pagamento); `err` não é verificado em `enrollments.length` | `AppManager.js:83-127` | Muitas queries por requisição; se uma falhar, lança exceção e a resposta nunca é enviada. |
| 9 | MEDIUM | **Validação e padronização ausentes**: sem validação de email, `c_id` ou `card`; erros respondem texto solto (`"Bad Request"`, `"Erro DB"`) em vez de JSON | `AppManager.js:29-35, 41, 51, 55` | Contrato de erro inconsistente e entrada não validada. |
| 10 | MEDIUM | **Banco `:memory:` e schema sem constraints**: dados somem a cada restart, sem `UNIQUE` em email nem chaves estrangeiras | `AppManager.js:7, 12-16` | Integridade depende só do código; ambiente não reproduzível. |
| 11 | LOW | **Nomes crípticos**: `u`, `e`, `p`, `cid`, `cc`, `enr`; `let` em vez de `const` | `AppManager.js:29-33, 90, 93, 102` | Intenção difícil de ler. |
| 12 | LOW | **Magic strings/numbers**: `'PAID'`/`'DENIED'`, regra "cartão começa com 4", porta 3000, 10000 iterações | `AppManager.js:46`, `utils.js:6, 19` | Regra de aprovação de pagamento escondida num literal. |
| 13 | LOW | **Código morto e logging por `console.log`**: `totalRevenue` importado e nunca usado, `dbUser`/`dbPass`/`smtpUser` sem uso | `AppManager.js:2, 45`, `utils.js:2-5, 10, 13` | Ruído e configuração enganosa. |

## Projeto 3 — `task-manager-api` (Python/Flask, API de Task Manager)

Arquitetura: já tem separação parcial (`models/`, `routes/`, `services/`, `utils/` e Blueprints), mas a camada existe sem ser usada. Os handlers das rotas carregam validação, regra de negócio e serialização, e há código pronto que nenhuma rota chama. Não há camada de controllers nem de services de verdade.

| # | Severidade | Problema | Onde | Por que é relevante |
|---|-----------|----------|------|---------------------|
| 1 | CRITICAL | **Credenciais hardcoded**: `SECRET_KEY` e senha SMTP no código | `app.py:13`, `services/notification_service.py:9-10` | Segredos no repositório. |
| 2 | CRITICAL | **Senha com MD5 sem salt e hash devolvido nas respostas**: `to_dict()` inclui `password` e é usado em GET/POST de usuário e no login | `models/user.py:21, 29, 32`, `routes/user_routes.py:33, 85-86, 209` | MD5 é quebrável em segundos; o hash vaza em várias respostas. |
| 3 | HIGH | **Sem autenticação/autorização e escalada de privilégio**: token falso `fake-jwt-token-<id>`; qualquer cliente cria usuário `admin` ou muda o `role` | `routes/user_routes.py:52, 71-78, 119-122, 210` | Controle de acesso inexistente; o campo `role` não protege nada. |
| 4 | HIGH | **`debug=True` em `0.0.0.0`** | `app.py:34` | Debugger do Werkzeug exposto na rede. |
| 5 | HIGH | **Lógica de negócio dentro das rotas e camada de domínio ignorada**: cálculo de `overdue` e serialização manual nas rotas, enquanto `Task.is_overdue()`, `Task.to_dict()` e `process_task_data()` existem e não são usados | `routes/task_routes.py:17-59, 71-80`, `models/task.py:23, 50-60`, `utils/helpers.py:57-108` | Violação de MVC; duas implementações da mesma regra que podem divergir. |
| 6 | MEDIUM | **Duplicação**: a regra de "atrasada" aparece 6 vezes e as listas de status 4 vezes | `task_routes.py:30-39, 71-80, 283-287`, `user_routes.py:171-180`, `report_routes.py:33-36, 132-135`; `task_routes.py:110, 177`, `helpers.py:75`, `models/task.py:39` | Mudar a regra exige editar vários arquivos. |
| 7 | MEDIUM | **N+1 queries**: usuário e categoria buscados por tarefa; tarefas buscadas por usuário e contagem por categoria | `task_routes.py:41-57`, `report_routes.py:55-68, 163`, `user_routes.py:22` | Queries crescem linearmente com o volume. |
| 8 | MEDIUM | **`except` genérico e validação fraca**: `except:` sem tipo esconde erros; `priority` sem checagem de tipo, `int()` em parâmetros de busca, corpo `None` em `update_category` | `task_routes.py:62, 113, 182, 261-264`, `user_routes.py:130, 149`, `report_routes.py:186, 197, 207` | Entrada inválida vira 500 ou erro silencioso. |
| 9 | MEDIUM | **APIs deprecated**: `Model.query.get()` (legado no SQLAlchemy 2.x, 16 usos) e `datetime.utcnow()` (22 usos) | `task_routes.py:42, 51, 67`, `models/task.py:15-16, 52` | Geram warnings hoje e quebram em versões futuras. |
| 10 | LOW | **Imports sem uso** | `app.py:7`, `task_routes.py:7`, `user_routes.py:6`, `report_routes.py:8`, `helpers.py:2-7`, `models/task.py:3` | Ruído. |
| 11 | LOW | **Código morto**: `NotificationService` nunca é importado; constantes de `helpers.py` e funções (`format_date`, `calculate_percentage` só importadas) sem uso | `services/notification_service.py:4`, `utils/helpers.py:110-116` | Parece funcionalidade real mas não roda. |
| 12 | LOW | **Magic numbers e `print()`**: limites (3, 200, 4, 1-5), roles e `#000000` literais mesmo com constantes definidas e não usadas; logs com `print` | `user_routes.py:64, 71, 115`, `task_routes.py:96, 99, 113`, `task_routes.py:149, 153, 219, 234` | Valores duplicados e sem logging estruturado. |


---

# Construção da Skill

A skill `refactor-arch` fica em `.claude/skills/refactor-arch/` e executa 3 fases em sequência: análise, auditoria e refatoração MVC.

## Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                         # fluxo das 3 fases, regras e formato de saída
└── references/
    ├── project-analysis.md          # Fase 1: heurísticas de detecção
    ├── anti-patterns-catalog.md     # Fase 2: catálogo, sinais e severidade
    ├── report-template.md           # Fase 2: formato do relatório
    ├── mvc-guidelines.md            # Fase 3: regras das camadas MVC alvo
    └── refactoring-playbook.md      # Fase 3: transformação por anti-pattern, com código
```

## Decisões de design

- **`SKILL.md` descreve o fluxo e as regras; o conhecimento fica nas referências.** O `SKILL.md` diz o que fazer em cada fase, em que ordem, e qual arquivo ler antes de cada uma. Catálogo, template e padrões de código ficam só nos arquivos de `references/`, para não existirem duas cópias que divergem. Isso foi corrigido durante a construção: a tabela do catálogo e o template do relatório estavam duplicados no `SKILL.md`.
- **Saídas em template fixo.** A Fase 1 (`PHASE 1: PROJECT ANALYSIS`) e a Fase 3 (`PHASE 3: REFACTORING COMPLETE`) têm blocos com rótulos em inglês e valores no idioma do usuário. A Fase 2 grava o relatório em `reports/audit-<projeto>.md` com o formato de `report-template.md`.
- **Pausa obrigatória entre as Fases 2 e 3.** A skill termina a Fase 2 com `Proceed to Phase 3? [y/N]` e só segue com um "sim" explícito. Sem isso, a Fase 3 não começa, porque ela altera os arquivos do projeto.
- **Fases 1 e 2 são somente leitura.** A única escrita da Fase 2 é o relatório.
- **Evidência antes de afirmar.** Cada finding só cita linhas lidas com numeração (`cat -n`), e na Fase 3 só aparece `✓` para o que foi executado e observado. A Fase 3 faz um baseline dos endpoints antes de mexer e compara depois.
- **Contrato público preservado.** A refatoração mantém URLs, métodos e formato de resposta, salvo mudanças exigidas por um finding (ex.: parar de devolver `senha`). Essas mudanças precisam ser listadas na saída.

## Anti-patterns no catálogo e por quê

O catálogo tem 4 níveis, seguindo a escala de severidade do enunciado, e cada item traz sinais de detecção. Os itens vieram da análise manual dos 3 projetos:

| Severidade | Anti-patterns | Motivo de entrar |
|------------|---------------|------------------|
| CRITICAL | SQL Injection, credenciais hardcoded, exposição de dados sensíveis, endpoints administrativos sem proteção, senha em texto puro, God Class/File | Apareceram nos 3 projetos e têm impacto direto de segurança ou de arquitetura. |
| HIGH | Debug ligado, falta de autenticação/autorização, lógica de negócio em controller/model, estado global mutável, acoplamento sem DI, operações não atômicas, efeito colateral só impresso | Dificultam testar e manter; vários causam bugs reais (estoque, pedidos órfãos). |
| MEDIUM | N+1, duplicação, validação ausente, tratamento de erro repetido e vazando `str(e)`, schema fraco, **APIs deprecated**, middleware mal usado | Aparecem como padrão em quase todo handler. APIs deprecated entraram por causa do `task-manager-api` (`query.get`, `utcnow`). |
| LOW | `print` no lugar de logging, magic numbers, nomes ruins, código morto | Baixo risco, mas são a maior parte dos achados em volume. |

## Como a skill é agnóstica de tecnologia

- **Detecção por evidência, não por linguagem fixa.** `project-analysis.md` mapeia manifestos (`requirements.txt`, `package.json`, `pom.xml`, `go.mod`...) e imports a linguagem, framework, banco e ORM. Para o framework, confirma a versão do manifesto com os imports reais.
- **Catálogo por sinais genéricos.** Cada anti-pattern é descrito pelo que se vê no código (concatenação de string em query, `execute` dentro de loop, variável global de conexão), com exemplos em Python e Node. Por isso o mesmo item de N+1 ou de estado global é reconhecido em Flask e em Express.
- **Classificação da arquitetura por responsabilidades.** A skill marca onde ficam rotas, regras, acesso a dados e configuração em cada arquivo, em vez de assumir uma estrutura de pastas. Isso permite tratar um monolito (God Class), uma estrutura só nominal e uma camada ignorada de formas diferentes.
- **MVC descrito por papéis.** `mvc-guidelines.md` define a responsabilidade de cada camada e a regra de dependência, com equivalentes para Flask, Express e Spring.

**Limitação conhecida:** os exemplos de código do `refactoring-playbook.md` são em Python/Flask com `sqlite3`, e só alguns itens citam equivalentes em Node. Em outras stacks, a skill precisa adaptar o padrão, não copiar o código.

## Desafios encontrados

| Desafio | Como foi resolvido |
|---------|--------------------|
| O exemplo de saída do enunciado não bate com o código real: dizia "sem separação de camadas" e `app.py:8` para o `SECRET_KEY`, mas o projeto tem `controllers.py`/`models.py` e a chave está em `app.py:7`. | A skill manda ler o código e não deduzir a arquitetura pelo nome dos arquivos, e exige linhas verificadas. A classificação passou a incluir "camadas só nominais". |
| Catálogo e template existiam no `SKILL.md` e nas referências. | O `SKILL.md` aponta para as referências; só elas guardam o conteúdo. |
| O checklist pedia detecção de APIs deprecated, mas a skill não tinha esse item. | Entrou no catálogo, com a regra de registrar `none found` quando não houver. |
| Corrigir os achados CRITICAL muda a API (ex.: remover `/admin/query`, não devolver `senha`). | A Fase 3 preserva o contrato por padrão e exige listar cada mudança intencional na saída. |
| Risco de a Fase 3 declarar sucesso sem testar. | A skill só imprime `✓` para checagens executadas; o `✗` vem com explicação, e "Zero anti-patterns" exige reauditar o código novo. |

---

# Resultados

> Os números de findings vêm dos relatórios em `reports/`. As validações de boot e de endpoints foram executadas na revisão final deste README (bancos temporários e portas separadas, sem alterar os projetos). Ressalva: não reexecutei a skill do zero; validei o código refatorado que está no repositório.

## Resumo das auditorias

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---------|----------|------|--------|-----|-------|-----------|
| 1 — `code-smells-project` | 6 | 7 | 5 | 4 | 22 | `reports/audit-code-smells-project.md` |
| 2 — `ecommerce-api-legacy` | 5 | 4 | 4 | 4 | 17 | `reports/audit-ecommerce-api-legacy.md` |
| 3 — `task-manager-api` | 4 | 5 | 7 | 4 | 20 | `reports/audit-task-manager-api.md` |

Os 3 relatórios têm os findings ordenados de CRITICAL a LOW e registram a checagem de APIs deprecated. A soma por severidade bate com o total em cada um.

## Comparação antes/depois da estrutura

**Projeto 1 — `code-smells-project`**

| Antes | Depois |
|-------|--------|
| `app.py`, `controllers.py`, `models.py`, `database.py` (4 arquivos planos, SQL em rota e regra de negócio no model) | `src/` com `config/settings.py`, `models/` (database, produto, usuario, pedido, seed), `services/` (produto, usuario, pedido, auth, admin, notification), `controllers/` (+ `validators.py`), `views/routes.py`, `middlewares/` (auth, error_handler), `errors.py`, `app.py` |

**Projeto 2 — `ecommerce-api-legacy`**

| Antes | Depois |
|-------|--------|
| `src/app.js`, `src/AppManager.js` (God Class), `src/utils.js` (config, cache global, "criptografia") | `src/` com `config/settings.js`, `database/` (connection, schema), `models/` (user, course, enrollment, payment, auditLog, report), `services/` (checkout, payment gateway, password, report, user), `controllers/` (checkout, admin, user), `routes/index.js`, `middlewares/` (adminAuth, asyncHandler, errorHandler), `utils/` (errors, logger), `app.js` |

**Projeto 3 — `task-manager-api`**

| Antes | Depois |
|-------|--------|
| `models/`, `routes/` (com lógica), `services/` e `utils/`, mas a camada de domínio ignorada pelas rotas | `src/` com `config/` (settings, constants), `models/`, `repositories/` (task, user, category), `services/` (task, user, category, report, auth, validation, notification), `controllers/` (+ `serializers.py`), `views/routes.py`, `middlewares/` (auth, error_handler), `errors.py`, `utils/clock.py`, `app.py` (com `.env.example`) |

A skill se adaptou ao nível de organização: no projeto 2 desfez o God Class; no projeto 3 moveu a lógica das rotas para services e repositories, em vez de criar tudo do zero.

## Checklist de validação

Resultado da verificação que fiz no código atual do repositório:

| Item | P1 | P2 | P3 |
|------|----|----|----|
| Fase 1: linguagem, framework, domínio e nº de arquivos corretos | ✓ | ✓ (relatório: Node.js + Express 4.18.2, 3 arquivos) | ✓ (relatório: Flask 3.0.0, 15 arquivos) |
| Fase 2: template, ordem por severidade, mínimo de 5 findings | ✓ (22) | ✓ (17) | ✓ (20) |
| Fase 2: APIs deprecated registradas | ✓ | ✓ | ✓ |
| Fase 2: pausa de confirmação antes da Fase 3 | definida na skill; não verificável a partir dos arquivos | idem | idem |
| Fase 3: estrutura MVC (config, models, views/routes, controllers, error handler, entry point) | ✓ | ✓ | ✓ |
| Fase 3: configuração fora do código (sem segredos hardcoded) | ✓ `settings.py` lê do ambiente | ✓ `settings.js` lê do ambiente | ✓ `settings.py` + `.env.example` |
| Fase 3: aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Fase 3: endpoints originais respondem | ✓ (todos, 200/201) | ✓ (checkout, relatório, delete) | ✓ (todos, 200/201) |
| Fase 3: "Zero anti-patterns remaining" | não reauditado por mim | não reauditado por mim | não reauditado por mim |

## Logs mostrando as aplicações rodando

Bancos temporários, portas 5101 a 5103, `SECRET_KEY`/`ADMIN_TOKEN` de teste. Nenhum `traceback` ou erro nos logs dos 3 apps.

**Projeto 1** (`python -m src.app`):
```
INFO __main__: Servidor em http://127.0.0.1:5101
GET /health -> 200 {"counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","status":"ok","versao":"1.0.0"}
GET /produtos, /produtos/1, /produtos/busca?q=mouse -> 200
GET /usuarios, /pedidos, /relatorios/vendas (token admin) -> 200
POST /produtos (admin) -> 201 | PUT /produtos/1 -> 200 | DELETE /produtos/11 -> 200 | POST /usuarios -> 201
POST /login com payload de SQL Injection -> 401
GET /usuarios sem token -> 401 | POST /admin/query -> 404
Pedido de 3 unidades: estoque 50 -> 47; cancelar o pedido: estoque volta a 50
POST /produtos {"preco":"abc"} -> 400 {"erro":"Preço deve ser numérico"}
```

**Projeto 2** (`node src/app.js`):
```
[INFO] Frankenstein LMS rodando na porta 5102...
POST /api/checkout (cartão 4...)  -> 200 {"msg":"Sucesso","enrollment_id":2}
POST /api/checkout (cartão 5...)  -> 400 Pagamento recusado
POST /api/checkout {"usr":"x"}    -> 400 Bad Request
GET /api/admin/financial-report sem token -> 401 | com token -> 200 (receita por curso)
DELETE /api/users/1 sem token -> 401 | com token -> 200 "Usuário deletado com suas matrículas e pagamentos."
número do cartão no log: 0 ocorrências
```

**Projeto 3** (`python -m src.seed` e `python -m src.app`):
```
INFO __main__: Seed complete: 3 users, 4 categories, 10 tasks
GET /, /health, /tasks, /tasks/1, /tasks/search?q=bug, /tasks/stats, /users, /users/1,
    /users/1/tasks, /reports/summary, /reports/user/1, /categories -> 200
POST /tasks -> 201 | PUT /tasks/1 -> 200 | POST /categories -> 201
POST /tasks {"priority":"abc"} -> 400
DELETE /tasks/1 sem token -> 401 | com token -> 200
POST /users {"role":"admin"} sem autenticação -> 403
resposta de /login e /users/1 sem o campo password
```

## Mudanças de comportamento da API (intencionais)

A refatoração corrige achados CRITICAL e por isso muda o contrato em alguns pontos:

- **Projeto 1:** rotas de escrita, `/usuarios`, `/pedidos` e `/relatorios/vendas` passam a exigir `Authorization: Bearer <token>` (obtido em `/login`); `/admin/query` foi removido (404); `senha` não é mais devolvida.
- **Projeto 2:** relatório financeiro e `DELETE /api/users/:id` exigem `ADMIN_TOKEN`; sem a variável configurada, respondem 503; o número do cartão não é mais logado.
- **Projeto 3:** `DELETE` de task, `PUT /users/:id` e `DELETE /users/:id` exigem token; criar usuário com `role` de admin sem ser admin retorna 403; o hash da senha não aparece mais nas respostas.

## Como a skill se comportou em stacks diferentes

- **Flask sem camadas (projeto 1):** o relatório trouxe 22 findings, mais do que a análise manual (13), porque a skill agrupa ocorrências por padrão e varre todos os arquivos. A Fase 3 criou a camada de services, que não existia.
- **Express com God Class (projeto 2):** o mesmo catálogo funcionou em JavaScript. Os sinais genéricos (callbacks aninhados, estado global em `utils.js`, N+1 em callbacks) foram reconhecidos sem regras específicas de Node.
- **Flask parcialmente organizado (projeto 3):** a skill reconheceu a camada de domínio ignorada pelas rotas (achado com mais MEDIUMs: 7) e criou `repositories/` e `services/` em cima do que já existia.
- **Limite observado:** o `refactoring-playbook.md` tem exemplos em Python/Flask; para Node, a skill adaptou o padrão ao estilo do código (middlewares e `asyncHandler`) em vez de copiar o exemplo.

---

# Como Executar

## Pré-requisitos

- [Claude Code](https://docs.claude.com/en/docs/claude-code) instalado e autenticado.
- Python 3.10+ e `pip` para os projetos 1 e 3; Node.js 18+ e `npm` para o projeto 2.
- Repositório com árvore de trabalho limpa (`git status`), para poder reverter a Fase 3.

## Executar a skill em cada projeto

A skill está em `.claude/skills/refactor-arch/` dentro dos 3 projetos (cópias idênticas).

```bash
# Projeto 1 — Python/Flask
cd code-smells-project
claude "/refactor-arch"

# Projeto 2 — Node.js/Express
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3 — Python/Flask
cd ../task-manager-api
claude "/refactor-arch"
```

Fluxo: a skill imprime a Fase 1, grava o relatório da Fase 2 em `reports/` e pergunta `Proceed to Phase 3? [y/N]`. Responda `y` só depois de revisar o relatório.

## Como validar que a refatoração funcionou

1. **Subir cada aplicação** (deve iniciar sem traceback):
   ```bash
   # Projeto 1
   cd code-smells-project && pip install -r requirements.txt && python -m src.app            # :5000
   # Projeto 2
   cd ecommerce-api-legacy && npm install && ADMIN_TOKEN=meu-token npm start                 # :3000
   # Projeto 3
   cd task-manager-api && pip install -r requirements.txt && cp .env.example .env            # defina SECRET_KEY
   python -m src.seed && python -m src.app                                                    # :5000
   ```
2. **Chamar os endpoints originais** e comparar com o comportamento anterior (as rotas continuam as mesmas; as protegidas agora pedem token, ver "Mudanças de comportamento"):
   ```bash
   curl -s localhost:5000/health                                   # projetos 1 e 3
   curl -s localhost:5000/produtos                                 # projeto 1
   curl -s localhost:5000/tasks                                    # projeto 3
   curl -s -H "Authorization: Bearer meu-token" localhost:3000/api/admin/financial-report   # projeto 2 (ver api.http)
   ```
3. **Conferir as correções**: payload de SQL Injection no `/login` retorna 401, entrada inválida retorna 400 e não 500, rotas protegidas sem token retornam 401, e nenhuma resposta traz `senha`/`password` ou `secret_key`.
4. **Reauditar**: rodar a Fase 2 de novo no código novo e conferir que os anti-patterns corrigidos não aparecem mais.
5. **Revisar a saída da Fase 3**: cada `✓` precisa corresponder a algo executado de fato, e as mudanças de contrato precisam estar listadas.
