# Story 1.6: Assessment Inicial e Configuracao de Ambiente

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader que aceitou os termos,
I want completar um assessment que identifique meu nivel de experiencia,
so that a plataforma configure meu ambiente de forma personalizada.

## Acceptance Criteria (BDD)

1. **Given** o trader aceitou os termos e ainda nao completou o assessment **When** o trader acessa a plataforma **Then** o assessment e apresentado automaticamente antes de acessar o dashboard.
2. **And** o assessment classifica o trader em 3 niveis: iniciante, intermediario ou avancado.
3. **And** as perguntas cobrem experiencia em trading, conhecimento de mercado e tolerancia a risco.
4. **And** o resultado e salvo no perfil do trader.
5. **And** o ambiente e configurado automaticamente baseado no nivel: iniciante -> modo autonomo default; intermediario -> modo guiado default; avancado -> escolha livre.
6. **And** o conteudo educacional e filtrado pelo nivel do trader.
7. **And** o trader pode refazer o assessment posteriormente nas configuracoes do perfil.

## Tasks / Subtasks

- [x] Task 1: Modelo e persistencia do assessment (AC: 2, 3, 4)
  - [x] 1.1 Criar estrutura de dados para respostas e resultado (`assessment_level`, `assessment_completed_at`, respostas).
  - [x] 1.2 Criar migration Alembic para armazenar estado de assessment no usuario/perfil.
  - [x] 1.3 Definir rubric de classificacao (iniciante/intermediario/avancado) baseada nas respostas.

- [x] Task 2: Regras de negocio e APIs (AC: 1, 2, 3, 4, 5, 7)
  - [x] 2.1 Expor no `session-status` flag `requiresAssessment` para bloqueio de entrada no dashboard.
  - [x] 2.2 Implementar endpoint `POST /api/v1/auth/assessment/submit` com validacao de payload e calculo de nivel.
  - [x] 2.3 Implementar endpoint `GET /api/v1/auth/assessment` para retornar estado atual e permitir refazer.
  - [x] 2.4 Permitir reenvio/refazer assessment, atualizando nivel e timestamp.

- [x] Task 3: Configuracao automatica de ambiente por nivel (AC: 5, 6)
  - [x] 3.1 Persistir preferencia inicial de modo de operacao conforme nivel.
  - [x] 3.2 Expor metadados para filtragem de conteudo educacional por nivel.
  - [x] 3.3 Garantir consistencia com historias futuras de modos de operacao e educacao.

- [x] Task 4: UX do assessment no frontend (AC: 1, 3, 7)
  - [x] 4.1 Criar pagina `/assessment` com formulario acessivel e perguntas obrigatorias.
  - [x] 4.2 Atualizar login/guards para redirecionar para `/assessment` quando `requiresAssessment=true`.
  - [x] 4.3 Mostrar resultado de nivel ao finalizar e seguir para dashboard.
  - [x] 4.4 Permitir refazer assessment em area de perfil/configuracoes.

- [x] Task 5: Testes de regra e contrato (AC: 1-7)
  - [x] 5.1 Backend: testes de classificacao de nivel e persistencia do resultado.
  - [x] 5.2 Backend: testes de `requiresAssessment` no session-status e bloqueio de rotas enquanto pendente.
  - [x] 5.3 Backend: testes de reenvio/refazer assessment.
  - [x] 5.4 Frontend: testes de redirecionamento para `/assessment` e fluxo de submissao.
  - [x] 5.5 Contrato: validar wrapper `{data,error,meta}` nas novas rotas.

## Dev Notes

### Contexto de negocio

- Esta story conclui onboarding inicial apos aceite legal, definindo nivel do trader e setup inicial da experiencia.

### Guardrails tecnicos obrigatorios

- Manter padrao `{data,error,meta}` em todas as novas respostas.
- Bloqueio de acesso ao dashboard deve ser enforced no backend e no proxy frontend.
- Rubrica de classificacao deve ser deterministica e testada.

### Arquitetura e conformidade

- Reusar fluxo existente de session-status e guards (`terms`, `access-revoked`) sem regressao.
- Nao acoplar regras de assessment a telas especificas; manter no service layer.

### File structure requirements

- Backend (new/update):
  - `backend/app/services/auth_service.py`
  - `backend/app/api/v1/auth_router.py`
  - `backend/app/api/v1/deps.py`
  - `backend/app/models/user.py` ou modelo dedicado de profile/assessment
  - `backend/alembic/versions/<revision>_assessment_fields.py`
  - `backend/tests/test_auth.py`
  - `backend/tests/test_rbac.py`

- Frontend (new/update):
  - `frontend/src/app/assessment/page.tsx` (new)
  - `frontend/src/proxy.ts`
  - `frontend/src/lib/auth.ts`
  - `frontend/src/stores/auth-store.ts`
  - `frontend/src/__tests__/assessment-page.test.tsx` (new)
  - `frontend/src/__tests__/login-page.test.tsx`

### Testing requirements

- Cobrir usuario sem assessment, com assessment concluido e reavaliacao.
- Cobrir mapeamento de nivel por respostas representativas.

### Previous Story Intelligence

- Story 1.5 implementou gate de onboarding por `requiresTermsAcceptance`; a 1.6 deve encadear novo gate `requiresAssessment`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.6: Assessment Inicial e Configuração de Ambiente]
- [Source: _bmad-output/planning-artifacts/prd.md]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/implementation-artifacts/1-5-aceite-de-termos-e-consentimento-lgpd.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Backend: `cd backend && .venv/bin/python -m pytest -q` -> `59 passed`.
- Frontend: `cd frontend && npm test -- --run` -> `29 passed`.
- Frontend lint: `cd frontend && npm run lint` -> sem erros (2 warnings preexistentes em `schema-validation.test.ts`).

### Completion Notes List

- Campos de assessment adicionados ao `User` com migration dedicada.
- Fluxo de auth/session-status agora inclui `requiresAssessment` para gate de onboarding.
- Endpoints implementados: `GET /api/v1/auth/assessment` e `POST /api/v1/auth/assessment/submit`.
- Classificacao em nivel (`iniciante`, `intermediario`, `avancado`) implementada e persistida com preferencia de modo inicial.
- Bloqueio backend de rotas de produto enquanto assessment pendente (`ASSESSMENT_REQUIRED`).
- Frontend recebeu pagina `/assessment`, submissao do assessment e redirecionamento pos-login para `assessment` quando pendente.
- Proxy atualizado para redirecionar automaticamente para `/assessment`.
- Status atualizado para `review`.

### File List

- _bmad-output/implementation-artifacts/1-6-assessment-inicial-e-configuracao-de-ambiente.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/models/user.py (modified)
- backend/alembic/versions/20260304_011000_add_assessment_fields_to_users.py (new)
- backend/app/services/auth_service.py (modified)
- backend/app/api/v1/deps.py (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/tests/test_auth.py (modified)
- backend/tests/test_rbac.py (modified)
- frontend/src/stores/auth-store.ts (modified)
- frontend/src/lib/auth.ts (modified)
- frontend/src/lib/auth-guards.ts (modified)
- frontend/src/proxy.ts (modified)
- frontend/src/app/login/page.tsx (modified)
- frontend/src/app/assessment/page.tsx (new)
- frontend/src/__tests__/auth-client.test.ts (modified)
- frontend/src/__tests__/auth-guards.test.ts (modified)
- frontend/src/__tests__/login-page.test.tsx (modified)
- frontend/src/__tests__/assessment-page.test.tsx (new)
