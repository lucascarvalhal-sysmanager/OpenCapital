# Story 3.1: Registry de Agentes e Pagina do Ecossistema

Status: review

## Story

As a trader,
I want visualizar todos os agentes de IA disponiveis na plataforma com seus status e descricoes,
so that eu saiba quais agentes posso usar e o que cada um faz.

## Acceptance Criteria (BDD)

1. **Given** o trader esta logado e acessa a pagina de agentes **When** a pagina do ecossistema e carregada **Then** cards de agentes sao exibidos com nome, descricao, status, acao principal e mercados suportados.
2. **And** o componente AgentCard segue o design system (dark theme, tokens).
3. **And** cada card ativo e clicavel e navega para a pagina dedicada do agente.
4. **And** agentes inativos sao exibidos com visual diferenciado e nao sao clicaveis.
5. **And** skeleton loading e exibido enquanto os dados carregam.
6. **And** cards usam `role="article"` e `aria-label` com nome do agente.
7. **And** o backend expoe endpoint `GET /api/v1/agents` com lista do registry.
8. **And** o registry e alimentado pelo banco de dados (tabela `agents` criada via migration).

## Tasks / Subtasks

- [x] Task 1: Registry no backend (AC: 7, 8)
  - [x] 1.1 Criar modelo `Agent` com campos de registry e status ativo/inativo.
  - [x] 1.2 Criar service de listagem de agentes a partir do banco.
  - [x] 1.3 Expor endpoint `GET /api/v1/agents` protegido para role trader.
  - [x] 1.4 Criar migration para tabela `agents` com seed inicial.

- [x] Task 2: Ecossistema no frontend (AC: 1, 2, 3, 4, 5, 6)
  - [x] 2.1 Criar client `getAgentsRegistry` no frontend.
  - [x] 2.2 Criar componente `AgentRegistry` com cards acessiveis.
  - [x] 2.3 Exibir skeleton loading e estado de erro.
  - [x] 2.4 Tornar card ativo clicavel e card inativo nao clicavel.
  - [x] 2.5 Criar pagina `/trader/agents` e link de acesso no dashboard.

- [x] Task 3: Testes focados da story (AC: 1-8)
  - [x] 3.1 Backend: teste de contrato/listagem e autorizacao por role.
  - [x] 3.2 Frontend: teste de render de cards ativo/inativo com acoes corretas.

## Dev Notes

- Mantido padrao existente de rotas no `auth_router.py` para nao introduzir regressao estrutural agora.
- Endpoint segue wrapper padrao `{data,error,meta}`.
- Registry e 100% DB-backed (sem fallback hardcoded na rota).
- Story 3.1 prepara base para 3.2+ sem antecipar integracao com Agent Engine nesta entrega.

## References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 3.1: Registry de Agentes e Página do Ecossistema]
- [Source: _bmad-output/planning-artifacts/architecture.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- `cd backend && DATABASE_URL=sqlite:///./test.db pytest -q tests/test_agents_registry.py` (2 passed)
- `cd frontend && npm test -- --run src/__tests__/agent-registry.test.tsx` (1 passed)
- `cd frontend && npm run lint` (ok, 2 warnings preexistentes)

### Completion Notes List

- Modelo `Agent` adicionado ao backend e registrado no `models/__init__.py`.
- Service `agents_service.list_agents` implementado para listar registry do banco.
- Endpoint `GET /api/v1/agents` implementado com protecao trader+termos+assessment.
- Migration `20260304_180000_create_agents_registry.py` criada com tabela e seed inicial.
- Frontend ganhou `agents.ts`, componente `AgentRegistry` e pagina `/trader/agents`.
- Dashboard atualizado com link para pagina de agentes.
- Cobertura de testes backend e frontend adicionada para story.

### File List

- _bmad-output/implementation-artifacts/3-1-registry-de-agentes-e-pagina-do-ecossistema.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/models/agent.py (new)
- backend/app/models/__init__.py (modified)
- backend/app/services/agents_service.py (new)
- backend/app/api/v1/auth_router.py (modified)
- backend/alembic/versions/20260304_180000_create_agents_registry.py (new)
- backend/tests/test_agents_registry.py (new)
- frontend/src/lib/agents.ts (new)
- frontend/src/components/agent-registry.tsx (new)
- frontend/src/app/trader/agents/page.tsx (new)
- frontend/src/app/page.tsx (modified)
- frontend/src/__tests__/agent-registry.test.tsx (new)

## Change Log

- 2026-03-04: Implementacao da story 3.1 concluida e status alterado para `review`.
