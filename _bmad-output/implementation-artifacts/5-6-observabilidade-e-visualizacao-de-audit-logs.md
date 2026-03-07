# Story 5.6: Observabilidade e Visualizacao de Audit Logs

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a admin da plataforma,
I want visualizar audit logs dos agentes em uma interface administrativa com filtros e paginacao,
so that eu consiga monitorar execucoes, diagnosticar falhas e auditar o comportamento dos agentes sem depender do console Firebase.

## Acceptance Criteria

1. **Given** um admin autenticado
   **When** acessa endpoint de logs administrativos
   **Then** API `GET /api/v1/admin/audit-logs` retorna logs de `audit_logs` com wrapper `{data, meta}`
   **And** suporta filtros por `agent_id`, `user_id`, `request_id`, `action`, `date_from`, `date_to`
   **And** suporta paginacao por cursor/limit ou page/page_size (padrao definido na implementacao)
   **And** ordenacao por timestamp decrescente (mais recente primeiro)
2. **Given** um admin autenticado no frontend
   **When** acessa `/admin/audit-logs`
   **Then** lista de logs e exibida em tabela com colunas minimas: timestamp, agent_id, user_id, action, request_id, status
   **And** filtros sao aplicados sem recarregar pagina
   **And** loading, empty state e erro sao tratados
3. **Given** usuario sem permissao admin
   **When** tenta acessar API ou pagina de audit logs
   **Then** recebe `403` e nao visualiza dados
4. **Given** payloads extensos/sensiveis nos logs
   **When** admin visualiza detalhes
   **Then** dados sao apresentados de forma truncada/sanitizada (sem segredos)
   **And** nao ha exposicao de campos sensiveis proibidos

## Tasks / Subtasks

- [ ] Backend: criar endpoint admin de leitura de audit logs (AC: 1, 3)
- [ ] Criar `backend/app/api/v1/admin_audit_logs_router.py`
- [ ] Expor `GET /api/v1/admin/audit-logs` protegido com `require_role("admin")`
- [ ] Registrar router em `backend/app/main.py`

- [ ] Backend: service de consulta com filtros e paginacao (AC: 1, 4)
- [ ] Criar `backend/app/services/admin_audit_logs_service.py`
- [ ] Implementar leitura da colecao `audit_logs` com `order_by(timestamp, DESC)`
- [ ] Implementar filtros opcionais (`agent_id`, `user_id`, `request_id`, `action`, periodo)
- [ ] Implementar paginacao e metadados (`page`, `page_size`, `has_next`, `next_cursor` se cursor)
- [ ] Sanitizar campos sensiveis de `inputData/decision/result` antes do retorno

- [ ] Backend: contrato de resposta e validacao de entrada (AC: 1)
- [ ] Definir schema de query params no router
- [ ] Validar limites de pagina (`page_size` maximo)
- [ ] Retornar erros padronizados (`VALIDATION_ERROR`, `FORBIDDEN`)

- [ ] Frontend: pagina admin de audit logs (AC: 2, 3)
- [ ] Criar `frontend/src/app/(admin)/admin/audit-logs/page.tsx`
- [ ] Criar componentes em `frontend/src/components/admin/audit-logs/` (tabela + filtros)
- [ ] Integrar com `apiRequest("/api/v1/admin/audit-logs")`
- [ ] Exibir loading, estado vazio e mensagem de erro
- [ ] Adicionar link para "Audit Logs" na home admin e menu de navegacao admin

- [ ] Testes automatizados (AC: 1, 2, 3, 4)
- [ ] Criar `backend/tests/services/test_admin_audit_logs_service.py`
- [ ] Criar `backend/tests/api/test_admin_audit_logs_router.py`
- [ ] Criar `frontend/src/app/(admin)/admin/audit-logs/page.test.tsx`
- [ ] Cobrir filtro, paginacao e erro 403

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Sequencia do epic:
- 5.3 entregou infraestrutura de invocacao Agent Engine.
- 5.4 entregou gravacao de auditoria e feedback.
- 5.5 vai cobrir WebSocket.
- 5.6 complementa 5.4 com observabilidade operacional via painel admin.

### Technical Requirements

- Fonte primária: colecao `audit_logs` (append-only) criada/atualizada por backend.
- Campos esperados da colecao (com tolerancia a variacao de eventos):
- `timestamp`, `agentId`, `userId`, `action`, `requestId`, `decision`, `result`, `inputData`, `justification`.
- Filtros obrigatorios na API:
- `agent_id`, `user_id`, `request_id`, `action`, `date_from`, `date_to`, `page`, `page_size`.
- Retorno deve evitar payload bruto gigante para tabela; detalhes completos podem ficar em drawer/modal.

### Architecture Compliance

- Regras arquiteturais do projeto a manter:
- RBAC obrigatorio em endpoint admin (`require_role("admin")`).
- Wrapper padrao `{data, meta}` / `{error, meta}`.
- Service dedicado em `backend/app/services`.
- Frontend consome somente API REST (sem acesso direto ao Firestore).
- Sanitizacao de campos sensiveis antes de retornar ao frontend.

### Library / Framework Requirements

- Reusar stack atual:
- FastAPI + Pydantic v2 no backend.
- Next.js App Router no frontend.
- Sem introduzir novas dependencias para grid/tabela neste momento.

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/api/v1/admin_audit_logs_router.py` (novo)
- `backend/app/services/admin_audit_logs_service.py` (novo)
- `backend/app/main.py` (incluir router)
- `backend/tests/api/test_admin_audit_logs_router.py` (novo)
- `backend/tests/services/test_admin_audit_logs_service.py` (novo)

- Frontend (novos/alterados esperados):
- `frontend/src/app/(admin)/admin/audit-logs/page.tsx` (novo)
- `frontend/src/components/admin/audit-logs/AuditLogsTable.tsx` (novo)
- `frontend/src/components/admin/audit-logs/AuditLogsFilters.tsx` (novo)
- `frontend/src/app/(admin)/admin/page.tsx` (link para audit logs)
- `frontend/src/components/app-header.tsx` (atalho admin opcional)
- `frontend/src/app/(admin)/admin/audit-logs/page.test.tsx` (novo)

### Testing Requirements

- Backend:
- Admin autenticado recebe lista paginada com filtros aplicados.
- Nao-admin recebe `403`.
- Validacoes de query params retornam `400/422` conforme padrao.
- Sanitizacao de campos sensiveis coberta por teste.

- Frontend:
- Render da lista com dados.
- Aplicacao de filtro chama endpoint com query params corretos.
- Empty state e erro renderizam corretamente.

### Previous Story Intelligence

Aprendizados reutilizaveis:
- 5.4 ja padronizou `audit_service` e colecao `audit_logs`.
- Padrao admin CRUD ja estabelecido em `admin_agents_router` e `admin_education_router`.
- UI admin existente usa App Router com padrao de pagina e componentes reutilizaveis.

Aplicacao pratica:
- Reusar conventions de query/paginacao dos modulos admin existentes.
- Evitar inventar novo padrao de resposta.
- Priorizar consulta eficiente no Firestore usando indices ja definidos para `agentId+timestamp` e `userId+timestamp`.

### Git Intelligence Summary

Commits recentes relevantes:
- `a9da3bb` feat(agents): add per-user session context and onboarding state model
- `c0411f7` feat(agents): implement story 5.4 audit logs and feedback flow
- `b882dbb` feat(agent-engine): implement story 5.3 invoke infra and fallback UI

Insights acionaveis:
- Dominio de agentes segue padrao consistente de router + service + testes.
- Story 5.6 deve ser incremental e sem refatoracao ampla do dominio.

### Security / Compliance Notes

- Nunca retornar segredos/token em `inputData`, `decision` ou `result`.
- Aplicar mascaramento/truncamento para payloads longos e dados sensiveis.
- Garantir trilha de auditoria somente leitura nesta story (sem update/delete).

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `architecture.md`, stories 5.3/5.4, e codigo atual do repositorio.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-de-IA--Infraestrutura]
- [Source: _bmad-output/implementation-artifacts/5-3-infraestrutura-agent-engine.md]
- [Source: _bmad-output/implementation-artifacts/5-4-audit-logs-e-sistema-de-feedback.md]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#Enforcement-Guidelines]
- [Source: backend/app/services/audit_service.py]
- [Source: backend/app/api/v1/admin_agents_router.py]
- [Source: backend/app/api/v1/admin_education_router.py]
- [Source: frontend/src/app/(admin)/admin/page.tsx]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Observability story created with implementation-ready backend/frontend scope.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story alvo definida por solicitacao do usuario: `5-6`.
- Contexto analisado: sprint status, epics, story 5.4, arquitetura, padroes admin existentes e commits recentes.

### Completion Notes List

- Story 5.6 criada para fechar gap de observabilidade apontado apos 5.4.
- Escopo inclui endpoint admin, UI admin e testes, sem alterar contratos ja estaveis.

### File List

- _bmad-output/implementation-artifacts/5-6-observabilidade-e-visualizacao-de-audit-logs.md

## Change Log

- 2026-03-07: Story 5.6 criada com escopo de observabilidade e visualizacao de audit logs.
