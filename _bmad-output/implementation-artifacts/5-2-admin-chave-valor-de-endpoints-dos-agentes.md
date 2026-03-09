# Story 5.2: Admin Chave/Valor de Endpoints dos Agentes

Status: ready-for-dev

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

- [ ] Backend: substituir o modelo atual de registry de agentes por cadastro key/value (AC: 1, 2, 3)
  - [ ] Revisar `backend/app/schemas/agent.py` para trocar `AdminAgentPayload` por payload minimo (`key`, `value`)
  - [ ] Revisar `backend/app/services/admin_agent_registry_service.py` para persistir pares chave/valor em colecao dedicada (`agent_runtime_settings` ou equivalente)
  - [ ] Revisar `backend/app/api/v1/admin_agents_router.py` para expor CRUD coerente com key/value
  - [ ] Garantir validacao de URL HTTPS e unicidade da chave

- [ ] Frontend: simplificar a UI admin para key/value (AC: 1, 2, 3)
  - [ ] Refatorar `frontend/src/components/admin/agents/AgentFormDialog.tsx` para remover campos de metadata de runtime
  - [ ] Refatorar `frontend/src/components/admin/agents/types.ts` para refletir o novo contrato
  - [ ] Ajustar `frontend/src/components/admin/agents/AgentRegistryTable.tsx` para listar apenas chave, valor e timestamps
  - [ ] Ajustar `frontend/src/app/(admin)/admin/agents/page.tsx` para o novo fluxo

- [ ] Regras de disponibilidade e auditoria (AC: 2, 3)
  - [ ] Quando uma chave estiver vazia ou ausente, expor isso como indisponibilidade operacional do agente correspondente
  - [ ] Logar alteracoes administrativas via trilha de auditoria existente
  - [ ] Garantir que o frontend trader nunca veja ou use a URL diretamente

- [ ] Testes automatizados (AC: 1, 2, 3)
  - [ ] Atualizar testes de backend para validacao de key/value e erro de URL invalida
  - [ ] Atualizar testes de frontend para render da nova tabela/formulario
  - [ ] Cobrir limpeza/remoção de valor e reflexo de indisponibilidade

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

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Story rebaselined para o novo modelo de paginas especificas por agente com admin key/value.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story regenerada apos reescrita da `Epic 5` em 2026-03-09.
- Fonte principal: `epics.md` revisado e artefatos de PRD/arquitetura ja ajustados ao correct-course.

### Completion Notes List

- O admin deixa de cadastrar agentes e passa a configurar endpoints de modulos suportados.
- A story foi resetada para um contexto claro e implementavel.

### File List

- _bmad-output/implementation-artifacts/5-2-admin-chave-valor-de-endpoints-dos-agentes.md
