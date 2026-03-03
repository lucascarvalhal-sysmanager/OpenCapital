# Story 1.4: Revogacao de Acesso via Webhook Hotmart

Status: done

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want revogar automaticamente o acesso quando uma assinatura e cancelada ou vence,
so that apenas assinantes ativos tenham acesso ao sistema.

## Acceptance Criteria (BDD)

1. **Given** um trader possui conta ativa na plataforma **When** o webhook de cancelamento (`purchase.canceled`) ou vencimento (`subscription.expired`) e recebido do Hotmart **Then** a assinatura do webhook e validada.
2. **And** a conta do trader e marcada como inativa no banco de dados.
3. **And** tokens JWT ativos do trader sao invalidados.
4. **And** o trader e redirecionado para uma pagina informando que o acesso foi revogado.
5. **And** os dados do trader sao preservados (nao deletados) conforme politica LGPD.
6. **And** o evento e logado para auditoria.

## Tasks / Subtasks

- [x] Task 1: Recebimento e validacao do webhook de revogacao (AC: 1, 6)
  - [x] 1.1 Estender `POST /api/v1/webhooks/hotmart` para processar `purchase.canceled` e `subscription.expired` no `auth_service`.
  - [x] 1.2 Reusar validacao de assinatura HMAC existente e rejeitar payload invalido com erro padrao `{data,error,meta}`.
  - [x] 1.3 Garantir idempotencia por `(provider, event_id)` com tratamento seguro de concorrencia (sem gerar 500 em duplicata).
  - [x] 1.4 Registrar auditoria estruturada com `request_id`, `event_id`, `event_type`, `user_id` (quando encontrado), `status` e `reason`.

- [x] Task 2: Revogacao de acesso no dominio de autenticacao (AC: 2, 3, 5)
  - [x] 2.1 Implementar fluxo de desativacao logica do usuario (`is_active = false`) sem exclusao de dados.
  - [x] 2.2 Revogar todos os refresh tokens ativos do usuario (`revoked_at`) em transacao atomica com a desativacao.
  - [x] 2.3 Garantir que usuarios inativos nao consigam autenticar nem renovar sessao (`/auth/login`, `/auth/refresh`).
  - [x] 2.4 Garantir comportamento idempotente para eventos repetidos (retorno de sucesso sem efeitos duplicados).

- [x] Task 3: Enforcement de revogacao em requests autenticadas (AC: 2, 3)
  - [x] 3.1 Atualizar dependencies de autenticacao para negar acesso quando `is_active = false` com `403` e codigo de erro semantico (ex.: `ACCESS_REVOKED`).
  - [x] 3.2 Assegurar que endpoints protegidos por RBAC herdam automaticamente o bloqueio de usuarios revogados.
  - [x] 3.3 Confirmar que dados financeiros permanecem preservados e isolados, apenas sem acesso autenticado apos revogacao.

- [x] Task 4: UX de acesso revogado no frontend (AC: 4)
  - [x] 4.1 Criar pagina dedicada de acesso revogado (`/access-revoked`) com mensagem clara e CTA para suporte.
  - [x] 4.2 Atualizar `proxy.ts` e cliente de API para redirecionar para `/access-revoked` quando backend retornar `403 ACCESS_REVOKED`.
  - [x] 4.3 Limpar estado local de sessao no frontend ao detectar revogacao (token em memoria e estado do usuario).

- [x] Task 5: Testes e contrato (AC: 1-6)
  - [x] 5.1 Backend: testes de webhook valido para `purchase.canceled` e `subscription.expired`.
  - [x] 5.2 Backend: testes de idempotencia e concorrencia para evento duplicado sem `500`.
  - [x] 5.3 Backend: testes garantindo revogacao de refresh tokens e bloqueio em `/auth/login` e `/auth/refresh` para usuario inativo.
  - [x] 5.4 Backend: testes de auditoria e contrato `{data,error,meta}` para cenarios de sucesso e erro.
  - [x] 5.5 Frontend: testes de redirecionamento para `/access-revoked` e limpeza de sessao.

## Dev Notes

### Contexto de negocio

- Esta story implementa o FR3: revogar automaticamente o acesso quando a assinatura nao estiver ativa no Hotmart.
- O objetivo e manter seguranca de acesso sem perda de historico, alinhado a LGPD e auditoria.

### Guardrails tecnicos obrigatorios

- Preservar padrao de resposta API `{data,error,meta}` em todos os cenarios.
- Nao resetar senha nem alterar credenciais em fluxo de revogacao.
- Revogar acesso sem exclusao fisica de dados do usuario.
- Tratar concorrencia e duplicidade de webhook de forma resiliente e idempotente.
- Efeitos colaterais externos (emails/notificacoes) apenas apos confirmacao de persistencia quando aplicavel.

### Arquitetura e conformidade

- Auth source: Hotmart via webhook (cancelamento/vencimento) para desativacao de acesso.
- Token strategy: JWT curto + refresh token revogavel.
- Seguranca: validacao de assinatura de webhook, RBAC no backend, logs estruturados.
- Compliance: dados preservados para retencao/auditoria LGPD; sem hard delete no fluxo da story.

### Library / framework requirements

- FastAPI + SQLModel mantendo service layer (`api -> services -> models -> core`).
- Reaproveitar middleware de `request_id` e tratamento de `AppException` ja existentes.
- Frontend Next.js 16: manter protecao de rotas em `proxy.ts` e store de auth existente.

### File structure requirements

- Backend (update/new):
  - `backend/app/api/v1/webhooks_router.py`
  - `backend/app/services/auth_service.py`
  - `backend/app/api/v1/deps.py`
  - `backend/app/api/v1/auth_router.py`
  - `backend/app/models/user.py` (se precisar status adicional de assinatura)
  - `backend/tests/test_webhooks.py`
  - `backend/tests/test_auth.py`
  - `backend/tests/test_rbac.py`

- Frontend (update/new):
  - `frontend/src/proxy.ts`
  - `frontend/src/lib/api-client.ts`
  - `frontend/src/lib/auth.ts`
  - `frontend/src/stores/auth-store.ts`
  - `frontend/src/app/access-revoked/page.tsx` (new)
  - `frontend/src/__tests__/auth-guards.test.ts`
  - `frontend/src/__tests__/auth-client.test.ts`

### Testing requirements

- Backend: cobrir sucesso, duplicidade, assinatura invalida, usuario inexistente, revogacao de tokens, bloqueio de login/refresh.
- Backend: incluir pelo menos um teste de concorrencia/idempotencia para evitar regressao de race condition.
- Frontend: cobrir redirecionamento e limpeza de sessao quando `ACCESS_REVOKED`.
- Contrato: validar sempre `data`, `error` e `meta` (incluindo `request_id`/timestamp quando aplicavel).

### Previous Story Intelligence (Story 1.3)

- Base pronta para esta story: JWT, refresh tokens, RBAC backend e protecao de rotas frontend.
- Dependencias principais ja existem (`auth_router`, `deps`, `auth_service`, `proxy.ts`, `auth-store`).
- Aproveitar padroes de testes introduzidos na 1.3 para acelerar cobertura e reduzir regressao.

### Git Intelligence (recentes)

- `8b8b9c1`: implementou login/JWT/RBAC/protecao de rotas; esta story deve estender os mesmos pontos de integracao.
- `05bf734`: implementou webhooks Hotmart e correcoes de review (idempotencia/ordem de efeitos); aplicar os mesmos guardrails na revogacao.

### Project Structure Notes

- Manter naming e organizacao conforme convencoes existentes no repositorio.
- Evitar criar novos modulos sem necessidade; priorizar extensao dos modulos ja adotados.
- Nao quebrar os fluxos existentes de provisionamento (story 1.2) e login (story 1.3).

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.4: Revogação de Acesso via Webhook Hotmart]
- [Source: _bmad-output/planning-artifacts/prd.md]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/implementation-artifacts/1-2-provisionamento-de-conta-via-webhook-hotmart.md]
- [Source: _bmad-output/implementation-artifacts/1-3-login-rbac-e-protecao-de-rotas.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Backend: `cd backend && .venv/bin/python -m pytest -q` -> `43 passed`.
- Backend (pos-review fixes): `cd backend && .venv/bin/python -m pytest -q` -> `47 passed`.
- Frontend: `cd frontend && npm test -- --run` -> `21 passed`.
- Frontend lint: `cd frontend && npm run lint` -> sem erros (2 warnings preexistentes em `schema-validation.test.ts`).

### Completion Notes List

- Suporte a eventos `purchase.canceled` e `subscription.expired` no webhook Hotmart com validacao de assinatura e idempotencia.
- Revogacao de acesso implementada via `is_active = false` + revogacao de refresh tokens ativos em lote.
- Requests autenticadas agora retornam `403 ACCESS_REVOKED` para usuarios inativos (inclui login, refresh e deps de RBAC).
- Frontend redireciona automaticamente para `/access-revoked` ao detectar `403 ACCESS_REVOKED`, limpando sessao local.
- Cobertura de testes adicionada para revogacao no backend e frontend.
- Pos-code-review: invalidacao formal de access token implementada por `auth_version` (claim `ver` + verificacao em `deps`).
- Pos-code-review: `proxy.ts` passou a validar sessao no backend via `GET /api/v1/auth/session-status` para redirecionamento deterministico.
- Pos-code-review: auditoria de webhook de revogacao completada com campos `status` e `reason`.
- Status atualizado para `done`.

### File List

- _bmad-output/implementation-artifacts/1-4-revogacao-de-acesso-via-webhook-hotmart.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/app/api/v1/deps.py (modified)
- backend/app/api/v1/webhooks_router.py (modified)
- backend/app/core/security.py (modified)
- backend/app/models/user.py (modified)
- backend/app/services/auth_service.py (modified)
- backend/alembic/versions/20260303_235000_add_auth_version_to_users.py (new)
- backend/tests/test_auth.py (modified)
- backend/tests/test_rbac.py (modified)
- backend/tests/test_webhooks.py (modified)
- frontend/src/app/access-revoked/page.tsx (new)
- frontend/src/lib/api-client.ts (modified)
- frontend/src/lib/auth-guards.ts (modified)
- frontend/src/lib/auth.ts (modified)
- frontend/src/proxy.ts (modified)
- frontend/src/__tests__/api-client.test.ts (modified)
- frontend/src/__tests__/auth-client.test.ts (modified)
- frontend/src/__tests__/auth-guards.test.ts (modified)
