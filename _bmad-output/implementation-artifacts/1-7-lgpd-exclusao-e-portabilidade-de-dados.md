# Story 1.7: LGPD - Exclusao e Portabilidade de Dados

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want poder solicitar a exclusao dos meus dados pessoais ou exportar meus dados,
so that eu exerca meus direitos conforme a LGPD.

## Acceptance Criteria (BDD)

1. **Given** o trader esta logado na plataforma **When** o trader acessa as configuracoes de privacidade **Then** existe a opcao "Solicitar exclusao dos meus dados".
2. **And** ao solicitar exclusao, o trader recebe confirmacao e prazo para processamento.
3. **And** dados pessoais sao anonimizados/removidos conforme politica de retencao (logs de auditoria de agentes podem ser retidos anonimizados).
4. **And** existe a opcao "Exportar meus dados" (portabilidade).
5. **And** a exportacao gera um arquivo com todos os dados pessoais do trader (perfil, historico, operacoes) em formato estruturado (JSON ou CSV).
6. **And** o download fica disponivel por tempo limitado apos a geracao.
7. **And** todas as solicitacoes sao logadas para auditoria.

## Tasks / Subtasks

- [x] Task 1: Modelo de dados para solicitacoes LGPD (AC: 2, 6, 7)
  - [x] 1.1 Criar tabela/model `lgpd_requests` com tipo (`deletion`, `export`), status, user_id, requested_at, processed_at, expires_at, artifact_path, metadata_json.
  - [x] 1.2 Criar migration Alembic com indices por `user_id`, `type`, `status` e `requested_at`.
  - [x] 1.3 Definir estados validos e transicoes minimas (`requested` -> `processing` -> `completed`/`failed`).

- [x] Task 2: Service layer de privacidade e retencao (AC: 2, 3, 5, 6, 7)
  - [x] 2.1 Implementar `request_data_export(...)` com idempotencia para requests ativos e geracao do pacote estruturado (JSON inicial).
  - [x] 2.2 Implementar `request_account_deletion(...)` com confirmacao de prazo, marcacao de processamento e estrategia de anonimização.
  - [x] 2.3 Implementar rotina de anonimização para `User` e dados pessoais diretos, preservando logs de auditoria sem PII.
  - [x] 2.4 Definir TTL do artifact de exportacao (ex.: 24h) e validacao de expiracao no download.

- [x] Task 3: API REST para privacidade (AC: 1, 2, 4, 5, 6, 7)
  - [x] 3.1 Criar `GET /api/v1/auth/privacy/status` para listar requests do usuario autenticado.
  - [x] 3.2 Criar `POST /api/v1/auth/privacy/export` para solicitar exportacao.
  - [x] 3.3 Criar `POST /api/v1/auth/privacy/delete` para solicitar exclusao.
  - [x] 3.4 Criar `GET /api/v1/auth/privacy/export/{requestId}/download` com validacao de ownership + expiracao.
  - [x] 3.5 Manter wrapper de resposta `{data,error,meta}` em 100% das rotas.

- [x] Task 4: UX de configuracoes de privacidade (AC: 1, 2, 4, 6)
  - [x] 4.1 Evoluir pagina `frontend/src/app/settings/page.tsx` com secao "Privacidade e LGPD".
  - [x] 4.2 Adicionar CTA "Exportar meus dados" com feedback de status e disponibilidade do download.
  - [x] 4.3 Adicionar CTA "Solicitar exclusao dos meus dados" com confirmacao explicita de impacto e prazo.
  - [x] 4.4 Exibir expiracao do link de exportacao e estado da solicitacao.

- [x] Task 5: Auditoria e seguranca (AC: 3, 7)
  - [x] 5.1 Logar eventos de solicitacao/processamento/download (request_id, user_id, type, status) sem PII sensivel em texto puro.
  - [x] 5.2 Garantir autorizacao estrita: so o dono baixa o proprio export.
  - [x] 5.3 Aplicar validacao CSRF nas rotas POST (padrao existente de auth).

- [x] Task 6: Testes de regra, contrato e regressao (AC: 1-7)
  - [x] 6.1 Backend: testes de criacao de requests de export/delete e transicoes de status.
  - [x] 6.2 Backend: teste de expiracao de download e bloqueio apos TTL.
  - [x] 6.3 Backend: teste de ownership do download (nao permitir acesso cruzado entre usuarios).
  - [x] 6.4 Backend: teste de anonimização preservando logs sem PII.
  - [x] 6.5 Contrato: validar `{data,error,meta}` nas novas rotas de privacidade.
  - [x] 6.6 Frontend: testes da tela de configuracoes para estados de solicitacao e feedback.

## Dev Notes

### Contexto de negocio

- Esta story fecha o bloco LGPD do Epic 1 para direitos do titular: exclusao e portabilidade (FR57 e FR58).
- A experiencia deve ser self-service, auditavel e segura, com rastreabilidade completa de solicitacoes.

### Guardrails tecnicos obrigatorios

- Nao remover registros de auditoria operacionais; anonimizar campos pessoais quando necessario.
- Nao expor arquivos de exportacao sem ownership check e sem TTL.
- Nao quebrar fluxo de auth atual (refresh_token + csrf_token + wrapper `{data,error,meta}`).

### Arquitetura e conformidade

- Seguir padrao backend atual: regra em `services`, validacao/autorizacao em router/deps.
- Persistencia principal em PostgreSQL/SQLModel + migration Alembic.
- Se usar storage local no MVP, encapsular acesso para migracao futura a GCS sem reescrever contrato da API.
- LGPD: manter base legal e trilha de auditoria de cada solicitacao (quem, quando, o que, status).

### Reuso e continuidade (inteligencia da story anterior)

- Reusar pagina `frontend/src/app/settings/page.tsx` criada na Story 1.6 para evitar nova area redundante.
- Reusar padrao de respostas, CSRF e sessao implementado em `auth_router.py`, `deps.py` e `auth.ts`.
- Reusar estrategia de testes de contrato que ja cobre `meta` e `error` nas rotas de auth recentes.

### File structure requirements

- Backend (new/update):
  - `backend/app/models/lgpd_request.py` (new)
  - `backend/alembic/versions/<revision>_create_lgpd_requests.py` (new)
  - `backend/app/services/auth_service.py` (update: privacidade + anonimização)
  - `backend/app/api/v1/auth_router.py` (update: rotas de privacidade)
  - `backend/app/api/v1/deps.py` (update opcional para autorizacao especifica)
  - `backend/tests/test_auth.py` (update)
  - `backend/tests/test_rbac.py` (update se necessario para bloqueios)

- Frontend (new/update):
  - `frontend/src/app/settings/page.tsx` (update)
  - `frontend/src/lib/auth.ts` (update)
  - `frontend/src/stores/auth-store.ts` (update opcional para estado de requests)
  - `frontend/src/__tests__/auth-client.test.ts` (update)
  - `frontend/src/__tests__/settings-page.test.tsx` (new)

### Testing requirements

- Cobrir cenarios feliz, expiracao e acesso indevido.
- Validar que dados anonimizados nao carregam email/nome original em entidades expostas.
- Garantir que endpoints novos respeitam contrato padrao `{data,error,meta}`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 1.7: LGPD - Exclusao e Portabilidade de Dados]
- [Source: _bmad-output/planning-artifacts/prd.md#Domain-Specific Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#Authentication & Security]
- [Source: _bmad-output/implementation-artifacts/1-6-assessment-inicial-e-configuracao-de-ambiente.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Backend: `cd backend && .venv/bin/python -m pytest -q` -> `64 passed`.
- Frontend: `cd frontend && npm test -- --run` -> `31 passed`.
- Frontend lint: `cd frontend && npm run lint` -> sem erros (2 warnings preexistentes em `schema-validation.test.ts`).

### Completion Notes List

- Modelo `LgpdRequest` e migration adicionados para trilha de solicitacoes LGPD.
- Novas rotas de privacidade implementadas: status, exportacao, exclusao e download.
- Exportacao gera artifact JSON local com TTL de 24h e bloqueio por ownership.
- Exclusao anonimiza PII do usuario, revoga sessoes e preserva trilha auditavel.
- Frontend de configuracoes atualizado com secao LGPD, CTAs e feedback de status/download.
- Testes backend/frontend ampliados para fluxo feliz, expiracao, ownership e anonimização.
- Status atualizado para `review`.

### File List

- _bmad-output/implementation-artifacts/1-7-lgpd-exclusao-e-portabilidade-de-dados.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- .gitignore (modified)
- backend/app/models/lgpd_request.py (new)
- backend/app/models/__init__.py (modified)
- backend/alembic/versions/20260304_013000_create_lgpd_requests.py (new)
- backend/app/services/auth_service.py (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/tests/test_auth.py (modified)
- frontend/src/lib/auth.ts (modified)
- frontend/src/app/settings/page.tsx (modified)
- frontend/src/__tests__/settings-page.test.tsx (new)
