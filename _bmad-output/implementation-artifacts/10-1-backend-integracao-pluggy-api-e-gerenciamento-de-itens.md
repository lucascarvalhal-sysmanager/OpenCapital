# Story 10.1: Backend — Integracao Pluggy API e Gerenciamento de Itens

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want integrar com a API Pluggy para autenticacao, criacao e gerenciamento de itens conectados,
so that os traders possam conectar suas contas de investimento de forma segura.

## Acceptance Criteria

1. Given a plataforma com client_id e client_secret do Pluggy configurados, when o backend inicializa a integracao, then service `pluggy_service.py` encapsula toda comunicacao com a API Pluggy.
2. Autenticacao via API key gera access token com renovacao automatica (expira em 2h).
3. client_id e client_secret armazenados como variaveis de ambiente (Google Secret Manager em producao).
4. Given um trader autenticado, when solicita Connect Token via `POST /api/v1/pluggy/connect-token`, then backend gera token com escopo do usuario (expira em 30min).
5. Given o Pluggy Connect Widget finaliza com sucesso (item criado), when frontend envia o itemId via `POST /api/v1/pluggy/items`, then backend salva o item na colecao `users/{userId}/pluggy_items/{itemId}` com: itemId, institutionName, status, connectedAt, lastSyncAt.
6. Given um trader com itens conectados, when chama `GET /api/v1/pluggy/items`, then endpoint retorna lista de instituicoes conectadas com status de cada uma.
7. Given um trader que deseja desconectar uma instituicao, when chama `DELETE /api/v1/pluggy/items/{itemId}`, then item e removido na API Pluggy e marcado como desconectado no Firestore (soft-delete, dados historicos mantidos).
8. Log de auditoria registra conexao, desconexao e erros de itens.

## Tasks / Subtasks

- [x] Task 1: Configuracao e settings do Pluggy (AC: 1, 2, 3)
  - [x] Adicionar `pluggy_client_id`, `pluggy_client_secret`, `pluggy_api_base_url` em `backend/app/core/config.py`
  - [x] Adicionar variaveis ao `backend/.env.example`
  - [x] Adicionar variaveis ao CI/CD (`.github/workflows/backend-ci-cd.yml`) — `pluggy_client_id` e `pluggy_api_base_url` como env vars, `pluggy_client_secret` como secret do Google Secret Manager

- [x] Task 2: Criar PluggyService com autenticacao (AC: 1, 2)
  - [x] Criar `backend/app/services/pluggy_service.py` seguindo pattern do `ActiveCampaignService`
  - [x] Implementar `_authenticate()`: `POST https://api.pluggy.ai/auth` com `clientId` e `clientSecret`, retorna API key (JWT, 2h TTL)
  - [x] Cache do API key em memoria com renovacao automatica antes da expiracao
  - [x] Implementar `_request(method, path, **kwargs)` helper com error classification (transient vs permanent)
  - [x] Retry via tenacity: 3 tentativas, backoff exponencial (1-4s), apenas em erros transientes (5xx, timeout)
  - [x] Custom exceptions: `PluggyError` (4xx, nao retryable) e `PluggyTransientError` (5xx/timeout, retryable)

- [x] Task 3: Criar endpoint de Connect Token (AC: 4)
  - [x] Implementar `create_connect_token(user_id)` no PluggyService: `POST /connect_token` com `options.clientUserId` = uid do trader
  - [x] Criar rota `POST /api/v1/pluggy/connect-token` no `pluggy_router.py` — autenticado (trader)
  - [x] Criar schema Pydantic `ConnectTokenResponse` com `accessToken: str`

- [x] Task 4: Criar endpoints de gerenciamento de itens (AC: 5, 6, 7, 8)
  - [x] Implementar `register_item(user_id, item_id)` no PluggyService: busca dados do item na API (`GET /items/{id}`), salva em `users/{userId}/pluggy_items/{itemId}`
  - [x] Implementar `list_items(user_id)` no PluggyService: lista docs de `users/{userId}/pluggy_items` filtrando `status != "disconnected"`
  - [x] Implementar `disconnect_item(user_id, item_id)` no PluggyService: `DELETE /items/{id}` na API Pluggy + soft-delete no Firestore (status = "disconnected", disconnectedAt)
  - [x] Criar rota `POST /api/v1/pluggy/items` — body: `{itemId: str}`, autenticado
  - [x] Criar rota `GET /api/v1/pluggy/items` — autenticado
  - [x] Criar rota `DELETE /api/v1/pluggy/items/{item_id}` — autenticado
  - [x] Schemas Pydantic: `RegisterItemRequest`, `PluggyItemResponse`, `PluggyItemListResponse`
  - [x] Audit log para cada operacao (item_connected, item_disconnected, item_error)

- [x] Task 5: Testes (AC: 1-8)
  - [x] Criar `backend/tests/services/test_pluggy_service.py`
  - [x] Testar `_authenticate` — gera API key, renova apos expiracao
  - [x] Testar `create_connect_token` — retorna accessToken
  - [x] Testar `register_item` — busca item na API, salva no Firestore com campos corretos
  - [x] Testar `list_items` — retorna apenas itens ativos (nao desconectados)
  - [x] Testar `disconnect_item` — chama DELETE na API, marca como desconectado no Firestore
  - [x] Testar retry em erros transientes (5xx) e fail imediato em erros permanentes (4xx)
  - [x] Testar que erros de autenticacao (401) tentam renovar o API key
  - [x] Testar router endpoints com mocks (autenticacao, request/response)

## Dev Notes

### Contexto do Desenvolvedor

- Este e o primeiro epic de integracao com Open Finance (Pluggy). Nao ha codigo Pluggy existente no projeto.
- O pattern de referencia mais proximo e o `ActiveCampaignService` (`activecampaign_service.py`) — seguir a mesma estrutura: service encapsulado, `_request` helper, error classification, retry com tenacity.
- Todos os endpoints do Pluggy router exigem autenticacao (trader logado) — diferente do password reset que era publico.
- A API Pluggy NAO tem SDK oficial para Python. Usar `httpx` direto (ja no projeto).
- O Pluggy API key (server-side) expira em 2h. Implementar cache em memoria no service com renovacao automatica.
- O Connect Token (frontend) expira em 30min. Gerar um novo a cada vez que o trader solicitar.

### Modelo de Dados — Firestore

```
Collection: users/{userId}/pluggy_items
Document ID: {itemId} (o ID do item no Pluggy)
Fields:
  item_id: string
  institution_name: string
  institution_logo: string | null
  connector_id: number
  status: "connected" | "updating" | "error" | "disconnected"
  pluggy_status: string (status original do Pluggy: UPDATED, LOGIN_ERROR, etc.)
  connected_at: string (ISO 8601)
  last_sync_at: string | null
  disconnected_at: string | null
  error_message: string | null
  created_at: string (ISO 8601)
  updated_at: string (ISO 8601)
```

### Endpoints Detalhados

```
POST /api/v1/pluggy/connect-token
  Auth: Bearer token (trader)
  Body: {} (vazio)
  Response: {"accessToken": "eyJ..."}
  Status: 200

POST /api/v1/pluggy/items
  Auth: Bearer token (trader)
  Body: {"itemId": "uuid-do-pluggy"}
  Response: {"item": {itemId, institutionName, status, connectedAt, ...}}
  Status: 201

GET /api/v1/pluggy/items
  Auth: Bearer token (trader)
  Response: {"items": [{itemId, institutionName, status, connectedAt, lastSyncAt, ...}]}
  Status: 200

DELETE /api/v1/pluggy/items/{item_id}
  Auth: Bearer token (trader)
  Response: {"message": "Instituicao desconectada com sucesso."}
  Status: 200
```

### API Pluggy — Referencia Tecnica

- **Base URL:** `https://api.pluggy.ai`
- **Autenticacao:** `POST /auth` com body `{"clientId": "...", "clientSecret": "..."}` → retorna `{"apiKey": "JWT"}`
- **Connect Token:** `POST /connect_token` com header `X-API-KEY: {apiKey}` e body `{"options": {"clientUserId": "uid"}}`
- **Items:** `GET /items/{id}`, `DELETE /items/{id}` — header `X-API-KEY: {apiKey}`
- **Rate Limits:** 360 req/min para a maioria dos endpoints, 20 req/min para PATCH /items
- **HTTP 429:** Retorna headers `RateLimit-Limit`, `RateLimit-Reset`, `Retry-After: 60`
- **Versionamento:** Nao tem versionamento de API — novos campos podem aparecer nas respostas (ignorar campos desconhecidos)
- **TLS:** Minimo TLSv1.2

### Item Status do Pluggy

| Status | Significado | Acao |
|--------|------------|------|
| UPDATING | Sync em progresso | Aguardar |
| UPDATED | Sync concluido | Dados disponiveis |
| LOGIN_ERROR | Credenciais invalidas | Reconectar |
| OUTDATED | Erro inesperado | Pode ser retentado |
| WAITING_USER_INPUT | MFA necessario | Input do usuario |

### Seguranca

- `client_id` e `client_secret` armazenados no Google Secret Manager (producao) ou `.env` (dev).
- API key NUNCA logado em texto — apenas ultimos 8 chars para debug.
- Dados de itens isolados por usuario: `users/{userId}/pluggy_items/` — Firestore rules ja garantem isolacao.
- Todos os endpoints exigem autenticacao Firebase.
- Timeout de 10s para chamadas a API Pluggy.

### Conformidade Arquitetural

- Service em `backend/app/services/pluggy_service.py`.
- Router em `backend/app/api/v1/pluggy_router.py` (novo router, registrar no `app/main.py`).
- Schemas Pydantic em `backend/app/schemas/pluggy.py`.
- Config via `pydantic_settings` em `backend/app/core/config.py`.
- Naming: `snake_case` backend.
- Response wrapper: `success_response(data, request_id=request_id)`.
- Error handling: `AppException` com codes padronizados.

### Requisitos de Bibliotecas e Frameworks

- `httpx==0.28.1` — ja no requirements, HTTP client.
- `tenacity==9.1.4` — ja no requirements, retry.
- `firebase_admin` — ja disponivel, Firestore access.
- `pydantic` — ja disponivel, schemas.
- `structlog` — ja disponivel, logging.
- **Nenhuma nova dependencia necessaria.**

### Requisitos de Estrutura de Arquivos

- **Novos arquivos**:
  - `backend/app/services/pluggy_service.py`
  - `backend/app/api/v1/pluggy_router.py`
  - `backend/app/schemas/pluggy.py`
  - `backend/tests/services/test_pluggy_service.py`
- **Arquivos a modificar**:
  - `backend/app/core/config.py` — adicionar 3 settings do Pluggy
  - `backend/app/main.py` — registrar `pluggy_router`
  - `backend/.env.example` — adicionar variaveis do Pluggy
  - `.github/workflows/backend-ci-cd.yml` — adicionar variaveis de deploy

### Requisitos de Testes

- Todos os testes devem mockar chamadas HTTP a API Pluggy — nenhuma chamada real.
- Mockar Firestore com `_FakeDB`, `_FakeCollection` pattern (ver `test_password_reset_service.py`).
- Testar renovacao automatica do API key (mockar expiracao).
- Testar error classification (transient vs permanent).
- Testar retry logic (mock 5xx → sucesso na 2a tentativa).
- Testes existentes devem continuar passando (zero regressao).

### Previous Story Intelligence

- Story 1.8 (ActiveCampaign): Criou `ActiveCampaignService` com pattern completo — `_request` helper, error classification (`ActiveCampaignError` vs `ActiveCampaignTransientError`), retry com tenacity, config via Settings. **Seguir este pattern exatamente.**
- Story 1.9 (Password Reset): Mostrou como adicionar variaveis de ambiente ao CI/CD — env vars normais vs secrets do Google Secret Manager.
- Story 5.2 (Admin Agentes): Mostrou pattern de cadastro chave/valor no Firestore.
- Story 5.3 (Flows Agentes): Mostrou pattern de service que faz chamadas HTTP externas com retry.

### Git Intelligence Summary

- Commits recentes focam em dashboard, audit logs, e metricas de agentes.
- Pattern de CI/CD para secrets: `--set-secrets` no gcloud run deploy.
- Pattern de CI/CD para env vars: `--set-env-vars` no gcloud run deploy.
- Ultimo commit relevante para integracao externa: `a299650 feat(auth): add ActiveCampaign integration`.

### Latest Tech Information

- **Pluggy API:** Sem versionamento — campos novos podem aparecer (usar modelos flexiveis).
- **Pluggy Auth:** `POST /auth` com `clientId` + `clientSecret` → `{"apiKey": "JWT"}` (2h TTL).
- **Connect Token:** `POST /connect_token` com `options.clientUserId` → `{"accessToken": "JWT"}` (30min TTL).
- **Items API:** CRUD padrao REST — `GET /items/{id}`, `DELETE /items/{id}`.
- **Rate Limits:** 360 req/min maioria, 20 req/min para PATCH /items, HTTP 429 com `Retry-After`.
- **Python SDK:** Nao existe oficial. Usar httpx direto.
- **Webhooks:** Disponivel para `item/created`, `item/updated`, `item/error`, etc. — considerar para stories futuras (10.3).
- **Auto-sync:** Disponivel em producao (24/12/8h baseado em plano) — complementar com sync manual.

### Project Context Reference

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-10, Story 10.1]
- [Source: _bmad-output/planning-artifacts/prd.md#FR65-FR70]
- [Source: _bmad-output/planning-artifacts/architecture.md#External-Integrations]
- [Source: backend/app/services/activecampaign_service.py — pattern de referencia]
- [Source: backend/app/core/config.py — Settings pattern]
- [Source: backend/app/api/v1/auth_router.py — router pattern]
- [Source: docs.pluggy.ai — API reference]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- All 5 tasks implemented in a single pass
- 19 tests covering auth, request helper, connect token, item CRUD, and router endpoints
- 444 total tests pass (zero regression)
- Lint clean (ruff check)
- Followed ActiveCampaignService pattern exactly: custom exceptions, _request helper, tenacity retry, config via Settings
- API key cached in memory with 5-min early refresh margin
- 401 responses trigger automatic API key renewal (single retry)
- Disconnect gracefully handles 4xx from Pluggy API (item may already be gone)
- Audit logging on register and disconnect operations via AuditService

### File List

- `backend/app/core/config.py` — added pluggy_client_id, pluggy_client_secret, pluggy_api_base_url
- `backend/.env.example` — added PLUGGY_CLIENT_ID, PLUGGY_CLIENT_SECRET, PLUGGY_API_BASE_URL
- `.github/workflows/backend-ci-cd.yml` — added Pluggy env vars (dev+prd) and pluggy-client-secret to set-secrets
- `backend/app/services/pluggy_service.py` — NEW: PluggyService with auth, connect token, item CRUD
- `backend/app/api/v1/pluggy_router.py` — NEW: 4 endpoints (connect-token, register, list, disconnect)
- `backend/app/schemas/pluggy.py` — NEW: Pydantic schemas
- `backend/app/main.py` — registered pluggy_router
- `backend/tests/services/test_pluggy_service.py` — NEW: 19 tests

## Change Log
