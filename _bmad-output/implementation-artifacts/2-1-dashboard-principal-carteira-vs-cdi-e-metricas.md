# Story 2.1: Dashboard Principal - Carteira vs CDI e Metricas

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want visualizar minha performance de carteira comparada ao CDI e a taxa de acertividade dos agentes,
so that eu saiba se estou ganhando mais que o benchmark e confie nas recomendacoes da IA.

## Acceptance Criteria (BDD)

1. **Given** o trader esta logado e acessa o dashboard **When** a pagina de dashboard e carregada **Then** um grafico de linha exibe a evolucao da carteira do trader vs CDI ao longo do tempo.
2. **And** o periodo e configuravel (7d, 30d, 90d, todos).
3. **And** a taxa de acertividade geral dos agentes e exibida em destaque (% de recomendacoes com resultado positivo).
4. **And** um resumo de P&L (lucro/prejuizo) e exibido com valores absolutos e percentuais.
5. **And** o dashboard carrega em menos de 3 segundos.
6. **And** skeleton loading e exibido enquanto os dados carregam.
7. **And** graficos possuem descricao textual alternativa para acessibilidade.
8. **And** error boundary protege a secao - falha no dashboard nao quebra a navegacao.
9. **And** componente PerformanceDashboard segue o design system (dark theme, tokens de cor).

## Tasks / Subtasks

- [x] Task 1: Contrato e dados de dashboard no backend (AC: 1, 2, 3, 4)
  - [x] 1.1 Criar endpoint `GET /api/v1/trader/dashboard/performance` com filtro `period` (`7d|30d|90d|all`).
  - [x] 1.2 Retornar serie temporal `portfolio_vs_cdi` com labels/valores e agregados calculados.
  - [x] 1.3 Retornar metricas resumo: `accuracy_rate`, `pnl_absolute`, `pnl_percent`.
  - [x] 1.4 Garantir isolamento por usuario (somente dados do trader autenticado).

- [x] Task 2: Service layer e validacoes (AC: 1, 2, 3, 4, 5)
  - [x] 2.1 Implementar service de composicao de dashboard com defaults para ausencia de dados.
  - [x] 2.2 Validar periodo recebido e mapear para janela temporal.
  - [x] 2.3 Garantir tempo de resposta com caminho de consulta simples e payload enxuto.

- [x] Task 3: UI do dashboard e componente de performance (AC: 1, 2, 3, 4, 6, 7, 9)
  - [x] 3.1 Criar componente `PerformanceDashboard` em `frontend/src/components`.
  - [x] 3.2 Integrar `PerformanceDashboard` na `frontend/src/app/page.tsx`.
  - [x] 3.3 Implementar seletor de periodo (7d/30d/90d/all) e refetch de dados.
  - [x] 3.4 Exibir skeletons enquanto carrega e cards de metricas no padrao visual atual.
  - [x] 3.5 Adicionar descricao textual alternativa do grafico para acessibilidade.

- [x] Task 4: Resiliencia e erros de UX (AC: 8)
  - [x] 4.1 Adicionar error boundary local para secao de dashboard/performance.
  - [x] 4.2 Garantir fallback visual sem quebrar restante da home page.

- [x] Task 5: Testes de contrato e frontend (AC: 1-9)
  - [x] 5.1 Backend: testes do endpoint com periodos validos/invalidos.
  - [x] 5.2 Backend: teste de isolamento de dados por usuario.
  - [x] 5.3 Frontend: teste de render do `PerformanceDashboard` com dados.
  - [x] 5.4 Frontend: teste de skeleton loading e troca de periodo.
  - [x] 5.5 Contrato: garantir wrapper `{data,error,meta}` no novo endpoint.

## Dev Notes

### Contexto de negocio

- Esta story inicia o Epic 2 com a visao principal de performance do trader.
- O valor entregue e comparativo objetivo contra benchmark (CDI) + confianca nas recomendacoes dos agentes.

### Guardrails tecnicos obrigatorios

- Manter wrapper `{data,error,meta}` nas respostas da API.
- Preservar controle de acesso por role (`trader`) e isolamento por `user_id`.
- Evitar regressao no fluxo de onboarding/auth das stories 1.x.

### Arquitetura e conformidade

- Seguir padrao existente de rotas no `auth_router.py` (ou router dedicado de trader se introduzido agora).
- Reusar `success_response` e padrao de erros com `AppException`.
- Preferir dados simulados controlados nesta story se dominio de operacoes ainda nao estiver completo (2.2), mas mantendo contrato estavel.

### File structure requirements

- Backend (new/update):
  - `backend/app/api/v1/auth_router.py` ou novo `backend/app/api/v1/trader_router.py`
  - `backend/app/services/auth_service.py` ou novo `backend/app/services/dashboard_service.py`
  - `backend/tests/test_auth.py` e/ou novo `backend/tests/test_dashboard.py`

- Frontend (new/update):
  - `frontend/src/app/page.tsx`
  - `frontend/src/components/performance-dashboard.tsx` (new)
  - `frontend/src/lib/api-client.ts` (se precisar ajuste de contrato)
  - `frontend/src/__tests__/home.test.tsx`
  - `frontend/src/__tests__/performance-dashboard.test.tsx` (new)

### Testing requirements

- Cobrir casos com dados e sem dados (fallback).
- Cobrir erro de API sem quebrar pagina completa.
- Cobrir acessibilidade minima do grafico com descricao alternativa.

### Previous Story Intelligence

- Story 1.6/1.7 consolidaram `settings` e novos fluxos de auth/privacy; dashboard nao deve conflitar com esses fluxos.
- Guards/proxy ja aplicam bloqueios de onboarding; dashboard assume usuario apto apos termos + assessment.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 2.1: Dashboard Principal - Carteira vs CDI e Metricas]
- [Source: _bmad-output/planning-artifacts/prd.md]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/implementation-artifacts/1-7-lgpd-exclusao-e-portabilidade-de-dados.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Backend: `cd backend && .venv/bin/python -m pytest -q` -> `66 passed`.
- Frontend: `cd frontend && npm test -- --run` -> `33 passed`.
- Frontend lint: `cd frontend && npm run lint` -> sem erros (2 warnings preexistentes em `schema-validation.test.ts`).

### Completion Notes List

- Endpoint `GET /api/v1/trader/dashboard/performance` implementado com filtro de periodo e contrato `{data,error,meta}`.
- Service de dashboard implementado com serie temporal `portfolio_vs_cdi` e metricas `accuracy_rate`, `pnl_absolute`, `pnl_percent`.
- Dashboard home atualizado com `PerformanceDashboard` e seletor de periodo (7d, 30d, 90d, all).
- Skeleton loading e fallback de erro implementados para secao de performance.
- Error boundary local adicionado para isolar falhas da secao de dashboard.
- Descricao textual alternativa do grafico implementada para acessibilidade.
- Story atualizada para `review`.

### File List

- _bmad-output/implementation-artifacts/2-1-dashboard-principal-carteira-vs-cdi-e-metricas.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/app/services/auth_service.py (modified)
- backend/tests/test_rbac.py (modified)
- frontend/src/app/page.tsx (modified)
- frontend/src/lib/dashboard.ts (new)
- frontend/src/components/performance-dashboard.tsx (new)
- frontend/src/components/dashboard-error-boundary.tsx (new)
- frontend/src/__tests__/performance-dashboard.test.tsx (new)
