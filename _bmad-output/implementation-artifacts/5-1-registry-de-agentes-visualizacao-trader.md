# Story 5.1: Registry de Agentes - Visualizacao Trader

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want explorar o ecossistema de agentes de IA cadastrados na plataforma,
so that eu conheca os agentes disponiveis e suas capacidades.

## Acceptance Criteria

1. **Given** um trader autenticado
   **When** o trader acessa `/agents`
   **Then** lista de agentes e exibida em cards com: nome, descricao, tipo, mercados suportados, status (ativo/inativo)
   **And** agentes inativos sao visualmente diferenciados
   **And** filtro por mercado (B3, indice, cripto) e tipo esta disponivel
   **And** dados carregados da colecao `agent_configs` via API REST
2. **Given** um trader clicando em um agente
   **When** o trader acessa `/agents/{id}`
   **Then** pagina dedicada exibe detalhes completos do agente: nome, descricao, tipo, mercados, configuracoes, status
   **And** espaco para interacao futura (quando agentes estiverem operacionais)
   **And** componentes: `AgentCard`, `AgentPage`

## Tasks / Subtasks

- [x] Implementar backend de leitura do registry com RBAC trader (AC: 1, 2)
- [x] Criar `backend/app/api/v1/agents_router.py` com endpoints `GET /api/v1/agents` e `GET /api/v1/agents/{id}`
- [x] Proteger endpoints com `get_current_user` + `require_role("trader")`
- [x] Registrar router no `backend/app/main.py`
- [x] Implementar service dedicado para registry (AC: 1, 2)
- [x] Criar `backend/app/services/agent_registry_service.py` para leitura de `agent_configs`
- [x] Padronizar filtro por `market` e `type` em query params
- [x] Garantir retorno no wrapper padrao `{data, meta}`
- [x] Implementar tratamento para agente nao encontrado (`404`) e erros de validacao (`400`)
- [x] Implementar frontend da listagem de agentes (AC: 1)
- [x] Criar rota `frontend/src/app/(auth)/agents/page.tsx`
- [x] Criar componentes `frontend/src/components/agents/AgentCard.tsx` e `frontend/src/components/agents/AgentFilters.tsx`
- [x] Exibir estado loading (skeleton), empty state e erro amigavel
- [x] Destacar visualmente agentes inativos (badge + opacidade/estado disabled parcial)
- [x] Implementar navegacao para pagina de detalhe via click no card
- [x] Implementar frontend da pagina de detalhe (AC: 2)
- [x] Criar rota `frontend/src/app/(auth)/agents/[id]/page.tsx`
- [x] Criar componente `frontend/src/components/agents/AgentPage.tsx`
- [x] Renderizar campos completos do agente + secao "Interacao em breve"
- [x] Exibir fallback quando `id` nao existir
- [x] Integrar consumo de API com padroes atuais do projeto
- [x] Reusar `frontend/src/lib/api-client.ts` e convencao de resposta com `data/meta`
- [x] Manter mapeamento snake_case -> camelCase ja adotado no frontend
- [x] Testes automatizados (AC: 1, 2)
- [x] Backend: testes de autorizacao, filtro, listagem, detalhe e not found
- [x] Frontend: testes de renderizacao dos cards, filtros, estado inativo, navegacao e pagina de detalhe
- [x] Regressao: garantir que dashboard, educacao e onboarding nao quebram

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Esta e a primeira story do epic e habilita a visualizacao trader do ecossistema de agentes.
- Dependencias para historias seguintes:
- 5.2 (admin CRUD) escrevera na mesma colecao `agent_configs`.
- 5.3/5.5 consumirao a base de detalhe de agente para integracao e real-time.

### Technical Requirements

- **Colecao Firestore alvo:** `agent_configs/{agentId}`.
- Campos esperados no documento (minimo):
- `name`, `description`, `type`, `markets[]`, `status`, `config`, `updated_at`.
- Contratos da API:
- `GET /api/v1/agents?market={market}&type={type}`
- `GET /api/v1/agents/{id}`
- Respostas devem seguir wrapper padrao existente:
- Sucesso: `{data, meta}`
- Erro: `{error, meta}`
- RBAC obrigatorio no backend (nao confiar apenas no frontend).
- Frontend nao deve ler Firestore diretamente; leitura via API REST.

### Architecture Compliance

- Seguir boundaries definidos:
- Router em `backend/app/api/v1`
- Regra de negocio em `backend/app/services`
- Paginas trader em `frontend/src/app/(auth)`
- Componentes em `frontend/src/components/agents`
- Manter naming:
- Backend/API e Firestore em `snake_case`
- Frontend em `camelCase`
- Manter degradacao graciosa:
- erro de um agente ou request nao pode afetar outras paginas.

### Library / Framework Requirements

- Stack do projeto (pins atuais, manter nesta story):
- Frontend: `next@16.0.10`, `react@19.2.0`, `firebase@12.10.0`, `zustand@5.0.11`
- Backend: `fastapi==0.135.0`, `pydantic==2.11.7`, `firebase-admin==7.1.0`, `uvicorn==0.35.0`
- Nao adicionar novas dependencias sem necessidade clara.

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/api/v1/agents_router.py` (novo)
- `backend/app/services/agent_registry_service.py` (novo)
- `backend/app/main.py` (registro do router)
- `backend/tests/api/test_agents_router.py` (novo)
- `backend/tests/services/test_agent_registry_service.py` (novo)
- Frontend (novos/alterados esperados):
- `frontend/src/app/(auth)/agents/page.tsx` (novo)
- `frontend/src/app/(auth)/agents/[id]/page.tsx` (novo)
- `frontend/src/components/agents/AgentCard.tsx` (novo)
- `frontend/src/components/agents/AgentPage.tsx` (novo)
- `frontend/src/components/agents/AgentFilters.tsx` (novo)
- `frontend/src/components/agents/*.test.tsx` (novos)

### Testing Requirements

- Backend:
- Deve retornar `403` para role diferente de `trader`.
- Deve aplicar filtros por mercado e tipo corretamente.
- Deve retornar `404` para agente inexistente.
- Deve preservar contrato `{data, meta}` em sucesso e `{error, meta}` em falhas.
- Frontend:
- Lista de agentes renderiza cards com campos obrigatorios.
- Filtros alteram query e atualizam listagem.
- Agente inativo aparece visualmente diferenciado.
- Click no card navega para detalhe correto.
- Pagina de detalhe exibe fallback para inexistente.
- Integracao:
- Regressao em rotas existentes (`/dashboard`, `/education/*`, onboarding, login).

### Latest Tech Information

Pesquisa de referencias oficiais em **2026-03-07**:
- Fontes oficiais consultadas para stack web e backend (npm/PyPI) antes da definicao final desta story.
- Como esta entrega e de funcionalidade (nao de atualizacao de stack), a diretriz e manter os pins atuais do repositorio.

Diretriz para esta story:
- Nao fazer upgrade de stack aqui; manter os pins atuais do repositório para evitar drift.
- Apenas garantir que implementacao nova e compativel com o baseline atual.

### Security / Compliance Notes

- Exigir token valido em ambos endpoints.
- Exigir role trader no acesso ao registry trader.
- Nao expor campos sensiveis de configuracao interna de agente que nao sejam necessarios para UI trader.
- Sanitizar filtros de query params e validar enumeracoes (`B3`, `indice`, `cripto`).

### Project Structure Notes

- Alinhado com arquitetura planejada para modulo de agentes.
- Gap atual identificado: nao existe router/service/paginas de agentes no codigo atual.
- Esta story cria a fundacao de leitura; escrita/admin fica para a story 5.2.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.1-Registry-de-Agentes---Visualizacao-Trader]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-de-IA--Infraestrutura]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Structure-Patterns]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#AgentCard]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#AgentPage]
- [Source: https://registry.npmjs.org/next/latest]
- [Source: https://pypi.org/project/fastapi/]
- [Source: https://pypi.org/project/uvicorn/]
- [Source: https://pypi.org/project/pydantic/]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex (bmad-bmm-dev-story)

### Debug Log References

- Story selecionada via sprint status: `5-1-registry-de-agentes-visualizacao-trader`.
- Backend implementado: `agents_router` + `agent_registry_service` com RBAC trader, filtros e sanitizacao de config sensivel.
- Frontend implementado: rotas `/agents` e `/agents/[id]` + componentes `AgentCard`, `AgentFilters`, `AgentPage`.
- Testes executados (passando):
- `.venv/bin/pytest -q` em backend (90 passed).
- `npm test` em frontend (62 passed).
- Qualidade:
- `npx eslint` apenas nos arquivos alterados da story (passou).
- `.venv/bin/ruff check` apenas nos arquivos alterados da story (passou).
- Observacao de baseline do repositório:
- `npm run lint` completo falha em arquivo preexistente `frontend/src/components/theme-toggle.tsx`.
- `.venv/bin/ruff check` completo aponta pendencias preexistentes em arquivos de educacao.

### Completion Notes List

- API trader de agentes entregue com listagem e detalhe via `agent_configs`.
- Filtro por `market` (`B3`, `indice`, `cripto`) e por `type` implementado.
- Retorno padronizado `{data, meta}` e erros `400/404` cobertos por testes.
- UI trader de registry implementada com loading, empty state, erro amigavel e destaque de inativos.
- Pagina de detalhe do agente implementada com fallback para inexistente e secao de interacao futura.
- Navegacao de trader atualizada com entrada para `/agents`.
- Guardas de rota atualizadas para proteger `/agents`.

### File List

- backend/app/api/v1/agents_router.py
- backend/app/main.py
- backend/app/services/agent_registry_service.py
- backend/tests/api/test_agents_router.py
- backend/tests/services/test_agent_registry_service.py
- frontend/src/app/(auth)/agents/page.tsx
- frontend/src/app/(auth)/agents/[id]/page.tsx
- frontend/src/components/agents/AgentCard.tsx
- frontend/src/components/agents/AgentCard.test.tsx
- frontend/src/components/agents/AgentFilters.tsx
- frontend/src/components/agents/AgentFilters.test.tsx
- frontend/src/components/agents/AgentPage.tsx
- frontend/src/components/agents/AgentPage.test.tsx
- frontend/src/components/agents/types.ts
- frontend/src/components/app-header.tsx
- frontend/src/lib/route-guards.ts
- frontend/src/lib/route-guards.test.ts
- _bmad-output/implementation-artifacts/5-1-registry-de-agentes-visualizacao-trader.md
- _bmad-output/implementation-artifacts/sprint-status.yaml

## Change Log

- 2026-03-07: Implementacao completa da story 5.1 (backend, frontend, testes e atualizacao de status para review).
