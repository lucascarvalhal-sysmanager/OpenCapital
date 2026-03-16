# Story 10.3: Backend — Sync de Investimentos e Transacoes

Status: dev-complete

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want sincronizar posicoes de investimento e transacoes dos itens conectados via Pluggy,
so that os dados do trader estejam sempre atualizados.

## Acceptance Criteria

1. Given um item conectado com sucesso, when o sync e disparado (inicial, diario ou manual), then backend consulta `GET /investments?itemId={itemId}` na API Pluggy e salva dados em `users/{userId}/investments/{investmentId}`.
2. Dados de investimentos salvos com: name, type, subtype, balance, quantity, amount, currencyCode, rate, rateType, annualRate, status, dueDate, issuer, institutionName, lastSyncAt.
3. Transacoes de investimento consultadas via `GET /investments/{investmentId}/transactions` e salvas em `users/{userId}/investment_transactions/{transactionId}` com: investmentId, type (BUY/SELL/TAX/TRANSFER), amount, date, quantity, value.
4. Campo `last_sync_at` do item atualizado apos sync bem sucedido.
5. Given sync diario automatico, when Cloud Run scheduler chama `POST /api/v1/pluggy/sync-all` (autenticado por header interno), then job itera sobre todos os itens conectados ativos de todos os usuarios e sincroniza dados.
6. Itens com erro de conexao (LOGIN_ERROR, OUTDATED) sao marcados com status de erro e nao impedem sync dos demais.
7. Log estruturado registra resultado do sync por item (sucesso/erro, contagem de investimentos e transacoes).
8. Given um trader que solicita sync manual, when chama `POST /api/v1/pluggy/items/{itemId}/sync`, then backend dispara sync imediato para o item especifico.
9. Rate limit de 1 sync manual por item a cada 15 minutos.
10. Retry automatico (max 3 tentativas com backoff) em caso de falha da API Pluggy — dados anteriores permanecem disponiveis (degradacao graciosa).

## Tasks / Subtasks

- [x] Task 1: Adicionar metodos de investments e transactions ao PluggyService (AC: 1, 2, 3)
  - [ ] Implementar `fetch_investments(item_id)` no PluggyService: `GET /investments?itemId={itemId}` com paginacao automatica (loop ate `page >= totalPages`)
  - [ ] Implementar `fetch_investment_transactions(investment_id)` no PluggyService: `GET /investments/{investmentId}/transactions` com paginacao
  - [ ] Retornar listas tipadas (dicts com campos normalizados)

- [x] Task 2: Implementar sync de investimentos por item (AC: 1, 2, 3, 4, 6, 7, 10)
  - [ ] Criar metodo `sync_item_investments(user_id, item_id)` no PluggyService
  - [ ] Verificar status do item na API Pluggy (`GET /items/{id}`) — se LOGIN_ERROR/OUTDATED, marcar item com status "error" e error_message, retornar sem sync
  - [ ] Buscar investimentos via `fetch_investments(item_id)`
  - [ ] Para cada investimento: salvar/atualizar em `users/{userId}/investments/{investmentId}` (upsert via `.set(data, merge=True)`)
  - [ ] Para cada investimento: buscar transacoes via `fetch_investment_transactions(investment_id)` e salvar em `users/{userId}/investment_transactions/{transactionId}`
  - [ ] Atualizar `last_sync_at` do item em `users/{userId}/pluggy_items/{itemId}`
  - [ ] Retornar resumo: `{investments_count, transactions_count, status}`
  - [ ] Erros de API nao devem propagar — log + marcar item com erro, dados anteriores mantidos

- [x] Task 3: Criar endpoint de sync manual por item (AC: 8, 9)
  - [ ] Criar rota `POST /api/v1/pluggy/items/{item_id}/sync` no `pluggy_router.py` — autenticado (trader)
  - [ ] Implementar rate limit: verificar campo `last_manual_sync_at` no doc do item, rejeitar se < 15 minutos
  - [ ] Chamar `sync_item_investments(user_id, item_id)`
  - [ ] Retornar resumo do sync
  - [ ] Schema Pydantic: `SyncResultResponse` com `investments_count`, `transactions_count`, `status`

- [x] Task 4: Criar endpoint de sync em batch (AC: 5, 6, 7)
  - [ ] Criar rota `POST /api/v1/pluggy/sync-all` no `pluggy_router.py`
  - [ ] Autenticacao via header interno `X-Sync-Secret` (comparar com `pluggy_sync_secret` em Settings) — NAO usar Firebase auth
  - [ ] Adicionar `pluggy_sync_secret` em `config.py` e `.env.example`
  - [ ] Iterar sobre TODOS os docs de `users` que possuem subcollection `pluggy_items`
  - [ ] Para cada usuario: listar items ativos, chamar `sync_item_investments` para cada
  - [ ] Coletar resultados: total de usuarios processados, items sincronizados, erros
  - [ ] Log estruturado por item (sucesso/erro) e resumo final
  - [ ] Retornar resumo geral

- [x] Task 5: Testes (AC: 1-10)
  - [ ] Testar `fetch_investments` — paginacao, campos retornados
  - [ ] Testar `fetch_investment_transactions` — paginacao
  - [ ] Testar `sync_item_investments` — fluxo completo (mock API + Firestore)
  - [ ] Testar sync com item em status de erro (LOGIN_ERROR) — nao faz sync, marca erro
  - [ ] Testar sync manual endpoint — sucesso e rate limit (rejeitar se < 15min)
  - [ ] Testar sync-all endpoint — header auth, iteracao sobre usuarios
  - [ ] Testar retry em erros transientes
  - [ ] Testar degradacao graciosa (dados anteriores mantidos em caso de erro)

## Dev Notes

### Contexto do Desenvolvedor

- Story 10.1 implementou `PluggyService` com auth, `_request` helper, retry, e item CRUD. Todos os novos metodos devem ser adicionados a esse service existente.
- NAO existe infraestrutura de scheduler no backend. O sync diario sera chamado externamente pelo Cloud Run Scheduler via HTTP POST para o endpoint `/api/v1/pluggy/sync-all`.
- O endpoint sync-all usa autenticacao por header secreto (nao Firebase auth) — pattern semelhante a webhooks.
- A API Pluggy retorna resultados paginados (`page`, `total`, `totalPages`, `results`). Implementar loop de paginacao.
- Rate limit de sync manual: 15 minutos por item. Usar campo `last_manual_sync_at` no doc do item no Firestore.

### Modelo de Dados — Firestore

```
Collection: users/{userId}/investments
Document ID: {investmentId} (o ID do investimento no Pluggy)
Fields:
  investment_id: string
  item_id: string
  name: string
  type: string (FIXED_INCOME, SECURITY, MUTUAL_FUND, EQUITY, ETF, COE)
  subtype: string | null
  amount: number (valor bruto)
  balance: number (saldo liquido atual)
  amount_original: number | null (valor investido original)
  amount_profit: number | null (lucro)
  currency_code: string (BRL, USD)
  value: number | null (valor da cota)
  quantity: number | null (quantidade de cotas)
  rate: number | null (taxa %)
  rate_type: string | null (CDI, SELIC, IPCA, etc.)
  annual_rate: number | null (rendimento anual %)
  status: string (ACTIVE, PENDING, TOTAL_WITHDRAWAL)
  due_date: string | null (ISO 8601)
  issuer: string | null
  institution_name: string | null
  last_sync_at: string (ISO 8601)
  created_at: string (ISO 8601)
  updated_at: string (ISO 8601)

Collection: users/{userId}/investment_transactions
Document ID: {auto-generated or composite}
Fields:
  investment_id: string
  item_id: string
  type: string (BUY, SELL, TAX, TRANSFER)
  amount: number
  date: string (ISO 8601)
  trade_date: string | null
  quantity: number | null
  value: number | null (valor da cota na operacao)
  description: string | null
  created_at: string (ISO 8601)
```

### API Pluggy — Endpoints de Investimentos

```
GET /investments?itemId={itemId}&page=1&pageSize=20
  Auth: X-API-KEY
  Response: { page, total, totalPages, results: [Investment] }

GET /investments/{id}/transactions
  Auth: X-API-KEY
  Response: { page, total, totalPages, results: [InvestmentTransaction] }

GET /items/{id}
  Auth: X-API-KEY
  Response: { id, status, connector, ... }
```

**Investment fields relevantes:** id, itemId, name, type, subtype, amount, balance, amountOriginal, amountProfit, currencyCode, value, quantity, rate, rateType, annualRate, status, dueDate, issuer, institution.name

**InvestmentTransaction fields relevantes:** date, tradeDate, quantity, value, amount, type (BUY/SELL/TAX/TRANSFER), description

### Endpoints Novos

```
POST /api/v1/pluggy/items/{item_id}/sync
  Auth: Bearer token (trader)
  Response: { data: { investments_count: N, transactions_count: N, status: "success" } }
  Rate limit: 1 por item a cada 15 minutos
  Status: 200

POST /api/v1/pluggy/sync-all
  Auth: X-Sync-Secret header (comparar com settings.pluggy_sync_secret)
  Response: { data: { users_processed: N, items_synced: N, items_errored: N } }
  Status: 200
```

### Conformidade Arquitetural

- Novos metodos em `backend/app/services/pluggy_service.py` — extender service existente.
- Novos endpoints em `backend/app/api/v1/pluggy_router.py` — extender router existente.
- Novos schemas em `backend/app/schemas/pluggy.py` — extender schemas existentes.
- Config: adicionar `pluggy_sync_secret` em `backend/app/core/config.py`.
- Pattern de batch: usar `.stream()` para iterar sobre Firestore (ver `admin_metrics_service.py`).
- Response wrapper: `success_response(data)`.
- Error handling: `AppException` com codes padronizados.

### Requisitos de Bibliotecas e Frameworks

- Nenhuma nova dependencia necessaria — tudo ja disponivel (httpx, tenacity, firebase_admin, structlog).

### Requisitos de Estrutura de Arquivos

- **Arquivos a modificar**:
  - `backend/app/services/pluggy_service.py` — adicionar metodos de sync
  - `backend/app/api/v1/pluggy_router.py` — adicionar endpoints de sync
  - `backend/app/schemas/pluggy.py` — adicionar schemas de resposta
  - `backend/app/core/config.py` — adicionar `pluggy_sync_secret`
  - `backend/.env.example` — adicionar `PLUGGY_SYNC_SECRET`
  - `backend/tests/services/test_pluggy_service.py` — adicionar testes de sync

### Requisitos de Testes

- Mockar chamadas HTTP a API Pluggy — nenhuma chamada real.
- Mockar Firestore com `_FakeDB` pattern (ja usado em test_pluggy_service.py).
- Testar paginacao (mock de multiplas paginas).
- Testar item com erro de conexao — nao sincroniza, marca status erro.
- Testar rate limit de sync manual (15 min).
- Testar sync-all com header auth — aceitar/rejeitar.
- Testar degradacao graciosa — dados existentes mantidos quando API falha.
- Testes existentes devem continuar passando (zero regressao).

### Previous Story Intelligence

- Story 10.1 (Backend Pluggy): Criou PluggyService com `_authenticate`, `_request`, `register_item`, `list_items`, `disconnect_item`. 19 testes. Pattern de FakeDB/FakeCollection ja implementado. **Extender esse service.**
- Story 10.2 (Frontend Pluggy): Criou pagina de investimentos com lista de items e widget. Frontend espera endpoint de sync manual para futura integracao.
- Aprendizados 10.1: API key cache funciona bem, 401 auto-refresh, disconnect handles 4xx gracefully. Mesmos patterns se aplicam ao sync.

### Git Intelligence Summary

- Commits recentes: `981117d feat(pluggy): add frontend Pluggy Connect widget` e `5956c52 feat(pluggy): add Pluggy API integration`.
- Pattern de testes router: precisa de header `Origin: http://localhost:3000` para POST (CSRF), e mock em `app.api.deps.verify_access_token`.
- Pattern de batch Firestore: `admin_metrics_service.py` usa `.stream()` para iterar users.

### Latest Tech Information

- **Pluggy Investments API:** `GET /investments?itemId=xxx` retorna paginado com `page`, `total`, `totalPages`, `results`.
- **InvestmentTypes:** FIXED_INCOME, SECURITY, MUTUAL_FUND, EQUITY, ETF, COE.
- **InvestmentTransaction types:** BUY, SELL, TAX, TRANSFER.
- **Paginacao:** pageSize default 20, sem limite maximo documentado. Usar 100 para reduzir requests.
- **Rate Limits:** 360 req/min para GET endpoints. Sync de muitos usuarios pode atingir limite — considerar delay entre items.
- **Item status:** Verificar antes de sync. Se UPDATING/WAITING_USER_INPUT, pular sync.

### Project Context Reference

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-10, Story 10.3]
- [Source: _bmad-output/planning-artifacts/prd.md#FR67-FR69]
- [Source: _bmad-output/implementation-artifacts/10-1-backend-integracao-pluggy-api-e-gerenciamento-de-itens.md — story anterior]
- [Source: backend/app/services/pluggy_service.py — service a extender]
- [Source: backend/app/services/admin_metrics_service.py — pattern de batch Firestore]
- [Source: docs.pluggy.ai/reference/investments-list — API reference]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

### File List

## Change Log
