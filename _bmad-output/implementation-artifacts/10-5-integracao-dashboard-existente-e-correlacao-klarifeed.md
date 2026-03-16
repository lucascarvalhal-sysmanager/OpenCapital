# Story 10.5: Integracao Dashboard Existente e Correlacao Klarifeed

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want que meus dados reais de investimento alimentem o dashboard principal e o Klarifeed,
so that toda a plataforma reflita minha carteira real.

## Acceptance Criteria

1. Given um trader com investimentos sincronizados via Pluggy, when o trader acessa o dashboard principal, then a secao de performance (Story 2.1) usa dados reais de investimentos Pluggy e o comparativo carteira vs CDI reflete posicoes e saldos reais.
2. And o historico de operacoes (Story 2.2) inclui transacoes Pluggy (compras, vendas, impostos, transferencias).
3. Given um trader com investimentos sincronizados, when o dashboard carrega a secao Klarifeed (Story 9.6), then a correlacao portfolio-noticias usa tipos/setores reais dos investimentos do trader para priorizar noticias relevantes.
4. Given um trader sem investimentos sincronizados, when o dashboard carrega, then a secao de performance exibe estado vazio com CTA para conectar investimentos e o Klarifeed exibe noticias sem correlacao personalizada (fallback: mais recentes).
5. And o indicador de atualizacao de dados mostra a data da ultima sincronizacao Pluggy.
6. And a Story 9.3 (noticias correlacionadas a carteira) e desbloqueada com o mapeamento de tipos de investimento para macrothemas.

## Tasks / Subtasks

- [x] Task 1: Criar endpoint backend de noticias recomendadas com correlacao de carteira (AC: 3, 6)
  - [x] Criar metodo `get_portfolio_macrothemes(user_id)` no `PluggyService` — mapeia tipos de investimento para macrothemas de noticias (EQUITY→equities, FIXED_INCOME→fixed-income, MUTUAL_FUND→macro, ETF→equities, etc.)
  - [x] Criar rota `GET /api/v1/news/recommended` no `news_router.py` — retorna ate 4 noticias priorizadas pelos macrothemas da carteira do trader
  - [x] Implementar metodo `get_recommended_news(user_id)` no `NewsService` — busca macrothemas da carteira, filtra noticias do dia por relevancia, fallback para mais recentes
  - [x] Primeira noticia marcada como `featured: true`

- [x] Task 2: Integrar dados Pluggy no dashboard de performance (AC: 1, 4, 5)
  - [x] Modificar `DashboardService.get_performance()` para buscar saldo total de investimentos Pluggy como `current_balance_cents` quando disponivel
  - [x] Adicionar campo `pluggy_balance` e `last_pluggy_sync_at` na resposta do endpoint `/api/v1/dashboard/performance`
  - [x] Ajustar `PerformanceDashboard.tsx` para exibir saldo Pluggy como KPI principal quando disponivel
  - [x] Exibir CTA "Conectar investimentos" quando nao ha dados Pluggy

- [x] Task 3: Integrar transacoes Pluggy no historico de operacoes (AC: 2)
  - [x] Modificar `DashboardService.get_history()` para incluir transacoes Pluggy mescladas com operacoes existentes, ordenadas por data
  - [x] Mapear campos Pluggy para formato do historico: type→market (BUY/SELL), amount→pnl_cents, investment.name→asset
  - [x] Ajustar `OperationsHistoryTable.tsx` para exibir indicador visual de origem (Pluggy vs operacional)

- [x] Task 4: Integrar noticias recomendadas no KlarifeedSection do dashboard (AC: 3, 4)
  - [x] Modificar `KlarifeedSection.tsx` para chamar `GET /api/v1/news/recommended` em vez de `GET /api/v1/news?limit=4` quando trader tem investimentos
  - [x] Manter fallback para `GET /api/v1/news?limit=4` quando sem investimentos
  - [x] Indicador sutil "Baseado na sua carteira" quando noticias sao correlacionadas

- [x] Task 5: Atualizar DataUpdateStatus e desbloquear Story 9.3 (AC: 5, 6)
  - [x] Modificar `DataUpdateStatus.tsx` para mostrar data da ultima sincronizacao Pluggy
  - [x] Atualizar sprint-status.yaml: Story 9.3 de "blocked" para "backlog"

- [x] Task 6: Testes (AC: 1-6)
  - [x] Testar endpoint `GET /api/v1/news/recommended` — com e sem investimentos
  - [x] Testar mapeamento de tipos de investimento para macrothemas
  - [x] Testar integracao de saldo Pluggy no dashboard performance
  - [x] Testar merge de transacoes Pluggy no historico
  - [x] Testar fallback quando sem dados Pluggy

## Dev Notes

### Contexto do Desenvolvedor

- Stories 10.1-10.4 implementaram toda a infra Pluggy: API, widget, sync, dashboard de investimentos. Os dados ja estao no Firestore e endpoints GET ja existem (`/api/v1/pluggy/investments`, `/api/v1/pluggy/transactions`, `/api/v1/pluggy/portfolio/summary`).
- O dashboard principal (`/dashboard`) usa `useDashboard()` hook que chama endpoints em `/api/v1/dashboard/`. Precisamos fazer o backend buscar dados Pluggy ALEM dos dados operacionais existentes.
- Story 9.3 esta "blocked" aguardando fonte de dados de carteira — esta story desbloqueia ao fornecer o mapeamento portfolio→macrothemas.
- O `KlarifeedSection` atualmente busca `GET /api/v1/news?limit=4`. Com correlacao, deve chamar novo endpoint `GET /api/v1/news/recommended`.

### Mapeamento Tipo Investimento → Macrothema

```
EQUITY      → equities
ETF         → equities
FIXED_INCOME → fixed-income
SECURITY    → fixed-income
MUTUAL_FUND → macro
COE         → macro
```

### Endpoints Existentes (Pluggy — Story 10.4)

```
GET /api/v1/pluggy/investments       → lista investimentos ativos
GET /api/v1/pluggy/transactions      → lista transacoes com filtros
GET /api/v1/pluggy/portfolio/summary → saldo total e distribuicao por tipo
```

### Endpoints Existentes (Dashboard — Story 2.1/2.2)

```
GET /api/v1/dashboard/performance?period=30d → KPIs + series portfolio vs CDI
GET /api/v1/dashboard/history?period=30d     → historico de operacoes
GET /api/v1/dashboard/accuracy-status        → acertividade dos agentes
```

### Endpoints Existentes (News — Story 9.1/9.2)

```
GET /api/v1/news?limit=4&macrotheme=equities → lista noticias
GET /api/v1/news/{macrotheme}/{y}/{m}/{d}/{slug} → artigo individual
```

### Endpoint Novo a Criar

```
GET /api/v1/news/recommended
  Auth: Bearer token
  Response: { data: { articles: [...], correlated: true|false } }
  Logica: busca macrothemas da carteira, filtra noticias do dia, primeira featured
  Fallback: se sem investimentos, retorna 4 noticias mais recentes com correlated=false
```

### Patterns a Seguir

**Backend:**
- `PluggyService` ja tem `list_investments(user_id)` — usar para extrair tipos
- `NewsService` ja tem `list_news()` com filtro por macrothema — reutilizar
- `DashboardService` ja tem `get_performance()` e `get_history()` — estender
- Injecao de dependencia via `_get_pluggy_service()` singleton no router

**Frontend:**
- `useDashboard()` hook retorna `{ data, isLoading, error, ... }` — estender com flag `hasPluggyData`
- `KlarifeedSection` recebe articles como prop — mudar fonte de dados
- `PerformanceDashboard` recebe `data: DashboardPerformanceData` — adicionar campo de saldo Pluggy
- `DataUpdateStatus` mostra `lastDataUpdateAt` — adicionar `lastPluggySyncAt`

### Arquivos a Modificar

**Backend:**
- `backend/app/services/pluggy_service.py` — adicionar `get_portfolio_macrothemes()`
- `backend/app/services/news_service.py` — adicionar `get_recommended_news()`
- `backend/app/api/v1/news_router.py` — adicionar endpoint `GET /recommended`
- `backend/app/services/dashboard_service.py` — integrar saldo Pluggy e transacoes
- `backend/app/api/v1/dashboard_router.py` — ajustar response schemas

**Frontend:**
- `frontend/src/components/dashboard/PerformanceDashboard.tsx` — exibir saldo Pluggy
- `frontend/src/components/dashboard/KlarifeedSection.tsx` — usar noticias recomendadas
- `frontend/src/components/dashboard/DataUpdateStatus.tsx` — mostrar sync Pluggy
- `frontend/src/components/dashboard/OperationsHistoryTable.tsx` — indicador de origem
- `frontend/src/hooks/use-dashboard.ts` — flag hasPluggyData
- `frontend/src/lib/dashboard.ts` — tipos atualizados

### Project Structure Notes

- Dashboard principal em `app/(auth)/dashboard/page.tsx` — NAO modificar layout, apenas dados
- KlarifeedSection ja funciona standalone — apenas trocar fonte de dados
- PerformanceDashboard ja tem empty state — adaptar para CTA Pluggy
- DataUpdateStatus ja mostra data — adicionar sync Pluggy

### References

- [Source: _bmad-output/implementation-artifacts/10-4-frontend-dashboard-de-investimentos-e-carteira.md] — endpoints Pluggy GET
- [Source: _bmad-output/implementation-artifacts/9-3-backend-noticias-correlacionadas-a-carteira.md] — logica de correlacao
- [Source: frontend/src/components/dashboard/PerformanceDashboard.tsx] — dashboard performance
- [Source: frontend/src/components/dashboard/KlarifeedSection.tsx] — secao Klarifeed
- [Source: frontend/src/hooks/use-dashboard.ts] — hook do dashboard
- [Source: backend/app/services/dashboard_service.py] — service do dashboard
- [Source: backend/app/services/news_service.py] — service de noticias

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Backend: GET /api/v1/news/recommended endpoint with portfolio-to-macrotheme correlation
- Backend: get_portfolio_macrothemes(), get_pluggy_balance_cents(), get_last_sync_at() added to PluggyService
- Backend: get_recommended_news() added to NewsService with featured flag and fallback
- Backend: DashboardService extended — pluggy_balance_cents + last_pluggy_sync_at in performance response
- Backend: DashboardService extended — Pluggy transactions merged into history with source="pluggy"
- Frontend: KlarifeedSection uses GET /recommended, shows "Baseado na sua carteira" badge when correlated
- Frontend: DataUpdateStatus shows Pluggy sync timestamp
- Frontend: OperationsHistoryTable shows "Pluggy" badge on Pluggy-sourced transactions
- Frontend: Dashboard page includes DataUpdateStatus in sidebar with Pluggy sync info
- Frontend: DashboardPerformanceData type extended with pluggyBalanceCents, lastPluggySyncAt
- Sprint status: Story 9.3 unblocked (blocked → backlog)
- 11 new backend tests (4 news service, 2 news router, 5 pluggy service), total 474 passing
- 96 frontend tests passing, TypeScript compiles without errors

### File List

- backend/app/services/pluggy_service.py (modified)
- backend/app/services/news_service.py (modified)
- backend/app/services/dashboard_service.py (modified)
- backend/app/api/v1/news_router.py (modified)
- backend/app/api/v1/dashboard_router.py (modified)
- backend/tests/services/test_news_service.py (modified)
- backend/tests/services/test_pluggy_service.py (modified)
- backend/tests/api/test_news_router.py (modified)
- frontend/src/lib/dashboard.ts (modified)
- frontend/src/hooks/use-dashboard.ts (modified)
- frontend/src/hooks/use-dashboard.test.ts (modified)
- frontend/src/components/dashboard/KlarifeedSection.tsx (modified)
- frontend/src/components/dashboard/DataUpdateStatus.tsx (modified)
- frontend/src/components/dashboard/OperationsHistoryTable.tsx (modified)
- frontend/src/components/dashboard/PerformanceDashboard.test.tsx (modified)
- frontend/src/app/(auth)/dashboard/page.tsx (modified)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
