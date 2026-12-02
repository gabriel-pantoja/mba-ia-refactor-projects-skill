================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.18.2 (sqlite3 ^5.1.6)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] Hardcoded credentials/secrets
File: src/utils.js:2-5; src/AppManager.js:18
Description: `config` contém `dbPass` ("senha_super_secreta_prod_123"), `dbUser`, `paymentGatewayKey` ("pk_live_...") e `smtpUser` como literais no código. O seed também cria o usuário com senha "123".
Impact: Qualquer pessoa com acesso ao repositório obtém a chave live do gateway de pagamento e credenciais de produção.
Recommendation: Ler segredos de variáveis de ambiente em um módulo `config/settings`, com falha no boot se ausentes; remover do código-fonte.

### [CRITICAL] Plaintext passwords
File: src/utils.js:17-23; src/AppManager.js:18, 68
Description: `badCrypto` não é hash: concatena o base64 dos 2 primeiros caracteres da senha e trunca em 10 chars (a senha é recuperável/colide trivialmente). A senha padrão `"123456"` é usada quando `pwd` não é enviado, e o seed grava `'123'` em texto puro.
Impact: Senhas efetivamente expostas; duas senhas com os mesmos 2 primeiros caracteres geram o mesmo "hash".
Recommendation: Usar `crypto.scrypt`/`bcrypt` com salt; exigir senha no cadastro; não usar senha padrão.

### [CRITICAL] Sensitive data exposure
File: src/AppManager.js:45
Description: `console.log` registra o número completo do cartão (`cc`) junto com a chave do gateway de pagamento.
Impact: Dados de cartão (PCI) e segredo vazam para logs, ex.: `Processando cartão 4111... na chave pk_live_...`.
Recommendation: Nunca logar PAN nem chaves; se necessário, logar apenas os 4 últimos dígitos via logger estruturado.

### [CRITICAL] Unprotected admin / destructive endpoints
File: src/AppManager.js:80-129, 131-137
Description: `GET /api/admin/financial-report` (expõe nomes e valores pagos) e `DELETE /api/users/:id` não têm nenhuma autenticação/autorização.
Impact: Qualquer cliente anônimo lê o relatório financeiro ou apaga usuários (`DELETE /api/users/1`).
Recommendation: Middleware de autenticação/autorização (ex.: token admin vindo de env) aplicado às rotas administrativas e destrutivas.

### [CRITICAL] God Class / God File
File: src/AppManager.js:4-139
Description: `AppManager` cria a conexão, define o schema e seeds (10-23), registra rotas (25-137), executa SQL direto nos handlers e contém regras de negócio de checkout e relatório.
Impact: Impossível testar ou evoluir uma camada isoladamente; qualquer mudança afeta tudo.
Recommendation: Separar em config, models (acesso a dados), services/controllers, routes e app composition root (MVC).

### [HIGH] Business logic in Controller / Model
File: src/AppManager.js:28-78, 45-48
Description: O handler de checkout decide aprovação do pagamento (`cc.startsWith("4")`), cria usuário, matrícula, pagamento e auditoria, e monta o relatório de receita (108-110) diretamente na rota.
Impact: Regras de negócio não testáveis sem HTTP e banco; duplicação inevitável ao reutilizar.
Recommendation: Extrair `CheckoutService` e `ReportService`; controllers só tratam HTTP.

### [HIGH] Non-atomic operations
File: src/AppManager.js:50-63, 131-137
Description: Checkout faz INSERTs em `enrollments`, `payments` e `audit_logs` sem transação; falha no meio deixa matrícula sem pagamento (e o erro do audit_log é ignorado, linha 57). O DELETE de usuário deixa matrículas e pagamentos órfãos (a própria mensagem da linha 135 admite).
Impact: Dados inconsistentes no banco após falhas parciais ou exclusões.
Recommendation: Envolver o checkout em transação (BEGIN/COMMIT/ROLLBACK) e tratar a exclusão em cascata/transação.

### [HIGH] Global mutable state
File: src/utils.js:9-15, 25
Description: `globalCache` e `totalRevenue` são estado mutável em nível de módulo, alterado por `logAndCache` a cada checkout (AppManager.js:59); cresce sem limite e é compartilhado entre requisições.
Impact: Vazamento de memória, estado compartilhado impossível de isolar em testes.
Recommendation: Remover o cache global (nunca é lido) ou encapsulá-lo em um serviço injetável com limite/TTL.

### [HIGH] Tight coupling / no dependency injection
File: src/AppManager.js:2, 7; src/app.js:8-10
Description: `AppManager` instancia seu próprio `sqlite3.Database(':memory:')` e importa `config`/`utils` diretamente; o caminho do banco está fixo.
Impact: Não é possível substituir o banco em testes nem configurar o ambiente.
Recommendation: Injetar a conexão/repositórios nos serviços a partir do composition root (`app.js`); caminho do DB via config.

### [MEDIUM] N+1 queries
File: src/AppManager.js:83-128
Description: O relatório executa, para cada curso, uma query de matrículas e, para cada matrícula, queries separadas de usuário e pagamento, em callbacks aninhados. A ordem do resultado depende da ordem de término dos callbacks.
Impact: Degradação linear/quadrática com o volume e resposta não determinística.
Recommendation: Uma única query com JOIN (courses/enrollments/users/payments) e agregação em memória.

### [MEDIUM] Missing input validation
File: src/AppManager.js:29-35, 132
Description: Apenas checa presença de `usr`, `eml`, `c_id`, `card`; sem validar formato de e-mail, tipo de `c_id`, tamanho do cartão; `req.params.id` não é validado e a resposta de DELETE é 200 mesmo se o usuário não existe.
Impact: Dados inválidos persistidos; respostas enganosas.
Recommendation: Validação centralizada no controller/middleware, com 400 para entradas inválidas e 404 quando o recurso não existe.

### [MEDIUM] Leaky / repeated error handling
File: src/AppManager.js:57, 92-93, 104, 106, 133-135
Description: Erros de DB não são verificados em várias queries (`enrollments.length` quebra se `err`; `err` ignorado no DELETE e no audit log); respostas de erro são strings soltas ("Erro DB"); não há handler global.
Impact: Exceções não tratadas derrubam o processo ou deixam a requisição sem resposta.
Recommendation: Middleware global de erros e respostas de erro uniformes; propagar erros via Promises/async.

### [MEDIUM] Weak schema
File: src/AppManager.js:12-16
Description: Tabelas sem `NOT NULL`, `UNIQUE` em `users.email`, `FOREIGN KEY` ou índices; `PRAGMA foreign_keys` não habilitado.
Impact: E-mails duplicados e registros órfãos permitidos.
Recommendation: Adicionar constraints, FKs e `PRAGMA foreign_keys = ON`.

### [LOW] console.log instead of logging
File: src/app.js:13; src/AppManager.js:45; src/utils.js:13
Description: Logs feitos com `console.log` sem nível ou estrutura.
Impact: Difícil filtrar/auditar em produção.
Recommendation: Utilitário de logger com níveis.

### [LOW] Magic numbers / strings
File: src/AppManager.js:46, 68, 108; src/utils.js:6, 19
Description: Status "PAID"/"DENIED", prefixo de cartão "4", senha padrão "123456", porta 3000 e 10000 iterações são literais.
Impact: Intenção obscura e alteração propensa a erro.
Recommendation: Extrair constantes nomeadas/config.

### [LOW] Poor naming
File: src/AppManager.js:29-33, 26, 81
Description: Variáveis de uma letra (`u`, `e`, `p`, `cid`, `cc`, `c`), `self`, e mistura de português/inglês em mensagens.
Impact: Leitura difícil.
Recommendation: Nomes descritivos internamente (mantendo os campos do contrato do request).

### [LOW] Dead code and style inconsistency
File: src/AppManager.js:2; src/utils.js:3-6, 10, 25
Description: `totalRevenue` é importado/exportado e nunca usado; `globalCache` exportado sem uso; `dbUser`, `dbPass`, `smtpUser` nunca são usados; `let` em vez de `const`.
Impact: Ruído e superfície de segredos desnecessária.
Recommendation: Remover código morto e usar `const`.

Deprecated APIs: none found for Express 4.18.2 (usa `express.json()` e `Buffer.from`)

================================
Total: 17 findings
================================
