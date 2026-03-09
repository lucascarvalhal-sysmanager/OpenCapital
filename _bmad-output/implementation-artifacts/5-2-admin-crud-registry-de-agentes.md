# Story 5.2: Admin CRUD Registry de Agentes com Metadata de Runtime

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a admin,
I want cadastrar, editar, ativar/desativar e remover agentes de IA no registry com metadata de runtime,
so that eu gerencie corretamente a experiencia entregue aos traders.

## Acceptance Criteria

1. **Given** um admin autenticado em `/admin/agents`
   **When** o admin cadastra um novo agente
   **Then** formulario aceita: nome, descricao, tipo, mercados[], status, runtimeEndpoint, interactionMode, transportMode, resultMode, rendererKey, supportsSession, inputSchema e config{}
   **And** documento e criado na colecao `agent_configs/{agentId}`
   **And** campos createdAt, updatedAt e createdBy sao preenchidos automaticamente

2. **Given** um admin editando um agente existente
   **When** o admin salva as alteracoes
   **Then** documento e atualizado no Firestore com updatedAt atualizado
   **And** validacoes impedem combinacoes invalidas entre `interactionMode`, `transportMode`, `resultMode` e `supportsSession`

3. **Given** um admin ativando/desativando um agente
   **When** o admin altera o status
   **Then** campo `status` e atualizado (active/inactive)
   **And** alteracao reflete imediatamente na visualizacao do trader

4. **Given** um admin removendo um agente
   **When** o admin confirma a remocao
   **Then** documento e removido da colecao `agent_configs`

## Tasks / Subtasks

- [x] Backend: expandir schema Pydantic `AdminAgentPayload` com novos campos (AC: 1, 2)
  - [x] Alterar `backend/app/schemas/agent.py`: adicionar `runtime_endpoint`, `interaction_mode`, `transport_mode`, `result_mode`, `renderer_key`, `supports_session`, `input_schema`
  - [x] Remover campo legado `engine_endpoint` (substituido por `runtime_endpoint`)
  - [x] Usar `Literal` do Pydantic v2 para enums: `interaction_mode` (conversation|action), `transport_mode` (request_response|stream), `result_mode` (markdown|structured_json)
  - [x] Marcar `renderer_key` e `input_schema` como opcionais (Optional)
  - [x] Marcar `supports_session` como `bool` com default `False`

- [x] Backend: adicionar validacoes de negocio no service (AC: 2)
  - [x] Alterar `backend/app/services/admin_agent_registry_service.py`
  - [x] Validar combinacoes invalidas:
    - `interaction_mode=action` + `supports_session=true` → erro 400
    - `transport_mode=stream` + `interaction_mode=action` → erro 400
    - `result_mode=structured_json` sem `renderer_key` → warning (fallback existe, log mas nao bloqueia)
  - [x] Validar `input_schema` como JSON Schema sintaticamente valido quando presente
  - [x] Validar `runtime_endpoint` como URL valida (https:// ou http:// para dev)

- [x] Backend: retrocompatibilidade de dados (AC: 1, 2)
  - [x] Em leitura: tratar docs existentes com `engine_endpoint` como `runtime_endpoint`
  - [x] Defaults para docs legados sem novos campos: `interaction_mode=conversation`, `transport_mode=request_response`, `result_mode=markdown`, `supports_session=true`

- [x] Frontend: expandir tipos TypeScript (AC: 1, 2)
  - [x] Alterar `frontend/src/components/admin/agents/types.ts`
  - [x] Adicionar tipos: `InteractionMode = "conversation" | "action"`, `TransportMode = "request_response" | "stream"`, `ResultMode = "markdown" | "structured_json"`
  - [x] Expandir `AdminAgent` e `AdminAgentPayload` com novos campos
  - [x] Substituir `engine_endpoint` por `runtimeEndpoint` (camelCase)

- [x] Frontend: expandir formulario `AgentFormDialog` (AC: 1, 2)
  - [x] Alterar `frontend/src/components/admin/agents/AgentFormDialog.tsx`
  - [x] Substituir campo `engineEndpoint` por `runtimeEndpoint` (Input text, obrigatorio)
  - [x] Adicionar Select para `interactionMode` (conversation | action)
  - [x] Adicionar Select para `transportMode` (request_response | stream)
  - [x] Adicionar Select para `resultMode` (markdown | structured_json)
  - [x] Adicionar Input para `rendererKey` (opcional, visivel quando `resultMode=structured_json`)
  - [x] Adicionar Checkbox para `supportsSession` (visivel quando `interactionMode=conversation`)
  - [x] Adicionar Textarea para `inputSchema` (JSON, opcional, com validacao de parse)
  - [x] Implementar visibilidade condicional: quando `interactionMode=action`, forcar `transportMode=request_response` e esconder `supportsSession`

- [x] Frontend: atualizar tabela de registry (AC: 1, 3)
  - [x] Alterar `frontend/src/components/admin/agents/AgentRegistryTable.tsx`
  - [x] Exibir badges para `interactionMode` e `transportMode` nos cards
  - [x] Adicionar filtro por `interactionMode` no dropdown existente

- [x] Testes backend (AC: 1, 2, 3, 4)
  - [x] Alterar `backend/tests/api/test_admin_agents_router.py`
  - [x] Alterar `backend/tests/services/test_admin_agent_registry_service.py`
  - [x] Testar criacao com payload expandido (novos campos)
  - [x] Testar validacao: `action + supports_session=true` → 400
  - [x] Testar validacao: `action + stream` → 400
  - [x] Testar retrocompatibilidade: leitura de doc com `engine_endpoint`
  - [x] Testar CRUD completo com novos campos

- [x] Testes frontend (AC: 1, 2)
  - [x] Alterar `frontend/src/components/admin/agents/AgentFormDialog.test.tsx`
  - [x] Alterar `frontend/src/components/admin/agents/AgentRegistryTable.test.tsx`
  - [x] Testar visibilidade condicional dos campos
  - [x] Testar validacao de JSON no campo `inputSchema`
  - [x] Testar badges de `interactionMode` na tabela

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes, Runtime Abstraction & Experiencias de Interacao**
- **CORRECT-COURSE 2026-03-08:** esta story foi redefinida. O correct-course aprovado migra o Epic 5 de `Agent Engine/WebSocket-first` para `runtime abstraction` com modos `conversation/action` e streaming sob demanda.
- Story 5.1 (review) entregou visualizacao trader com campos basicos.
- Story 5.2 original (review) entregou CRUD admin com `engine_endpoint` e campos basicos.
- **Esta recriacao** expande o CRUD admin com 7 novos campos de metadata de runtime conforme correct-course.
- Stories 5.3 (runtime provider), 5.5 (dual interaction modes) e 5.7 (renderer registry) dependem dos metadados cadastrados aqui.

### Technical Requirements

- **Colecao Firestore:** `agent_configs/{agentId}`
- **Campos do documento APOS esta story:**
  - `name` (string, obrigatorio)
  - `description` (string, obrigatorio)
  - `type` (string, obrigatorio)
  - `markets` (list[string], obrigatorio: B3, indice, cripto)
  - `status` (string: active | inactive)
  - `runtime_endpoint` (string, obrigatorio) — SUBSTITUI `engine_endpoint`
  - `interaction_mode` (string: conversation | action)
  - `transport_mode` (string: request_response | stream)
  - `result_mode` (string: markdown | structured_json)
  - `renderer_key` (string | null, opcional)
  - `supports_session` (boolean, default false)
  - `input_schema` (dict | null, opcional, JSON Schema)
  - `config` (dict, opcional, metadata customizada)
  - `created_at`, `updated_at` (auto)
  - `created_by`, `updated_by` (auto)
- **Regras de validacao cruzada:**
  - `interaction_mode=action` → `supports_session` DEVE ser `false`
  - `interaction_mode=action` → `transport_mode` DEVE ser `request_response`
  - `result_mode=structured_json` sem `renderer_key` → log warning (nao bloqueia, fallback `JsonFallbackCard` existe)
- **Endpoints (contratos existentes, manter):**
  - `GET /api/v1/admin/agents`
  - `GET /api/v1/admin/agents/{id}`
  - `POST /api/v1/admin/agents`
  - `PATCH /api/v1/admin/agents/{id}`
  - `DELETE /api/v1/admin/agents/{id}`
- **Wrapper de resposta:** `{data, meta}` / `{error, meta}`

### Architecture Compliance

- Router: `backend/app/api/v1/admin_agents_router.py` (existente, alterar)
- Service: `backend/app/services/admin_agent_registry_service.py` (existente, alterar)
- Schema: `backend/app/schemas/agent.py` (existente, alterar)
- Frontend admin: `frontend/src/app/(admin)/admin/agents/` (existente, alterar)
- Componentes: `frontend/src/components/admin/agents/` (existentes, alterar)
- **Naming backend/API/Firestore:** `snake_case` (`runtime_endpoint`, `interaction_mode`)
- **Naming frontend:** `camelCase` (`runtimeEndpoint`, `interactionMode`)
- Conversao automatica via interceptor em `api-client.ts`
- Frontend NUNCA escreve diretamente no Firestore

### Library / Framework Requirements

- Manter pins atuais, NAO fazer upgrade:
  - Backend: `fastapi==0.135.0`, `pydantic==2.11.7`, `firebase-admin==7.1.0`
  - Frontend: `next@16.0.10`, `react@19.2.0`, `firebase@12.10.0`
  - UI: `shadcn/ui`, `tailwind@4`, `lucide-react`
- Usar `Literal` do Pydantic v2 para enums de campos (nao criar classes Enum)
- Usar componentes shadcn/ui existentes: `Select`, `Checkbox`, `Input`, `Textarea`
- NAO adicionar dependencias novas

### File Structure Requirements

- **Backend (ALTERAR — todos ja existem):**
  - `backend/app/schemas/agent.py` — expandir `AdminAgentPayload`
  - `backend/app/services/admin_agent_registry_service.py` — adicionar validacoes cruzadas
  - `backend/app/api/v1/admin_agents_router.py` — ajustar se necessario
  - `backend/tests/api/test_admin_agents_router.py` — expandir testes
  - `backend/tests/services/test_admin_agent_registry_service.py` — expandir testes
- **Frontend (ALTERAR — todos ja existem):**
  - `frontend/src/components/admin/agents/types.ts` — expandir tipos
  - `frontend/src/components/admin/agents/AgentFormDialog.tsx` — expandir formulario
  - `frontend/src/components/admin/agents/AgentRegistryTable.tsx` — badges e filtro
  - `frontend/src/components/admin/agents/AgentFormDialog.test.tsx` — expandir testes
  - `frontend/src/components/admin/agents/AgentRegistryTable.test.tsx` — expandir testes
- **NAO criar arquivos novos** — esta story apenas expande os existentes

### Testing Requirements

- Backend:
  - Criacao com payload completo (novos campos) retorna `201`
  - Criacao sem `runtime_endpoint` retorna `400`
  - `action + supports_session=true` retorna `400`
  - `action + stream` retorna `400`
  - Update parcial preserva campos nao enviados
  - Delete remove documento e retorna `204`
  - Nao-admin recebe `403`
  - Retrocompatibilidade: leitura de doc com `engine_endpoint` funciona
- Frontend:
  - Formulario renderiza todos os campos novos
  - Campos condicionais: `supportsSession` esconde quando `interactionMode=action`
  - Campos condicionais: `rendererKey` aparece quando `resultMode=structured_json`
  - JSON invalido em `inputSchema` mostra erro de validacao
  - Badges de `interactionMode` e `transportMode` visiveis na tabela
  - Filtro por `interactionMode` funciona

### Previous Story Intelligence

**Story 5.1 (review):**
- Padrao de router + service + testes consolidado no dominio de agentes
- `_sanitize_config()` filtra chaves sensiveis — manter para novos campos
- Testes usam `FakeDB` para isolamento — reusar pattern
- Frontend usa `apiRequest()` com conversao automatica snake/camel

**Story 5.2 original (review — implementacao anterior ao correct-course):**
- CRUD admin completo ja entregue com `engine_endpoint` e campos basicos
- Formulario em dialog modal com JSON textarea para config
- Tabela com cards, busca, filtro por tipo, botoes de acao
- Toggle de status e delete com confirmacao ja funcionais
- Testes de RBAC, validacao de payload e CRUD passando
- **O que muda:** expandir schema com 7 novos campos + validacoes cruzadas + substituir `engine_endpoint`

**Story 5.6 (review):**
- Padrao admin router consolidado
- UI admin usa App Router com componentes reutilizaveis

**Lint baseline (conhecida, nao corrigir aqui):**
- `theme-toggle.tsx` e arquivos de educacao tem violacoes preexistentes

### Git Intelligence Summary

Commits recentes relevantes:
- `62f4ae4` fix(auth): enforce onboarding redirect when role claim is missing
- `b4425ae` fix(backend): resolve ruff violations in agents and education services
- `f2c1b5f` feat(agents): make /agents a chat workspace with left agent list
- `1506cb2` feat(agents): migrate sessions to Agent Engine SDK and align table with design system
- `d12e2f6` feat(agents): redesign agent chat page with async engine, markdown and charts
- `f2547a4` feat(admin): enrich audit logs with agent and user names
- `30cfeb5` feat(admin): add audit logs observability API and dashboard

Insights:
- Dominio de agentes ativo com mudancas recentes no workspace e chat
- Correct-course aprovado migra de Agent Engine/WebSocket para runtime abstraction
- `engine_endpoint` sera substituido por `runtime_endpoint`
- Frontend ja usa design system tokens nos componentes de agente

### Security / Compliance Notes

- RBAC admin obrigatorio em todos endpoints (`require_role("admin")`)
- `runtime_endpoint` pode conter URLs internas — NAO expor para role trader
- `input_schema` e `config` podem conter dados sensiveis — `_sanitize_config()` ja existe e deve ser mantido
- Validar `runtime_endpoint` como URL valida (sem caracteres de injecao)
- `input_schema` deve ser JSON Schema sintaticamente valido

### Project Context Reference

- Contexto derivado de `epics.md`, `architecture.md`, `sprint-change-proposal-2026-03-08.md`, stories 5.1, 5.2 original e 5.6, e codigo existente.
- Correct-course aprovado: migrar de `Agent Engine/WebSocket-first` para `runtime abstraction` com modos `conversation/action`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.2-Admin-CRUD-Registry-de-Agentes]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-08.md#Story-5.2]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#Service-Boundaries]
- [Source: _bmad-output/implementation-artifacts/5-1-registry-de-agentes-visualizacao-trader.md]
- [Source: backend/app/schemas/agent.py]
- [Source: backend/app/services/admin_agent_registry_service.py]
- [Source: backend/app/api/v1/admin_agents_router.py]
- [Source: frontend/src/components/admin/agents/types.ts]
- [Source: frontend/src/components/admin/agents/AgentFormDialog.tsx]
- [Source: frontend/src/components/admin/agents/AgentRegistryTable.tsx]

## Story Completion Status

- Story status definido para `review`.
- Nota de conclusao: Implementacao completa — 7 novos campos de metadata de runtime, validacoes cruzadas, retrocompatibilidade e testes.

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story alvo definida por solicitacao do usuario: `5.2`.
- Contexto analisado: sprint status, epics, correct-course 2026-03-08, architecture, stories 5.1 e 5.6, codigo existente do admin CRUD, e commits recentes.
- Story 5.2 original ja existia em status `review` — recriada com requisitos expandidos do correct-course.
- Implementacao: schema Pydantic expandido com Literal, service com validacoes cruzadas, retrocompatibilidade engine_endpoint→runtime_endpoint, frontend com campos condicionais.
- Testes: backend 139 passed (13 especificos), frontend 74 passed (5 especificos). Zero regressoes.
- Lint: ruff (backend) e eslint (frontend) passando nos arquivos alterados.

### Completion Notes List

- `AdminAgentPayload` expandido com 7 novos campos usando `Literal` do Pydantic v2.
- Validacoes cruzadas: action+session=erro, action+stream=erro.
- Retrocompatibilidade: `_to_payload()` converte `engine_endpoint`→`runtime_endpoint` e aplica defaults para docs legados.
- Frontend: formulario com visibilidade condicional (rendererKey, supportsSession), selects para modos, textarea para inputSchema com validacao JSON.
- Tabela: badges para interactionMode e transportMode, filtro por interactionMode.
- Testes backend: 13 testes cobrindo CRUD, validacoes cruzadas, retrocompatibilidade, RBAC.
- Testes frontend: 5 testes cobrindo renderizacao, campos condicionais, badges.

### File List

- backend/app/schemas/agent.py
- backend/app/services/admin_agent_registry_service.py
- backend/tests/services/test_admin_agent_registry_service.py
- backend/tests/api/test_admin_agents_router.py
- frontend/src/components/admin/agents/types.ts
- frontend/src/components/admin/agents/AgentFormDialog.tsx
- frontend/src/components/admin/agents/AgentRegistryTable.tsx
- frontend/src/app/(admin)/admin/agents/page.tsx
- frontend/src/components/admin/agents/AgentFormDialog.test.tsx
- frontend/src/components/admin/agents/AgentRegistryTable.test.tsx
- _bmad-output/implementation-artifacts/5-2-admin-crud-registry-de-agentes.md
- _bmad-output/implementation-artifacts/sprint-status.yaml

## Change Log

- 2026-03-07: Implementacao original da story 5.2 (CRUD admin basico com engine_endpoint).
- 2026-03-08: Story recriada com metadata de runtime (7 novos campos) conforme correct-course aprovado.
- 2026-03-08: Implementacao completa — schema expandido, validacoes cruzadas, retrocompatibilidade, frontend condicional, testes (139 backend + 74 frontend, zero regressoes).
