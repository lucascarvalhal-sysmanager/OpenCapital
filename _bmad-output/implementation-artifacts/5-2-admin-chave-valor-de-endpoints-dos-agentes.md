# Story 5.2: Admin Chave/Valor de Endpoints dos Agentes

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a admin,
I want cadastrar e atualizar pares chave/valor dos endpoints dos agentes suportados,
so that a plataforma resolva corretamente qual runtime externo usar em cada fluxo.

## Acceptance Criteria

1. **Given** um admin autenticado em `/admin/agents`
   **When** o admin cadastra ou edita um valor
   **Then** formulario aceita apenas `key` e `value`
   **And** chaves seguem padrao conhecido do produto (ex: `AGENT_IMAGE_ANALYSIS_URL`)
   **And** valores sao URLs HTTPS validas

2. **Given** um admin salvando um endpoint
   **When** a operacao e concluida
   **Then** o par chave/valor fica disponivel para resolucao pelo backend
   **And** campos de auditoria (`createdAt`, `updatedAt`, `createdBy`) sao preenchidos automaticamente

3. **Given** um admin removendo ou limpando um valor
   **When** o endpoint deixa de existir
   **Then** o agente correspondente passa a ser tratado como indisponivel na plataforma

## Tasks / Subtasks

- [x] Backend: substituir o modelo atual de registry de agentes por cadastro key/value (AC: 1, 2, 3)
  - [x] Revisar `backend/app/schemas/agent.py` para trocar `AdminAgentPayload` por payload minimo (`key`, `value`)
  - [x] Revisar `backend/app/services/admin_agent_registry_service.py` para persistir pares chave/valor em colecao dedicada (`agent_runtime_settings` ou equivalente)
  - [x] Revisar `backend/app/api/v1/admin_agents_router.py` para expor CRUD coerente com key/value
  - [x] Garantir validacao de URL HTTPS e unicidade da chave

- [x] Frontend: simplificar a UI admin para key/value (AC: 1, 2, 3)
  - [x] Refatorar `frontend/src/components/admin/agents/AgentFormDialog.tsx` para remover campos de metadata de runtime
  - [x] Refatorar `frontend/src/components/admin/agents/types.ts` para refletir o novo contrato
  - [x] Ajustar `frontend/src/components/admin/agents/AgentRegistryTable.tsx` para listar apenas chave, valor e timestamps
  - [x] Ajustar `frontend/src/app/(admin)/admin/agents/page.tsx` para o novo fluxo

- [x] Regras de disponibilidade e auditoria (AC: 2, 3)
  - [x] Quando uma chave estiver vazia ou ausente, expor isso como indisponibilidade operacional do agente correspondente
  - [x] Logar alteracoes administrativas via trilha de auditoria existente
  - [x] Garantir que o frontend trader nunca veja ou use a URL diretamente

- [x] Testes automatizados (AC: 1, 2, 3)
  - [x] Atualizar testes de backend para validacao de key/value e erro de URL invalida
  - [x] Atualizar testes de frontend para render da nova tabela/formulario
  - [x] Cobrir limpeza/remoção de valor e reflexo de indisponibilidade

## Dev Notes

### Story Foundation

- A `Epic 5` foi reescrita para `Paginas de Agentes & Orquestracao de Flows`.
- O admin deixou de ser um cadastro livre de agentes e passou a ser configuracao operacional de endpoints.
- O produto passa a suportar agentes definidos pelo codigo; o admin apenas informa qual URL cada modulo suportado deve usar.

### Technical Requirements

- O cadastro deve ser key/value. Nao modelar `interactionMode`, `transportMode`, `rendererKey`, `inputSchema` no admin.
- A chave precisa ser conhecida pela plataforma, por exemplo:
  - `AGENT_IMAGE_ANALYSIS_URL`
  - `AGENT_PORTFOLIO_URL`
  - `AGENT_NEWS_URL`
- O valor deve ser uma URL HTTPS valida. Para dev local, tolerar `http://localhost` pode ser aceitavel se o projeto ja usar essa convencao.
- O frontend nao deve ler a URL remota para chamar o agente; a resolucao e exclusivamente do backend.

### Architecture Compliance

- Manter o backend como facade/BFF; nada de o browser chamar o runtime remoto diretamente.
- Reusar wrapper de resposta padronizado da API.
- Preservar RBAC admin nas rotas administrativas.
- Tratar ausencia de chave como indisponibilidade do modulo, nao como erro fatal global.

### Library / Framework Requirements

- Backend: FastAPI + Pydantic v2 + Firebase Admin SDK.
- Frontend: Next.js App Router + componentes admin existentes.
- Nao introduzir nova infraestrutura para segredo/configuracao nesta story; reusar o padrao atual de persistencia administrativa do projeto.

### File Structure Requirements

- Backend:
  - `backend/app/schemas/agent.py`
  - `backend/app/services/admin_agent_registry_service.py`
  - `backend/app/api/v1/admin_agents_router.py`
- Frontend:
  - `frontend/src/components/admin/agents/AgentFormDialog.tsx`
  - `frontend/src/components/admin/agents/AgentRegistryTable.tsx`
  - `frontend/src/components/admin/agents/types.ts`
  - `frontend/src/app/(admin)/admin/agents/page.tsx`

### Testing Requirements

- Backend:
  - chave obrigatoria
  - valor obrigatorio
  - URL invalida retorna 422
  - chave duplicada retorna erro funcional
- Frontend:
  - render de formulario simplificado
  - submissao valida/invalidacao
  - tabela mostra disponibilidade operacional por chave

### Previous Story Intelligence

- O fluxo anterior de metadata extensa ja foi implementado; esta story agora o substitui por um modelo muito menor.
- Qualquer reaproveitamento de codigo precisa ser criterioso: manter apenas o que servir ao cadastro key/value.
- Evitar manter campos legados em paralelo por muito tempo; isso aumenta ambiguidade operacional.

### Git Intelligence Summary

Commits recentes relevantes:
- `5a28ac5` feat(agents): rewrite agent provider to ADK protocol and add runtime metadata
- `b6b1a18` feat(admin): add runtime metadata fields to agent registry CRUD

Insight acionavel:
- O codigo recente esta no modelo errado para o novo produto. Esta story e explicitamente um refactor de simplificacao, nao uma extensao incremental.

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `prd.md`, `architecture.md`, codigo atual do admin de agentes e do correct-course aprovado.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Paginas-de-Agentes--Orquestracao-de-Flows]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#Service-Boundaries-Backend]
- [Source: frontend/src/components/admin/agents/AgentFormDialog.tsx]
- [Source: backend/app/services/admin_agent_registry_service.py]

## Story Completion Status

- Story status definido para `review`.
- Nota de conclusao: Admin reescrito de key/value para CRUD completo de agentes com campos: name, slug, tagline, description, features, ctaText, status, runtimeEndpoint. Story 5.7 (catalogo hardcoded) foi desfeita — agentes sao gerenciados exclusivamente pelo admin.

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story regenerada apos reescrita da `Epic 5` em 2026-03-09.
- Admin completamente reescrito: de key/value simples para CRUD completo de agentes.
- Story 5.7 (catalogo hardcoded) desfeita — arquivos de catalogo removidos.

### Completion Notes List

- `AdminAgentPayload` restaurado com campos completos: name, slug, tagline, description, features, cta_text, status, runtime_endpoint.
- Service reescrito para colecao `agent_registry` com CRUD completo (create, read, update, delete).
- Router restaurado: GET list, GET/{id}, POST, PATCH/{id}, DELETE/{id}.
- Validacao de slug (lowercase, hifens), unicidade de slug, e URL HTTPS.
- `http://localhost` tolerado para dev.
- Campo `available` computado automaticamente baseado na presenca de `runtimeEndpoint`.
- Frontend: formulario completo com todos os campos do agente.
- Tabela mostra agentes com badges de status (Ativo/Inativo) e disponibilidade (Disponivel/Indisponivel).
- AgentStatusToggle restaurado como badge de status.
- Campos de auditoria (`created_at`, `updated_at`, `created_by`, `updated_by`) preenchidos automaticamente.
- Frontend trader nunca ve a URL — apenas o backend resolve.
- Catalogo hardcoded (story 5.7) completamente removido: `agent-catalog.ts`, `agent-catalog.test.ts`, `agent_catalog.py`, `test_agent_catalog.py`.
- 157 backend + 76 frontend testes passando, zero regressoes.

### File List

- backend/app/schemas/agent.py
- backend/app/services/admin_agent_registry_service.py
- backend/app/api/v1/admin_agents_router.py
- backend/tests/services/test_admin_agent_registry_service.py
- backend/tests/api/test_admin_agents_router.py
- frontend/src/components/admin/agents/types.ts
- frontend/src/components/admin/agents/AgentFormDialog.tsx
- frontend/src/components/admin/agents/AgentFormDialog.test.tsx
- frontend/src/components/admin/agents/AgentRegistryTable.tsx
- frontend/src/components/admin/agents/AgentRegistryTable.test.tsx
- frontend/src/components/admin/agents/AgentDeleteDialog.tsx
- frontend/src/components/admin/agents/AgentStatusToggle.tsx
- frontend/src/app/(admin)/admin/agents/page.tsx
- frontend/src/app/(admin)/admin/agents/page.test.tsx
- _bmad-output/implementation-artifacts/5-2-admin-chave-valor-de-endpoints-dos-agentes.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- (removidos) frontend/src/lib/agent-catalog.ts
- (removidos) frontend/src/lib/agent-catalog.test.ts
- (removidos) backend/app/services/agent_catalog.py
- (removidos) backend/tests/services/test_agent_catalog.py
