================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 6 | HIGH: 7 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] SQL Injection
File: models.py:28, 48-49, 58-60, 68, 92, 110, 127-128, 140, 149-150, 155, 158-160, 163-165, 174, 188, 192, 220, 224, 280, 291-297; app.py:69
Description: Todas as queries de models.py são montadas por concatenação de strings com valores vindos da requisição (id, nome, email, senha, termo de busca, categoria, status, itens do pedido). Além disso, `/admin/query` executa SQL arbitrário enviado pelo cliente (app.py:69).
Impact: `POST /login` com email `' OR '1'='1' --` autentica sem senha; `GET /produtos/busca?q=' UNION SELECT ...` extrai a tabela de usuários; qualquer campo permite DROP/DELETE.
Recommendation: Usar queries parametrizadas (`?` + tupla de parâmetros) em toda a camada de models; remover o executor de SQL arbitrário (playbook: parameterized queries).

### [CRITICAL] Hardcoded credentials/secrets
File: app.py:7; controllers.py:289; database.py:76-78
Description: `SECRET_KEY = "minha-chave-super-secreta-123"` fixo no código e repetido em controllers.py:289; senhas de seed legíveis ("admin123", "123456", "senha123") no código-fonte.
Impact: Quem tem acesso ao repositório pode forjar sessões/tokens e logar como admin.
Recommendation: Ler segredos de variáveis de ambiente via módulo `config/settings.py`; seeds sem senha em texto plano (hash gerado em runtime).

### [CRITICAL] Sensitive data exposure
File: controllers.py:285-289; models.py:83, 99; controllers.py:132, 140
Description: `/health` devolve `secret_key`, `db_path` e `debug`. `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `senha` de cada usuário.
Impact: `curl /health` vaza a chave secreta; `curl /usuarios` vaza todas as senhas.
Recommendation: Remover segredos/config do `/health`; serializar usuários sem `senha` (DTO explícito).

### [CRITICAL] Unprotected admin / destructive endpoints
File: app.py:47-57, 59-78
Description: `POST /admin/reset-db` apaga todas as tabelas e `POST /admin/query` executa qualquer SQL, ambos sem autenticação.
Impact: Qualquer cliente anônimo pode apagar ou ler todo o banco com uma única requisição.
Recommendation: Remover `/admin/query`; proteger `/admin/reset-db` com autenticação de admin e habilitar apenas fora de produção.

### [CRITICAL] Plaintext passwords
File: models.py:110, 128; database.py:31, 76-78
Description: Senhas gravadas em texto plano e comparadas via `senha = '...'` no SQL.
Impact: Vazamento do banco (ou do `/usuarios`) expõe todas as credenciais imediatamente.
Recommendation: Hash com `werkzeug.security.generate_password_hash` / `check_password_hash`; buscar usuário por email e verificar o hash.

### [CRITICAL] God Class / God File
File: app.py:47-78; controllers.py:264-290; models.py:1-314
Description: app.py mistura bootstrap, rotas, config e SQL direto em handlers (admin). controllers.py:264-290 executa SQL no `health_check`. models.py (314 linhas) concentra produtos, usuários, pedidos e relatórios, incluindo regras de negócio.
Impact: Sem separação de responsabilidades; impossível testar ou evoluir um domínio isoladamente.
Recommendation: Estrutura MVC (config/, models/, controllers/, views/routes, middlewares/) com um módulo por domínio.

### [HIGH] Debug enabled / insecure configuration
File: app.py:8, 9, 88; controllers.py:286-288
Description: `DEBUG = True` e `app.run(host="0.0.0.0", debug=True)` fixos; `CORS(app)` liberado para todas as origens; `/health` reporta "ambiente: producao" com debug ligado.
Impact: Debugger Werkzeug interativo exposto na rede permite execução remota de código.
Recommendation: Config por ambiente (`DEBUG` off por padrão, host/porta via env); restringir CORS.

### [HIGH] Missing authentication / authorization
File: app.py:11-30, 47-78; controllers.py:167-183
Description: Nenhuma rota exige autenticação; `login` não devolve token/sessão; o campo `tipo` (admin/cliente) nunca é verificado.
Impact: Qualquer um cria/edita/deleta produtos, lê pedidos de qualquer usuário e muda status de pedidos.
Recommendation: Emitir token no login e criar middleware/decorator de autenticação e autorização por `tipo`.

### [HIGH] Business logic in Controller / Model
File: controllers.py:43-54, 74-90, 242-250; models.py:137-146, 256-262
Description: Regras de validação de domínio e transição de status em controllers; cálculo de total/estoque e faixas de desconto do relatório dentro de models.
Impact: Regras só testáveis com Flask/DB; mudanças de regra espalhadas em duas camadas.
Recommendation: Extrair regras para services; controllers só tratam HTTP; models só persistência.

### [HIGH] Global mutable state
File: database.py:4-10, 86
Description: `db_connection` global compartilhada entre todas as requisições (`check_same_thread=False`), criada lazy com `global`.
Impact: Condições de corrida e transações entrelaçadas entre requests concorrentes.
Recommendation: Conexão por requisição (`flask.g` + teardown) via factory.

### [HIGH] Tight coupling / no dependency injection
File: controllers.py:2-3, 266; app.py:4, 49, 66; models.py:1, 5, 25, ...
Description: Controllers e app.py importam e chamam `get_db()` diretamente; todos os models obtêm a conexão do singleton.
Impact: Impossível trocar o banco ou injetar um mock nos testes.
Recommendation: Models recebem a conexão (ou repositório) por injeção; composição em app factory.

### [HIGH] Non-atomic operations
File: models.py:133-169, 275-283
Description: `criar_pedido` faz check-then-update de estoque sem transação nem `rollback`; retornos antecipados e exceções deixam estado parcial; `atualizar_status_pedido` não verifica se o pedido existe.
Impact: Duas requisições simultâneas podem vender estoque inexistente; falha no meio deixa pedido sem itens.
Recommendation: Transação única com `try/except` + `rollback` e UPDATE condicional de estoque.

### [HIGH] Side effects with no implementation
File: controllers.py:208-210, 247-250
Description: Envio de email/SMS/push e "Devolver estoque" apenas imprimem mensagens; ao cancelar pedido o estoque não é devolvido.
Impact: Cancelamentos corrompem o estoque; notificações nunca são enviadas.
Recommendation: Implementar devolução de estoque no cancelamento (transacional) e isolar notificações em serviço com logging.

### [MEDIUM] N+1 queries
File: models.py:187-199, 219-231
Description: Para cada pedido consulta os itens e, para cada item, consulta o produto (3 níveis de cursor).
Impact: Número de queries cresce com pedidos × itens.
Recommendation: Um JOIN (pedidos/itens/produtos) agrupado em memória.

### [MEDIUM] Code duplication
File: models.py:10-21, 31-40, 79-86, 95-102, 177-199, 209-231, 304-313; controllers.py:30-50, 74-90
Description: Mapeamento row→dict repetido 7 vezes; `get_pedidos_usuario` e `get_todos_pedidos` copiados; validação de produto duplicada entre criar e atualizar.
Impact: Correções precisam ser replicadas em vários pontos.
Recommendation: Funções de serialização únicas e validação centralizada.

### [MEDIUM] Missing input validation
File: controllers.py:43-46, 119-121, 169-171, 195-201, 239-243; models.py:140-144
Description: `preco`/`estoque` sem checagem de tipo (string causa TypeError → 500); `float()` em query params sem tratamento; `request.get_json()` possivelmente `None` em login e status; itens sem `produto_id`/`quantidade` validados; quantidade negativa aceita; usuário do pedido não verificado; email sem formato/unicidade.
Impact: Entradas inválidas resultam em 500 ou dados inconsistentes (ex.: quantidade negativa aumenta estoque).
Recommendation: Camada de validação central retornando 400 com mensagens claras.

### [MEDIUM] Leaky / repeated error handling
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78
Description: Mesmo `try/except Exception` em todos os handlers devolvendo `str(e)` ao cliente.
Impact: Vaza detalhes internos (SQL, caminhos) e duplica código.
Recommendation: Error handler global (middleware) com mensagens genéricas e log interno.

### [MEDIUM] Weak schema
File: database.py:14-52
Description: Sem `NOT NULL`, `UNIQUE` (email), `FOREIGN KEY` ou índices; `PRAGMA foreign_keys` nunca habilitado.
Impact: Emails duplicados, pedidos órfãos e itens apontando para produtos inexistentes.
Recommendation: Constraints e FKs no DDL, `PRAGMA foreign_keys=ON`, índice em `pedidos.usuario_id`.

### [LOW] print() instead of logging
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Description: Logs via `print`, sem níveis; email de usuários nos logs (161, 179, 182).
Impact: Sem controle de nível/formato e PII em logs.
Recommendation: Módulo `logging` configurado centralmente.

### [LOW] Magic numbers / strings
File: controllers.py:52, 242, 49; models.py:257-262; app.py:7, 85, 88
Description: Categorias válidas, status de pedido, limites de nome e faixas/percentuais de desconto (10000/0.1, 5000/0.05, 1000/0.02), porta e versão como literais.
Impact: Difícil localizar e alterar regras.
Recommendation: Constantes nomeadas em módulo de config/constantes.

### [LOW] Poor naming
File: controllers.py:14, 24-56, 64, 98, 136, 160; models.py:24, 54, 65, 89, 187, 191, 219, 223
Description: Parâmetro/variável `id` sombreia builtin; `cursor2`/`cursor3`; prefixos inconsistentes (`get_` vs `listar_`/`buscar_`) e `get_produto_por_id` vs `buscar_produto`.
Impact: Legibilidade e risco de bugs de shadowing.
Recommendation: Renomear (`produto_id`, `itens_cursor`) e padronizar nomenclatura.

### [LOW] Dead code and style inconsistency
File: models.py:2; database.py:2; app.py:11-30, 32, 47, 59
Description: `import sqlite3` (models) e `import os` (database) não usados; estilos de roteamento misturados (`add_url_rule` e `@app.route`).
Impact: Ruído e inconsistência.
Recommendation: Remover imports mortos; usar Blueprints de forma uniforme.

Deprecated APIs: none found for Flask 3.1.1

================================
Total: 22 findings
================================
