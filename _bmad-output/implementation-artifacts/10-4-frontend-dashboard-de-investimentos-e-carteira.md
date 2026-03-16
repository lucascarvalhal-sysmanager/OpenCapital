# Story 10.4: Frontend — Dashboard de Investimentos e Carteira

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want visualizar meus investimentos consolidados e acompanhar dia a dia,
so that eu tenha visibilidade completa da minha carteira real.

## Acceptance Criteria

1. Given um trader autenticado com investimentos sincronizados, when o trader acessa `/investments`, then visao consolidada exibe: saldo total, distribuicao por tipo de investimento (FIXED_INCOME, MUTUAL_FUND, EQUITY, ETF, etc.).
2. And lista de investimentos agrupados por instituicao com: nome, tipo, subtipo, saldo, quantidade.
3. And historico de transacoes (aplicacoes e resgates) com filtros por periodo e instituicao.
4. And indicador de ultima sincronizacao com opcao de "Atualizar agora" (sync manual via `POST /api/v1/pluggy/items/{itemId}/sync`).
5. And dados carregam em < 3s (NFR3).
6. And skeleton loading durante carregamento.
7. Given um trader sem instituicoes conectadas, when o trader acessa a area de investimentos, then estado vazio convida o trader a conectar sua primeira instituicao via PluggyConnectButton.
8. Given um item com status de erro de sincronizacao, when o trader visualiza a lista, then indicador visual de erro e exibido com mensagem explicativa e opcao de reconectar/retry sync.

## Tasks / Subtasks

- [x] Task 1: Criar endpoints backend para listagem de investimentos e transacoes (AC: 1, 2, 3)
  - [x]Criar rota `GET /api/v1/pluggy/investments` no `pluggy_router.py` — retorna todos os investimentos ativos do usuario (autenticado)
  - [x]Criar rota `GET /api/v1/pluggy/transactions` no `pluggy_router.py` — retorna transacoes com filtro por `period` (7d/30d/90d/ytd/all) e `item_id` opcional
  - [x]Criar rota `GET /api/v1/pluggy/portfolio/summary` — retorna saldo total e distribuicao por tipo
  - [x]Adicionar metodos `list_investments(user_id)`, `list_transactions(user_id, period, item_id)`, `get_portfolio_summary(user_id)` ao `PluggyService`
  - [x]Adicionar schemas Pydantic: `InvestmentResponse`, `InvestmentListResponse`, `TransactionResponse`, `TransactionListResponse`, `PortfolioSummaryResponse`

- [x] Task 2: Reformular pagina `/investments` com dashboard consolidado (AC: 1, 2, 4, 5, 6, 7, 8)
  - [x]Criar componente `PortfolioSummary.tsx` — saldo total + distribuicao por tipo (cards de resumo)
  - [x]Criar componente `InvestmentsList.tsx` — tabela de investimentos agrupados por instituicao
  - [x]Criar componente `SyncIndicator.tsx` — mostra `last_sync_at` + botao "Atualizar agora" com rate limit visual (15min)
  - [x]Refatorar `investments/page.tsx` para incluir: PortfolioSummary → SyncIndicator → InvestmentsList → conexoes (PluggyConnectButton)
  - [x]Manter estado vazio com CTA quando nao ha investimentos
  - [x]Skeleton loading para cada secao

- [x] Task 3: Criar secao de historico de transacoes (AC: 3, 5, 6)
  - [x]Criar componente `TransactionHistory.tsx` — tabela com colunas: data, investimento, tipo (BUY/SELL/TAX/TRANSFER), quantidade, valor
  - [x]Filtros: periodo (7d/30d/90d/ytd/all), instituicao (select com itens conectados)
  - [x]Paginacao client-side ou server-side conforme volume de dados
  - [x]Adicionar secao de transacoes na pagina `/investments` abaixo dos investimentos

- [x] Task 4: Criar hook `useInvestments` e tipos TypeScript (AC: 1-8)
  - [x]Criar `hooks/use-investments.ts` — fetch de investimentos, transacoes e portfolio summary
  - [x]Criar tipos em `lib/investments.ts` — InvestmentData, TransactionData, PortfolioSummary, etc.
  - [x]Seguir pattern existente de `use-dashboard.ts` (apiRequest, loading, error, reload)

- [x] Task 5: Testes backend e validacao frontend (AC: 1-8)
  - [x]Testar endpoints GET de investimentos, transacoes e portfolio summary
  - [x]Testar filtros de periodo e instituicao
  - [x]Testar endpoint retorna vazio quando nao ha dados
  - [x]Validar UI: skeleton loading, estado vazio, erro de sync, botao de retry

## Dev Notes

### Contexto do Desenvolvedor

- Stories 10.1-10.3 ja implementaram todo o backend Pluggy: auth, item CRUD, sync de investimentos/transacoes, sync manual e batch. O dados ja estao no Firestore em `users/{userId}/investments` e `users/{userId}/investment_transactions`.
- **NAO existem endpoints GET** para o frontend consumir investimentos e transacoes — precisam ser criados nesta story (Task 1).
- A pagina `/investments` (Story 10.2) atualmente so lista `pluggy_items` (conexoes). Precisa ser expandida para mostrar os investimentos reais.
- O sync manual (`POST /api/v1/pluggy/items/{itemId}/sync`) ja existe com rate limit de 15min.
- Performance vs CDI sera integrada na Story 10.5 — esta story foca na visao de investimentos e transacoes.

### Modelo de Dados — Firestore

**`users/{userId}/investments/{investmentId}`** (ja populado pelo sync 10.3):
- investment_id, item_id, name, type, subtype, amount, balance, amount_original, amount_profit
- currency_code, value, quantity, rate, rate_type, annual_rate, status, due_date, issuer
- institution_name, last_sync_at, created_at, updated_at

**`users/{userId}/investment_transactions/{transactionId}`** (ja populado pelo sync 10.3):
- investment_id, item_id, type (BUY/SELL/TAX/TRANSFER), amount, date, trade_date
- quantity, value, description, created_at

### Tipos de Investimento (Pluggy)
- FIXED_INCOME: Renda Fixa
- SECURITY: Titulos/Papeis
- MUTUAL_FUND: Fundos
- EQUITY: Acoes
- ETF: ETFs
- COE: COE

### Patterns a Seguir

**Backend:**
- Seguir pattern dos endpoints existentes em `pluggy_router.py` (auth via CURRENT_USER_DEP, success_response wrapper)
- Schemas Pydantic em `app/schemas/pluggy.py`
- Service methods em `app/services/pluggy_service.py` lendo do Firestore
- Filtro de periodo: calcular data limite (`datetime.now(UTC) - timedelta(days=N)`) e filtrar docs no Python (Firestore nao suporta filtros complexos de data facilmente)

**Frontend:**
- Hook pattern: `use-investments.ts` seguindo `use-dashboard.ts` (apiRequest, estados loading/error/data)
- Tipos em `lib/investments.ts` seguindo `lib/dashboard.ts`
- Componentes em `components/investments/` seguindo patterns de `components/dashboard/`
- Skeleton loading com shadcn/ui Skeleton
- Cards de KPI seguindo pattern do PerformanceDashboard (rounded-xl border, text-mono)
- Tabelas seguindo pattern do OperationsHistoryTable (filtros + paginacao)
- Dark theme default, Tailwind CSS classes

**Conversao snake_case → camelCase:**
- Backend retorna snake_case
- Frontend interceptor converte para camelCase automaticamente
- Tipos TypeScript em camelCase

### Estrutura de Componentes Proposta

```
frontend/src/
├── app/(auth)/investments/page.tsx  (refatorar — dashboard completo)
├── components/investments/
│   ├── PortfolioSummary.tsx     (saldo total + distribuicao por tipo)
│   ├── InvestmentsList.tsx      (tabela agrupada por instituicao)
│   ├── TransactionHistory.tsx   (historico com filtros)
│   └── SyncIndicator.tsx        (ultima sync + botao atualizar)
├── hooks/use-investments.ts     (fetch de dados)
└── lib/investments.ts           (tipos TypeScript)
```

### Endpoints Backend a Criar

```
GET /api/v1/pluggy/investments
  Auth: Bearer token
  Response: { data: { investments: [...] } }

GET /api/v1/pluggy/transactions?period=30d&item_id=xxx
  Auth: Bearer token
  Query params: period (7d/30d/90d/ytd/all), item_id (opcional)
  Response: { data: { transactions: [...] } }

GET /api/v1/pluggy/portfolio/summary
  Auth: Bearer token
  Response: { data: { total_balance: N, by_type: { FIXED_INCOME: N, EQUITY: N, ... }, institutions_count: N } }
```

### Project Structure Notes

- Pagina `/investments` ja existe em `app/(auth)/investments/page.tsx` — expandir, nao recriar
- Nav item "Investimentos" ja adicionado no `app-header.tsx` (Story 10.2)
- PluggyConnectButton ja existe em `components/pluggy/PluggyConnectButton.tsx`
- Novos componentes de investimentos em `components/investments/` (novo diretorio)

### References

- [Source: _bmad-output/implementation-artifacts/10-3-backend-sync-de-investimentos-e-transacoes.md] — modelo de dados Firestore
- [Source: _bmad-output/implementation-artifacts/10-2-frontend-pluggy-connect-widget-e-gestao-de-conexoes.md] — pagina investments existente
- [Source: _bmad-output/planning-artifacts/epics.md#Epic 10] — requisitos completos
- [Source: frontend/src/components/dashboard/PerformanceDashboard.tsx] — pattern de dashboard
- [Source: frontend/src/components/dashboard/OperationsHistoryTable.tsx] — pattern de tabela com filtros
- [Source: frontend/src/hooks/use-dashboard.ts] — pattern de hook
- [Source: backend/app/api/v1/pluggy_router.py] — endpoints existentes

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Backend: 3 novos endpoints GET (investments, transactions, portfolio/summary) + 3 service methods + 6 schemas Pydantic
- Frontend: 4 novos componentes (PortfolioSummary, InvestmentsList, TransactionHistory, SyncIndicator)
- Hook useInvestments + tipos TypeScript em lib/investments.ts
- Pagina /investments refatorada com dashboard completo
- 9 novos testes backend (service + router), total 463 passando
- TypeScript compila sem erros

### File List

- backend/app/schemas/pluggy.py (modified)
- backend/app/services/pluggy_service.py (modified)
- backend/app/api/v1/pluggy_router.py (modified)
- backend/tests/services/test_pluggy_service.py (modified)
- frontend/src/lib/investments.ts (new)
- frontend/src/hooks/use-investments.ts (new)
- frontend/src/components/investments/PortfolioSummary.tsx (new)
- frontend/src/components/investments/InvestmentsList.tsx (new)
- frontend/src/components/investments/TransactionHistory.tsx (new)
- frontend/src/components/investments/SyncIndicator.tsx (new)
- frontend/src/app/(auth)/investments/page.tsx (modified)
