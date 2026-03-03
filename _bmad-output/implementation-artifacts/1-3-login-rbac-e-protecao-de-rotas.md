# Story 1.3: Login, RBAC e Proteção de Rotas

Status: review

## Story

As a usuário com credenciais válidas,
I want fazer login na plataforma e acessar apenas as áreas permitidas para meu role,
So that eu tenha acesso seguro e apropriado às funcionalidades da plataforma.

## Acceptance Criteria (BDD)

1. **Given** o usuário possui credenciais válidas (email + senha) **When** o usuário faz login na página de autenticação **Then** um JWT é gerado com expiração configurada e refresh token seguro.
2. **And** o frontend armazena o token de forma segura e o envia em todas as requests.
3. **And** o sistema implementa 4 roles com permissões segregadas: `trader` (acesso ao app), `operador` (input de dados), `admin` (gestão completa), `suporte` (histórico de traders).
4. **And** rotas do frontend são protegidas — acesso não autorizado redireciona para login.
5. **And** endpoints do backend validam JWT e verificam permissões do role antes de processar.
6. **And** rate limiting está ativo nos endpoints de autenticação.
7. **And** proteções CSRF, XSS prevention e SQL injection prevention estão implementadas.
8. **And** dados financeiros individuais nunca são expostos a outros usuários (isolamento por `user_id`).
9. **And** tentativas de login falhas são logadas para auditoria.

## Tasks / Subtasks

- [x] Task 1: Modelo de autenticação e sessão no backend (AC: 1, 3, 5, 8)
  - [x] 1.1 Criar/atualizar modelo de `RefreshToken` persistido com hash/token-id, `user_id`, expiração, revogação e auditoria.
  - [x] 1.2 Garantir `User` com role validado em enum/conjunto permitido (`trader`, `operador`, `admin`, `suporte`).
  - [x] 1.3 Criar migration Alembic para tabela de refresh tokens e índices (`ix_refresh_tokens_user_id`, `ix_refresh_tokens_expires_at`).
  - [x] 1.4 Aplicar isolamento por `user_id` em queries dos endpoints protegidos (base para AC8).

- [x] Task 2: JWT, login e refresh no backend (AC: 1, 5, 9)
  - [x] 2.1 Implementar `POST /api/v1/auth/login` com validação de credenciais + retorno no wrapper `{data,error,meta}`.
  - [x] 2.2 Implementar `POST /api/v1/auth/refresh` com rotação de refresh token (invalidar token anterior no uso).
  - [x] 2.3 Implementar `POST /api/v1/auth/logout` para revogar refresh token ativo.
  - [x] 2.4 Completar `core/security.py` com criação/validação de access token (`exp`, `sub`, `role`) e hash seguro de senha.
  - [x] 2.5 Logar tentativas de login (sucesso/falha) com `request_id`, `user/email`, `reason`, sem vazar segredo.

- [x] Task 3: RBAC backend por dependency injection (AC: 3, 5, 8)
  - [x] 3.1 Criar dependencies `get_current_user` e `require_roles(...)` em `api/v1/deps.py` ou módulo dedicado.
  - [x] 3.2 Proteger endpoints por role (ex.: `/api/v1/operator/*` = operador, `/api/v1/admin/*` = admin, `/api/v1/support/*` = suporte, rotas trader = trader).
  - [x] 3.3 Negar acesso com `403` no wrapper padrão quando role não autorizado.
  - [x] 3.4 Garantir que acesso a dados financeiros filtre por `user_id` do token para rotas trader.

- [x] Task 4: Proteção de rotas e fluxo auth no frontend (AC: 2, 4)
  - [x] 4.1 Implementar página de login (`frontend/src/app/login/page.tsx`) com validação e UX de erro acessível.
  - [x] 4.2 Implementar client de autenticação (`frontend/src/lib/auth.ts` ou equivalente) para login/refresh/logout.
  - [x] 4.3 Armazenar access token em memória (store) e refresh token em cookie httpOnly (backend set-cookie) ou estratégia segura equivalente documentada.
  - [x] 4.4 Implementar proteção de rotas via `proxy.ts` (Next.js 16) com redirecionamento para `/login` quando não autenticado.
  - [x] 4.5 Implementar autorização por role no frontend (roteamento por área + bloqueio UI mínimo).

- [x] Task 5: Hardening de segurança transversal (AC: 6, 7)
  - [x] 5.1 Implementar rate limiting em endpoints de auth usando Redis (ex.: por IP e por email).
  - [x] 5.2 CSRF: definir estratégia explícita para endpoints state-changing (token/same-site/headers) e aplicar nos endpoints relevantes.
  - [x] 5.3 XSS: manter escape padrão do framework, validar/sanitizar entrada de campos críticos e evitar `dangerouslySetInnerHTML`.
  - [x] 5.4 SQL Injection: manter consultas parametrizadas com SQLModel/SQLAlchemy (sem concatenação dinâmica de SQL).

- [x] Task 6: Testes backend e frontend (AC: 1-9)
  - [x] 6.1 Backend: testes de login válido/inválido, expiração JWT, refresh, logout/revogação.
  - [x] 6.2 Backend: testes de RBAC (`403` para roles incorretos, `200` para roles corretos).
  - [x] 6.3 Backend: testes de rate limiting em auth.
  - [x] 6.4 Backend: teste de isolamento por `user_id` (não retornar dados de outro usuário).
  - [x] 6.5 Frontend: testes de proteção de rotas (redirect para login) e fluxo de sessão.
  - [x] 6.6 Contrato: validar `{data,error,meta}` em endpoints de auth.

## Dev Notes

### Contexto de negócio

- Esta story fecha o ciclo mínimo de acesso após provisionamento da Story 1.2.
- O objetivo é autenticação segura + autorização estrita por role em backend e frontend.

### Diretrizes técnicas obrigatórias

- Manter padrão de resposta API existente: `{data,error,meta}`.
- Não introduzir dependência nova sem necessidade estrita.
- Não expor secrets/tokens completos em logs.
- Não usar SQL dinâmico por concatenação.
- Não quebrar fluxos existentes de `webhooks/hotmart` e `health`.

### Arquitetura e conformidade

- **Token strategy (arquitetura):** access token curto + refresh token seguro.
- **RBAC (arquitetura):** enforcement no backend por dependency/decorator e no frontend por guard de rota.
- **Rate limiting (arquitetura):** Redis já previsto para auth/session/rate-limit.
- **Segurança PRD:** CSRF, XSS e SQL injection prevention são requisitos explícitos.

### Estrutura de arquivos esperada

- Backend (criar/atualizar):
  - `backend/app/api/v1/auth_router.py` (new)
  - `backend/app/core/security.py` (update)
  - `backend/app/api/v1/deps.py` (update)
  - `backend/app/services/auth_service.py` (update)
  - `backend/app/models/refresh_token.py` (new)
  - `backend/app/models/__init__.py` (update)
  - `backend/alembic/versions/<revision>_create_refresh_tokens.py` (new)
  - `backend/tests/test_auth.py` (new)
  - `backend/tests/test_rbac.py` (new)

- Frontend (criar/atualizar):
  - `frontend/src/app/login/page.tsx` (new)
  - `frontend/src/lib/auth.ts` (new)
  - `frontend/src/stores/auth-store.ts` (new)
  - `frontend/src/proxy.ts` (new, convenção Next.js 16)
  - `frontend/src/__tests__/auth*.test.ts*` (new)

### Segurança e anti-regressão

- Validar assinatura/claims do JWT (`sub`, `role`, `exp`, algoritmo esperado).
- Refresh token deve ser revogável e rotacionado para reduzir replay.
- Tentativas de login falhas devem ser auditáveis sem revelar detalhes sensíveis.
- Aplicar isolamento de dados por `user_id` no backend em qualquer endpoint de dados financeiros.

### Previous Story Intelligence (Story 1.2)

- Padrões já estabelecidos:
  - `request_id` e logging estruturado via middleware.
  - Tratamento de erros com `AppException` e wrapper padrão.
  - Organização em camadas (`api` -> `services` -> `models` -> `core`).
  - Testes backend consolidados em venv local com `pytest`.
- Lições da 1.2 relevantes para 1.3:
  - Tratar concorrência/idempotência e ordem de efeitos colaterais explicitamente.
  - Evitar regressões de segurança e validar contratos em testes.
  - Incluir mudanças de tracking/documentação no próprio story file.

### Git Intelligence (recentes)

- Últimos commits mostram endurecimento da base e foco em review findings.
- Diretriz: implementar já com cobertura de testes robusta para evitar múltiplos ciclos de correção.

### Latest Tech Information (pesquisa web)

- **Next.js 16:** `middleware.ts` foi renomeado/deprecado para `proxy.ts`; proteger rotas deve seguir convenção atual de `proxy.ts`.
- **FastAPI JWT:** tutorial oficial reforça claims com expiração, validação de assinatura e fluxo OAuth2 password+bearer como base.
- **python-jose:** versão 3.5.0 disponível no PyPI (alinhado com stack atual do projeto).
- **OWASP CSRF:** recomenda proteção por token (synchronizer ou double-submit), chave forte/HMAC/AES-GCM e lifecycle de token.
- **OWASP XSS/SQLi:** manter auto-escape do framework, evitar sinks inseguros, e usar consultas parametrizadas server-side.
- **Inferência aplicada:** para este projeto, o caminho mais alinhado é `proxy.ts` no frontend + RBAC backend por dependency + rate limit em Redis.

### Project Structure Notes

- Manter convenções existentes de nomenclatura e organização.
- Evitar rotas novas fora de `/api/v1/*`.
- Preservar compatibilidade com Cloud Run e secret management já definido.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.3]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/planning-artifacts/prd.md]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md]
- [Source: _bmad-output/implementation-artifacts/1-2-provisionamento-de-conta-via-webhook-hotmart.md]
- [Source: Next.js proxy docs — https://nextjs.org/docs/app/getting-started/proxy]
- [Source: Next.js file convention proxy.js — https://nextjs.org/docs/app/api-reference/file-conventions/middleware]
- [Source: FastAPI OAuth2 JWT — https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/]
- [Source: PyPI python-jose — https://pypi.org/project/python-jose/]
- [Source: OWASP CSRF Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html]
- [Source: OWASP XSS Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html]
- [Source: OWASP SQL Injection Prevention — https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story criada via `create-story` com base em sprint-status + epics + arquitetura + PRD + UX + story 1.2 + git log + pesquisa web atual.
- RED/GREEN Task 1: modelos de auth (User role constraint + RefreshToken + migration) e testes de metadata.
- RED/GREEN Task 2-3: auth router + JWT + refresh/logout + RBAC DI + isolamento de dados por `user_id`.
- RED/GREEN Task 4: login page + auth client/store + proxy.ts com guard de sessão/role.
- Validações finais executadas:
  - `backend`: `.venv/bin/python -m pytest -q` → `38 passed`
  - `frontend`: `npm test` → `19 passed`
  - `frontend`: `npm run lint` → sem erros (2 warnings preexistentes em `schema-validation.test.ts`).

### Completion Notes List

- Story 1.3 consolidada com ACs de autenticação, RBAC, proteção de rotas e hardening de segurança.
- Tarefas ordenadas para implementação incremental (modelo -> auth -> RBAC -> frontend -> hardening -> testes).
- Guardrails adicionados para prevenir regressão de segurança e violações de contrato API.
- Implementado `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout` com cookies de sessão (`refresh_token`) e CSRF (`csrf_token`).
- Implementado `core/security.py` com hash/verify de senha, criação/validação de JWT e hash de refresh token.
- Implementado rate limiting de login com Redis por `email+ip` e retorno `429 RATE_LIMITED`.
- Implementado dependências `get_current_user`, `require_roles(...)` e enforcement `403` para roles inválidos.
- Implementados endpoints de área (`/admin/ping`, `/operator/ping`, `/support/ping`, `/trader/portfolio`) com isolamento explícito por `user_id` na rota trader.
- Frontend passou a enviar credenciais por padrão no `apiClient` e suporta header `Authorization` via `authToken`.
- Implementados `auth-store`, `auth.ts`, página `/login`, guard de rotas em `proxy.ts` e helper de autorização por role.

## Change Log

- 2026-03-03: Implementação completa da Story 1.3 (JWT/login/refresh/logout, RBAC, proteção de rotas frontend, rate limiting, CSRF, testes backend+frontend).

### File List

- _bmad-output/implementation-artifacts/1-3-login-rbac-e-protecao-de-rotas.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/.env.example (modified)
- backend/alembic/versions/20260303_190000_create_users_and_webhook_events.py (modified)
- backend/alembic/versions/20260303_220000_create_refresh_tokens.py (new)
- backend/app/api/v1/auth_router.py (new)
- backend/app/api/v1/deps.py (modified)
- backend/app/core/config.py (modified)
- backend/app/core/security.py (modified)
- backend/app/main.py (modified)
- backend/app/models/__init__.py (modified)
- backend/app/models/refresh_token.py (new)
- backend/app/models/user.py (modified)
- backend/app/services/auth_service.py (modified)
- backend/tests/test_auth.py (new)
- backend/tests/test_auth_models.py (new)
- backend/tests/test_rbac.py (new)
- frontend/src/app/login/page.tsx (new)
- frontend/src/lib/api-client.ts (modified)
- frontend/src/lib/auth.ts (new)
- frontend/src/lib/auth-guards.ts (new)
- frontend/src/proxy.ts (new)
- frontend/src/stores/auth-store.ts (new)
- frontend/src/__tests__/auth-client.test.ts (new)
- frontend/src/__tests__/auth-guards.test.ts (new)
- frontend/src/__tests__/login-page.test.tsx (new)
