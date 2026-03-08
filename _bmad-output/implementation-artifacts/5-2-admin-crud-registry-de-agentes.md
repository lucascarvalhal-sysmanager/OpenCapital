# Story 5.2: Admin CRUD Registry de Agentes

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a admin,
I want cadastrar, editar, ativar/desativar e remover agentes de IA no registry,
so that eu gerencie o ecossistema de agentes disponivel para os traders.

## Acceptance Criteria

1. **Given** um admin autenticado em `/admin/agents`
   **When** o admin cadastra um novo agente
   **Then** formulario aceita: nome, descricao, tipo, mercados[], status, engineEndpoint, config{}
   **And** documento e criado na colecao `agent_configs/{agentId}`
   **And** campos `createdAt`, `updatedAt` e `createdBy` sao preenchidos automaticamente
2. **Given** um admin editando um agente existente
   **When** o admin salva as alteracoes
   **Then** documento e atualizado no Firestore com `updatedAt` atualizado
3. **Given** um admin ativando/desativando um agente
   **When** o admin altera o status
   **Then** campo `status` e atualizado (`active`/`inactive`)
   **And** alteracao reflete imediatamente na visualizacao do trader
4. **Given** um admin removendo um agente
   **When** o admin confirma a remocao
   **Then** documento e removido da colecao `agent_configs`

## Tasks / Subtasks

- [x] Backend: API admin para CRUD de `agent_configs` (AC: 1, 2, 3, 4)
- [x] Criar router dedicado `backend/app/api/v1/admin_agents_router.py` com endpoints:
- [x] `POST /api/v1/admin/agents`
- [x] `GET /api/v1/admin/agents`
- [x] `GET /api/v1/admin/agents/{id}`
- [x] `PATCH /api/v1/admin/agents/{id}`
- [x] `DELETE /api/v1/admin/agents/{id}`
- [x] Proteger todos endpoints com `get_current_user` + `require_role("admin")`
- [x] Registrar router no `backend/app/main.py`

- [x] Backend: service e validacoes de dominio (AC: 1, 2, 3, 4)
- [x] Criar `backend/app/services/admin_agent_registry_service.py`
- [x] Implementar validacao de payload (campos obrigatorios, enums, arrays)
- [x] Normalizar e validar `markets[]` (`B3`, `indice`, `cripto`) sem duplicados
- [x] Validar `status` (`active`/`inactive`)
- [x] Garantir preenchimento automatico de `created_at`, `updated_at`, `created_by`
- [x] Em update, preservar `created_at` e `created_by`
- [x] Em delete, remover documento e retornar `204`
- [x] Garantir respostas no wrapper padrao `{data, meta}` e erros `{error, meta}`

- [x] Backend: schemas Pydantic v2 (AC: 1, 2, 3)
- [x] Criar/atualizar schemas em `backend/app/schemas/agent.py` para create/update/read/list
- [x] Garantir alias e serializacao `snake_case` no contrato de API

- [x] Frontend: pagina admin de gestao de agentes (AC: 1, 2, 3, 4)
- [x] Criar rota `frontend/src/app/(admin)/admin/agents/page.tsx`
- [x] Criar componentes em `frontend/src/components/admin/agents/`:
- [x] `AgentRegistryTable.tsx` (listagem + busca/filtros)
- [x] `AgentFormDialog.tsx` (create/edit)
- [x] `AgentStatusToggle.tsx` (active/inactive)
- [x] `AgentDeleteDialog.tsx` (confirmacao)
- [x] Exibir loading, empty state, erro amigavel, estado de submit

- [x] Frontend: integracao API e atualizacao de UI trader (AC: 3)
- [x] Consumir API admin via `frontend/src/lib/api-client.ts`
- [x] Manter convencao snake_case <-> camelCase atual
- [x] Invalidar/refetch de listagens relevantes apos create/update/delete
- [x] Garantir que alteracao de status impacte imediatamente a tela `/agents` do trader

- [x] Qualidade e testes (AC: 1, 2, 3, 4)
- [x] Backend: testes de autorizacao RBAC, validacao de payload, create/read/update/delete, not found
- [x] Frontend: testes de render da tabela, formulario create/edit, toggle de status, delete com confirmacao
- [x] Regressao: validar que fluxo trader de `frontend/src/app/(auth)/agents/*` continua funcional

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Esta story e a continuidade direta da 5.1:
- 5.1 entregou leitura para trader (`/agents` e `/agents/{id}`) e filtros de visualizacao.
- 5.2 entrega escrita/admin sobre a mesma colecao `agent_configs`.
- Dependencia para proximas historias:
- 5.3 usa metadados do registry para integracao com Agent Engine (timeout/circuit breaker por agente).
- 5.5 depende do estado de agentes para paginas com WebSocket.

### Technical Requirements

- Colecao alvo: `agent_configs/{agentId}`.
- Campos minimos do documento:
- `name`, `description`, `type`, `markets[]`, `status`, `engine_endpoint`, `config`, `created_at`, `updated_at`, `created_by`.
- Contratos API admin devem seguir wrapper padrao:
- Sucesso: `{data, meta}`
- Erro: `{error, meta}`
- Regras obrigatorias:
- Apenas role `admin` pode criar/editar/ativar/desativar/remover.
- Frontend nao escreve no Firestore direto; sempre via API backend.
- Atualizacao de status deve ser refletida na UX trader sem atraso perceptivel.

### Architecture Compliance

- Seguir boundaries existentes:
- Router em `backend/app/api/v1`
- Regras de negocio em `backend/app/services`
- Schemas em `backend/app/schemas`
- Pagina admin em `frontend/src/app/(admin)/admin/agents`
- Componentes admin em `frontend/src/components/admin/agents`
- Padroes obrigatorios:
- Backend/API/Firestore em `snake_case`
- Frontend em `camelCase`
- Error handling padrao de middleware + wrapper
- RBAC em todos endpoints via dependency injection

### Library / Framework Requirements

- Baseline atual do repositorio (confirmado em 2026-03-07):
- Frontend: `next@16.0.10`, `react@19.2.0`, `firebase@12.10.0`, `zustand@5.0.11`
- Backend: `fastapi==0.135.0`, `uvicorn==0.35.0`, `pydantic==2.11.7`, `firebase-admin==7.1.0`
- Diretriz para esta story:
- Nao fazer upgrade de stack nesta entrega.
- Implementar compativel com baseline atual para evitar drift de sprint.

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/api/v1/admin_agents_router.py` (novo)
- `backend/app/services/admin_agent_registry_service.py` (novo)
- `backend/app/schemas/agent.py` (alterar/estender)
- `backend/app/main.py` (registrar router)
- `backend/tests/api/test_admin_agents_router.py` (novo)
- `backend/tests/services/test_admin_agent_registry_service.py` (novo)

- Frontend (novos/alterados esperados):
- `frontend/src/app/(admin)/admin/agents/page.tsx` (novo)
- `frontend/src/components/admin/agents/AgentRegistryTable.tsx` (novo)
- `frontend/src/components/admin/agents/AgentFormDialog.tsx` (novo)
- `frontend/src/components/admin/agents/AgentStatusToggle.tsx` (novo)
- `frontend/src/components/admin/agents/AgentDeleteDialog.tsx` (novo)
- `frontend/src/components/admin/agents/*.test.tsx` (novos)
- `frontend/src/lib/route-guards.ts` (se necessario para rota)

### Testing Requirements

- Backend:
- `403` para qualquer role diferente de `admin`
- Validacao de payload invalido retorna `400/422` conforme padrao existente
- `POST` cria documento com campos automaticos (`created_at`, `updated_at`, `created_by`)
- `PATCH` atualiza `updated_at` e preserva `created_at`/`created_by`
- `DELETE` remove documento e retorna `204`
- `404` para id inexistente

- Frontend:
- Listagem admin renderiza tabela/cards com dados de agentes
- Create/edit via dialog funciona e exibe feedback de sucesso/erro
- Toggle de status reflete no estado local e apos refetch
- Delete exige confirmacao explicita antes de remover
- Estados `loading`, `empty`, `error` cobertos

- Regressao:
- Fluxo trader (`/agents` e `/agents/[id]`) segue funcional apos alteracoes admin

### Previous Story Intelligence

Aprendizados reaproveitaveis da story 5.1:
- Ja existe padrao de leitura de registry no backend em `agents_router.py` + `agent_registry_service.py`.
- Ja existe padrao de filtros por `market` e `type`, incluindo sanitizacao.
- Ja existe UI trader com diferencia visual para agentes inativos.
- Ja existe navegacao protegida e ajustes recentes em route guards.

Aplicacao pratica na 5.2:
- Reaproveitar estruturas e utilitarios existentes em vez de criar um fluxo paralelo.
- Manter consistencia de contrato API para evitar regressao nos componentes trader.
- Reusar padrao de testes adotado em 5.1 (API + service + componentes).

### Git Intelligence Summary

Commits recentes relevantes (ultimos 5):
- `025fef4` feat(agents): implement trader registry pages and fix auth redirects
- `74cce9a` feat(admin): implement education CRUD and role-based routing
- `1ffb123` feat(ui): fix primary button contrast and add light/dark theme toggle
- `f07b0c3` feat(education): implement materials library with signed download URLs

Insights para implementacao:
- Existe padrao consolidado de CRUD admin (educacao) para reaproveitar naming, roteamento e testes.
- Alteracoes recentes de route guards podem impactar nova rota admin; validar regressao cedo.
- Evitar mexer em temas/layout global sem necessidade para reduzir risco colateral.

### Latest Tech Information

Pesquisa de versoes oficiais (npm/PyPI, verificado em 2026-03-07):
- npm:
- `next`: **16.1.6** (repo atual: 16.0.10)
- `react`: **19.2.4** (repo atual: 19.2.0)
- `firebase`: **12.10.0** (repo atual: 12.10.0)
- `zustand`: **5.0.11** (repo atual: 5.0.11)
- PyPI:
- `fastapi`: **0.135.1** (repo atual: 0.135.0)
- `uvicorn`: **0.41.0** (repo atual: 0.35.0)
- `pydantic`: **2.12.5** (repo atual: 2.11.7)
- `firebase-admin`: **7.2.0** (repo atual: 7.1.0)

Diretriz para esta story:
- Manter baseline atual (sem upgrades) para foco em entrega funcional do CRUD admin.
- Registrar possivel hardening tecnico de dependencias como follow-up separado de plataforma.

### Security / Compliance Notes

- RBAC admin obrigatorio em todos endpoints de escrita.
- Sanitizar `config` e impedir armazenamento de segredos sensiveis em texto plano.
- Validar e normalizar entradas de formulario no backend (nao confiar apenas no frontend).
- Manter rastreabilidade de autoria (`created_by`) para auditoria administrativa.
- Seguir padrao de logs estruturados sem vazar dados sensiveis.

### Project Structure Notes

- Alinhado com arquitetura definida para separacao `admin` vs `trader`.
- Esta story fecha o ciclo do registry no MVP:
- 5.1: leitura trader
- 5.2: escrita admin
- Isso habilita backlog tecnico de integracao (5.3/5.5) com base configuravel via painel.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.2-Admin-CRUD-Registry-de-Agentes]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-de-IA--Infraestrutura]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#AdminPanel]
- [Source: _bmad-output/implementation-artifacts/5-1-registry-de-agentes-visualizacao-trader.md]
- [Source: https://registry.npmjs.org/next/latest]
- [Source: https://registry.npmjs.org/react/latest]
- [Source: https://registry.npmjs.org/firebase/latest]
- [Source: https://registry.npmjs.org/zustand/latest]
- [Source: https://pypi.org/pypi/fastapi/json]
- [Source: https://pypi.org/pypi/uvicorn/json]
- [Source: https://pypi.org/pypi/pydantic/json]
- [Source: https://pypi.org/pypi/firebase-admin/json]

## Story Completion Status

- Story status definido para `review`.
- Nota de conclusao: Implementacao da story concluida com CRUD admin completo para `agent_configs`, testes e validacoes executados.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story selecionada via sprint status: `5-2-admin-crud-registry-de-agentes`.
- Backend implementado: `admin_agents_router` + `admin_agent_registry_service` com RBAC admin, validacao forte de payload, CRUD completo e resposta padrao `{data, meta}`.
- Frontend implementado: nova rota `/admin/agents` com listagem, busca/filtro por tipo, create/edit em dialog, toggle de status e delete com confirmacao.
- Navegacao admin atualizada em `AppHeader` e painel admin com acesso direto para gestao de agentes.
- Testes executados:
- `.venv/bin/pytest -q backend/tests/services/test_admin_agent_registry_service.py backend/tests/api/test_admin_agents_router.py` (7 passed)
- `.venv/bin/pytest -q` (97 passed)
- `npm test` (frontend, 66 passed)
- `npx eslint` nos arquivos alterados da story (passou)
- `npm run type-check` (passou)
- `.venv/bin/ruff check` nos arquivos alterados da story (passou)
- Observacoes de baseline do repositorio:
- `npm run lint` completo ainda falha em arquivo preexistente `frontend/src/components/theme-toggle.tsx`.
- `.venv/bin/ruff check backend` completo ainda aponta pendencias preexistentes em `backend/app/services/education_service.py` e `backend/tests/services/test_admin_education_service.py`.

### Completion Notes List

- Endpoints admin de agentes entregues:
- `GET /api/v1/admin/agents`
- `GET /api/v1/admin/agents/{id}`
- `POST /api/v1/admin/agents`
- `PATCH /api/v1/admin/agents/{id}`
- `DELETE /api/v1/admin/agents/{id}` (`204`)
- Campos de auditoria implementados no backend (`created_at`, `updated_at`, `created_by`, `updated_by`) com preservacao correta em update.
- Sanitizacao de seguranca implementada para `config`: chaves sensiveis bloqueadas com erro de validacao.
- Formulario admin entregue com os campos da AC (`name`, `description`, `type`, `markets`, `status`, `engine_endpoint`, `config`).
- Alteracoes de status no admin atualizam o registro e passam a refletir na UX trader apos recarga da listagem.
- Cobertura de testes adicionada para service/router backend e componentes/pagina frontend.

### File List

- backend/app/api/v1/admin_agents_router.py
- backend/app/main.py
- backend/app/schemas/agent.py
- backend/app/services/admin_agent_registry_service.py
- backend/tests/api/test_admin_agents_router.py
- backend/tests/services/test_admin_agent_registry_service.py
- frontend/src/app/(admin)/admin/page.tsx
- frontend/src/app/(admin)/admin/agents/page.tsx
- frontend/src/app/(admin)/admin/agents/page.test.tsx
- frontend/src/components/admin/agents/types.ts
- frontend/src/components/admin/agents/AgentRegistryTable.tsx
- frontend/src/components/admin/agents/AgentRegistryTable.test.tsx
- frontend/src/components/admin/agents/AgentFormDialog.tsx
- frontend/src/components/admin/agents/AgentFormDialog.test.tsx
- frontend/src/components/admin/agents/AgentStatusToggle.tsx
- frontend/src/components/admin/agents/AgentDeleteDialog.tsx
- frontend/src/components/app-header.tsx
- _bmad-output/implementation-artifacts/5-2-admin-crud-registry-de-agentes.md
- _bmad-output/implementation-artifacts/sprint-status.yaml

## Change Log

- 2026-03-07: Implementacao completa da story 5.2 (CRUD admin de agentes no backend, interface admin no frontend, testes e atualizacao de status para review).
