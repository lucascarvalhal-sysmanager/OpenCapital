# Story 1.5: Aceite de Termos e Consentimento LGPD

Status: done

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader que acessa a plataforma pela primeira vez,
I want aceitar os termos de uso e consentir com a coleta de dados,
so that eu esteja ciente dos riscos e a plataforma esteja em conformidade legal.

## Acceptance Criteria (BDD)

1. **Given** o trader faz login pela primeira vez (ou termos foram atualizados) **When** a tela de aceite e exibida **Then** o trader visualiza os termos de uso completos com disclaimer de risco de investimento.
2. **And** o trader visualiza a politica de privacidade com detalhes da coleta de dados (LGPD).
3. **And** o aceite e obrigatorio, e nao e possivel acessar a plataforma sem aceitar.
4. **And** existem checkboxes separados para termos de uso e consentimento LGPD.
5. **And** a data/hora do aceite e a versao dos termos sao registradas no banco de dados.
6. **And** o trader nao e solicitado novamente ate que os termos sejam atualizados.
7. **And** formularios seguem padrao de acessibilidade (labels, aria-describedby).

## Tasks / Subtasks

- [x] Task 1: Modelo de dados e versionamento de termos (AC: 5, 6)
  - [x] 1.1 Criar entidade para registrar aceite do usuario com `user_id`, `terms_version`, `privacy_version`, `accepted_at` e flags de consentimento.
  - [x] 1.2 Definir versoes vigentes de termos/politica em configuracao centralizada (`settings`) para comparacao no login.
  - [x] 1.3 Criar migration Alembic com constraints e indices necessarios para consulta por usuario.

- [x] Task 2: Regras de negocio de aceite obrigatorio (AC: 3, 5, 6)
  - [x] 2.1 No fluxo de autenticacao, expor no payload de sessao se o usuario precisa aceitar termos (`requires_terms_acceptance`).
  - [x] 2.2 Implementar endpoint para gravar aceite (`POST /api/v1/auth/terms/accept`) com validacao de ambos consentimentos.
  - [x] 2.3 Impedir acesso a rotas autenticadas de produto enquanto aceite pendente (exceto rotas de auth/aceite).
  - [x] 2.4 Garantir idempotencia do aceite para mesma versao (nao duplicar registros/efeitos).

- [x] Task 3: Exibicao de termos e consentimento no frontend (AC: 1, 2, 3, 4, 7)
  - [x] 3.1 Criar pagina/tela de aceite com secoes separadas: termos de uso e politica de privacidade.
  - [x] 3.2 Implementar dois checkboxes obrigatorios (termos + LGPD) com mensagens de erro acessiveis.
  - [x] 3.3 Garantir labels associados, `aria-describedby` e feedback claro de validacao.
  - [x] 3.4 Enviar aceite ao backend e redirecionar para dashboard apenas em sucesso.

- [x] Task 4: Guards de navegação e sessao (AC: 3, 6)
  - [x] 4.1 Atualizar `proxy.ts` para redirecionar usuario autenticado com aceite pendente para rota de aceite.
  - [x] 4.2 Atualizar store/auth client para persistir e consumir o estado `requiresTermsAcceptance`.
  - [x] 4.3 Garantir que atualizacao de versao de termos force novo aceite no proximo acesso.

- [x] Task 5: Testes de contrato, regra e acessibilidade (AC: 1-7)
  - [x] 5.1 Backend: testes de aceite obrigatorio, gravacao de versao/timestamp e bloqueio de acesso sem aceite.
  - [x] 5.2 Backend: testes de reaceite quando versao muda e idempotencia para mesma versao.
  - [x] 5.3 Frontend: testes de renderizacao da tela, validacoes de checkboxes e fluxo de submissao.
  - [x] 5.4 Frontend: testes de redirecionamento por guard com `requiresTermsAcceptance`.
  - [x] 5.5 Contrato API: validar wrapper `{data,error,meta}` nas novas rotas.

## Dev Notes

### Contexto de negocio

- Esta story cobre FR4 e FR56, garantindo conformidade legal antes do uso da plataforma.
- O aceite deve ser auditavel por versao, sem bloquear indevidamente usuarios que ja aceitaram a versao vigente.

### Guardrails tecnicos obrigatorios

- Manter padrao de resposta `{data,error,meta}`.
- Nao permitir acesso a area autenticada sem aceite valido da versao atual.
- Separar consentimento de termos e LGPD (nao usar campo unico agregado).
- Persistir `accepted_at` em UTC.

### Arquitetura e conformidade

- Enforcement principal no backend (nao confiar apenas em guard de frontend).
- Regras de aceite no dominio de auth/onboarding.
- Compliance LGPD exige trilha auditavel de consentimento por usuario e versao.

### Library / framework requirements

- Backend: FastAPI + SQLModel + Alembic, seguindo padrao `api -> services -> models -> core`.
- Frontend: Next.js 16 com `proxy.ts`, store Zustand e cliente API existente.

### File structure requirements

- Backend (new/update):
  - `backend/app/models/terms_acceptance.py` (new)
  - `backend/app/models/__init__.py` (update)
  - `backend/alembic/versions/<revision>_create_terms_acceptance.py` (new)
  - `backend/app/services/auth_service.py` (update)
  - `backend/app/api/v1/auth_router.py` (update)
  - `backend/app/api/v1/deps.py` (update)
  - `backend/tests/test_auth.py` (update)
  - `backend/tests/test_rbac.py` (update)

- Frontend (new/update):
  - `frontend/src/app/terms/page.tsx` (new)
  - `frontend/src/lib/auth.ts` (update)
  - `frontend/src/stores/auth-store.ts` (update)
  - `frontend/src/proxy.ts` (update)
  - `frontend/src/__tests__/auth-client.test.ts` (update)
  - `frontend/src/__tests__/auth-guards.test.ts` (update)
  - `frontend/src/__tests__/terms-page.test.tsx` (new)

### Testing requirements

- Cobrir aceite no primeiro acesso, usuario ja aceito e versao atualizada.
- Cobrir tentativa de submissao sem ambos checkboxes.
- Cobrir bloqueio de rotas autenticadas quando aceite pendente.

### Previous Story Intelligence

- Story 1.3 e 1.4 deixaram base pronta de auth, refresh, RBAC e guards em `proxy.ts`.
- Aproveitar padroes de erro semantico (`ACCESS_REVOKED`) para manter consistencia em bloqueios de acesso.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.5: Aceite de Termos e Consentimento LGPD]
- [Source: _bmad-output/planning-artifacts/prd.md]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/implementation-artifacts/1-3-login-rbac-e-protecao-de-rotas.md]
- [Source: _bmad-output/implementation-artifacts/1-4-revogacao-de-acesso-via-webhook-hotmart.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Backend: `cd backend && .venv/bin/python -m pytest -q` -> `55 passed`.
- Frontend: `cd frontend && npm test -- --run` -> `26 passed`.
- Frontend lint: `cd frontend && npm run lint` -> sem erros (2 warnings preexistentes em `schema-validation.test.ts`).

### Completion Notes List

- Modelo `terms_acceptances` implementado com migration e trilha de versao/aceite.
- Login, refresh e session-status agora retornam `requiresTermsAcceptance`.
- Endpoint `POST /api/v1/auth/terms/accept` implementado com CSRF + refresh cookie e idempotencia por versao.
- Bloqueio backend de rotas de produto com `TERMS_ACCEPTANCE_REQUIRED` via dependency dedicada.
- Frontend ganhou tela `/terms`, fluxo de aceite e redirecionamento pos-login quando aceite pendente.
- Proxy passou a redirecionar para `/terms` quando sessao indica pendencia de aceite.
- Pos-code-review: historico de aceite por versao preservado (sem overwrite) e unicidade por `(user_id, terms_version, privacy_version)`.
- Pos-code-review: idempotencia concorrente no aceite coberta com tratamento de `IntegrityError`.
- Pos-code-review: frontend envia consentimentos reais dos checkboxes.
- Pos-code-review: testes adicionados para mudanca de versao e validacao de formulario de termos.
- Status atualizado para `done`.

### File List

- _bmad-output/implementation-artifacts/1-5-aceite-de-termos-e-consentimento-lgpd.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/core/config.py (modified)
- backend/app/models/terms_acceptance.py (new)
- backend/app/models/__init__.py (modified)
- backend/alembic/versions/20260304_001000_create_terms_acceptances.py (new)
- backend/alembic/versions/20260304_004000_adjust_terms_acceptance_uniqueness.py (new)
- backend/app/services/auth_service.py (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/app/api/v1/deps.py (modified)
- backend/tests/test_auth.py (modified)
- backend/tests/test_rbac.py (modified)
- backend/tests/test_webhooks.py (modified)
- backend/tests/test_auth_models.py (modified)
- frontend/src/app/terms/page.tsx (new)
- frontend/src/lib/auth.ts (modified)
- frontend/src/stores/auth-store.ts (modified)
- frontend/src/proxy.ts (modified)
- frontend/src/lib/auth-guards.ts (modified)
- frontend/src/app/login/page.tsx (modified)
- frontend/src/__tests__/auth-client.test.ts (modified)
- frontend/src/__tests__/auth-guards.test.ts (modified)
- frontend/src/__tests__/api-client.test.ts (modified)
- frontend/src/__tests__/login-page.test.tsx (modified)
- frontend/src/__tests__/terms-page.test.tsx (new)
