# Story 5.3: Agent Runtime Provider via Cloud Run

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want ter uma camada de execucao de agentes baseada em provider abstraction,
so that runtimes externos em Cloud Run sejam consumidos via HTTP sem acoplamento ao Agent Engine SDK.

## Acceptance Criteria

1. **Given** a camada de execucao implementada em `agent_service.py`
   **When** um agente e executado
   **Then** `agent_service` delega a chamada para um provider interno (`CloudRunAgentProvider`)
   **And** o provider faz chamada HTTP ao `runtime_endpoint` configurado no registry
   **And** timeout configuravel por agente (campo `config.timeout_seconds`, fallback para setting global)
   **And** retry com backoff exponencial para erros transitorios via `tenacity`
   **And** circuit breaker por `agent_id` (isolamento: falha do agente A nao afeta B)
   **And** logs estruturados por chamada: `request_id`, `agent_id`, `status`, `duration_ms`, `attempt`

2. **Given** um runtime de agente indisponivel ou com timeout
   **When** a plataforma tenta se comunicar
   **Then** circuit breaker abre apos falhas consecutivas (threshold configuravel)
   **And** resposta `503` retornada com `AppException(code="AGENT_RUNTIME_UNAVAILABLE")`
   **And** outros agentes continuam funcionando normalmente (NFR22 - degradacao graciosa)
   **And** breaker fecha automaticamente apos cooldown + chamada bem-sucedida

3. **Given** respostas heterogeneas dos runtimes externos
   **When** o backend recebe o retorno
   **Then** a resposta e normalizada em um envelope canonico unico
   **And** o envelope suporta tanto `conversation` quanto `action`
   **And** campos: `agent_id`, `interaction_mode`, `session_id`, `result{kind, renderer_key, data}`, `error{code, detail}`

4. **Given** um agente com `supports_session=true`
   **When** o trader cria, lista, carrega ou deleta sessoes
   **Then** as operacoes sao delegadas ao provider que faz proxy HTTP para o runtime
   **And** sessoes sao gerenciadas pelo runtime externo, nao pela plataforma

5. **Given** agente com `status=inactive` ou inexistente
   **When** tentativa de execucao
   **Then** erro funcional retornado (400/404, nao 503)
   **And** nao entra em retry nem afeta circuit breaker

## Tasks / Subtasks

- [x] Backend: criar provider abstraction (AC: 1, 3)
  - [x] Criar `backend/app/services/agent_provider.py`
  - [x] Definir protocol `AgentProvider` com metodos: `invoke(agent_config, input_data, session_id?, request_id?) -> AgentEnvelope`, `invoke_stream(agent_config, input_data, session_id?, request_id?) -> AsyncIterator[AgentEnvelope]`
  - [x] Implementar `CloudRunAgentProvider` que usa `httpx.AsyncClient` para chamar `runtime_endpoint`
  - [x] Request: `POST {runtime_endpoint}/invoke` com body canonico
  - [x] Streaming: `POST {runtime_endpoint}/stream` com `httpx` async streaming (se `transport_mode=stream`)
  - [x] Tratar respostas HTTP do runtime e normalizar em `AgentEnvelope`
  - [x] Mapear erros HTTP do runtime (4xx, 5xx, timeout) para excecoes tipadas

- [x] Backend: definir esquema do envelope canonico (AC: 3)
  - [x] Adicionar em `backend/app/schemas/agent.py`:
    - `AgentEnvelope(agent_id, interaction_mode, transport_mode, session_id?, result?, error?)`
    - `AgentResult(kind: "markdown"|"structured_json", renderer_key?, data)`
    - `AgentError(code, detail)`
  - [x] Manter schemas existentes (`AgentInvokePayload`, `AgentFeedbackPayload`, etc.) sem quebra

- [x] Backend: refatorar `agent_service.py` para usar provider (AC: 1, 2, 4, 5)
  - [x] Substituir chamadas ao Vertex AI Agent Engine SDK por chamadas ao `CloudRunAgentProvider`
  - [x] Remover imports e uso direto de `google.cloud.aiplatform` e `google.genai`
  - [x] Manter: circuit breaker por agent_id, retry via `tenacity`, timeout configuravel
  - [x] Manter: `_is_circuit_open`, `_record_success`, `_record_failure_and_maybe_open`
  - [x] Refatorar `_invoke_with_retry` para chamar `provider.invoke()` ao inves de `_call_agent_engine()`
  - [x] Refatorar session CRUD (`create_session`, `list_sessions`, `get_session`, `delete_session`) para proxy HTTP via provider
  - [x] Remover `_stream_query_adk`, `_parse_endpoint_parts` e logica especifica do SDK
  - [x] Manter `_load_user_profile`, `_merge_state`, `_compose_input_with_state` (contexto de usuario)
  - [x] Validar `status=active` antes de invocar (erro funcional, nao 503)
  - [x] Ler `interaction_mode`, `transport_mode`, `result_mode` do agent config para montar request

- [x] Backend: migrar config settings (AC: 1, 2)
  - [x] Alterar `backend/app/core/config.py`:
    - Renomear `agent_engine_*` para `agent_runtime_*`
    - `agent_runtime_timeout_seconds` (default: 120)
    - `agent_runtime_retry_attempts` (default: 2)
    - `agent_runtime_backoff_min_seconds` (default: 1.0)
    - `agent_runtime_backoff_max_seconds` (default: 5.0)
    - `agent_runtime_circuit_breaker_failure_threshold` (default: 3)
    - `agent_runtime_circuit_breaker_cooldown_seconds` (default: 30)
  - [x] Remover `agent_engine_project_id` e `agent_engine_location` (nao mais necessarios)

- [x] Backend: atualizar router de execucao (AC: 1, 3, 4)
  - [x] Renomear `backend/app/api/v1/agent_engine_router.py` para `agent_runtime_router.py`
  - [x] Atualizar imports em `backend/app/main.py`
  - [x] Manter mesmos endpoints e paths HTTP (nao quebrar frontend):
    - `POST /api/v1/agents/{agent_id}/invoke`
    - `POST /api/v1/agents/{agent_id}/sessions`
    - `GET /api/v1/agents/{agent_id}/sessions`
    - `GET /api/v1/agents/{agent_id}/sessions/{session_id}`
    - `DELETE /api/v1/agents/{agent_id}/sessions/{session_id}`
    - `POST /api/v1/agents/{agent_id}/sessions/{session_id}/generate-title`
    - `POST /api/v1/agents/{agent_id}/feedback`
  - [x] Atualizar resposta de `invoke` para retornar `AgentEnvelope` serializado

- [x] Backend: atualizar WebSocket router (AC: 1)
  - [x] Alterar `backend/app/api/v1/agents_ws_router.py`
  - [x] Substituir chamadas ao SDK por chamadas ao `agent_service` refatorado
  - [x] Manter formato de mensagens WebSocket existente (`agent_thinking`, `agent_response`, `agent_error`)
  - [x] Internamente usar provider para obter dados

- [x] Backend: atualizar dependencias (AC: 1)
  - [x] Remover `google-cloud-aiplatform` de `backend/requirements.txt`
  - [x] Manter `tenacity` (usado para retry/backoff)
  - [x] Manter `httpx` (ja presente, usado para chamadas HTTP ao runtime)

- [x] Backend: testes (AC: 1, 2, 3, 4, 5)
  - [x] Criar `backend/tests/services/test_agent_provider.py`:
    - Chamada HTTP bem-sucedida retorna `AgentEnvelope` valido
    - Timeout do runtime retorna excecao tipada
    - Erro HTTP 5xx retorna excecao transiente
    - Erro HTTP 4xx retorna excecao nao-transiente
    - Streaming retorna chunks iteraveis
  - [x] Atualizar `backend/tests/services/test_agent_service.py`:
    - Sucesso: provider chamado com config correta e resultado normalizado
    - Timeout: retry executado, breaker registra falha
    - Circuit breaker: abre apos threshold, bloqueia novas chamadas, fecha apos cooldown
    - Agente inativo: erro 400, sem retry
    - Agente inexistente: erro 404, sem retry
    - Session CRUD: proxy para provider funciona
  - [x] Atualizar `backend/tests/api/test_agent_engine_router.py` (renomear para `test_agent_runtime_router.py`):
    - `POST /invoke` retorna envelope canonico
    - `503` em indisponibilidade com `AGENT_RUNTIME_UNAVAILABLE`
    - Contrato `{data, meta}` / `{error, meta}` preservado
  - [x] Regressao: endpoints existentes de admin (`/api/v1/admin/agents`) e discovery (`/api/v1/agents`) continuam sem quebra

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes, Runtime Abstraction & Experiencias de Interacao**
- **CORRECT-COURSE 2026-03-08:** esta story foi redefinida. O correct-course aprovado migra o Epic 5 de `Agent Engine/WebSocket-first` para `runtime abstraction` com modos `conversation/action` e streaming sob demanda.
- Story 5.1 (review) entregou workspace trader com visualizacao de agentes.
- Story 5.2 (review) entregou CRUD admin com metadata de runtime (`runtime_endpoint`, `interaction_mode`, `transport_mode`, `result_mode`, `renderer_key`, `supports_session`, `input_schema`).
- **Story 5.3** (esta) refatora o backend de SDK wrapper para runtime abstraction. E o core da migracao.
- Story 5.4 depende do envelope canonico definido aqui para normalizar audit logs.
- Story 5.5 depende do provider funcional para implementar dual interaction modes no frontend.

### Technical Requirements

- **Refactor, nao rewrite:** `agent_service.py` tem 1087 linhas. A maioria da logica de resiliencia (circuit breaker, retry, timeout) e reutilizavel. O que muda e o mecanismo de execucao (SDK → HTTP via provider).
- **Provider como modulo separado:** `agent_provider.py` contem a interface `AgentProvider` (Protocol) e a implementacao `CloudRunAgentProvider`. O `agent_service.py` recebe o provider por composicao.
- **Envelope canonico** (definido na sprint-change-proposal):

```python
class AgentResult(BaseModel):
    kind: Literal["markdown", "structured_json"]
    renderer_key: str | None = None
    data: Any  # string para markdown, dict para structured_json

class AgentError(BaseModel):
    code: str
    detail: str

class AgentEnvelope(BaseModel):
    agent_id: str
    interaction_mode: Literal["conversation", "action"]
    transport_mode: Literal["request_response", "stream"]
    session_id: str | None = None
    result: AgentResult | None = None
    error: AgentError | None = None
```

- **Contrato HTTP com o runtime externo:**
  - Request: `POST {runtime_endpoint}/invoke`
  - Body: `{"input": str, "session_id": str|null, "metadata": {...}}`
  - Response 200: `{"result": {"kind": "markdown", "data": "..."}, "session_id": "..."}`
  - Response 4xx/5xx: `{"error": {"code": "...", "detail": "..."}}`
  - Stream: `POST {runtime_endpoint}/stream` com `text/event-stream`
- **Session CRUD via runtime:**
  - `POST {runtime_endpoint}/sessions` → create
  - `GET {runtime_endpoint}/sessions?user_id=X` → list
  - `GET {runtime_endpoint}/sessions/{session_id}` → get with events
  - `DELETE {runtime_endpoint}/sessions/{session_id}` → delete
  - O runtime gerencia sessoes internamente; a plataforma faz proxy HTTP.
- **Contrato de erro padronizado:**
  - Runtime indisponivel: `AppException(code="AGENT_RUNTIME_UNAVAILABLE", status_code=503)`
  - Agente inativo: `AppException(code="AGENT_INACTIVE", status_code=400)`
  - Agente nao encontrado: `AppException(code="AGENT_NOT_FOUND", status_code=404)`
  - Validacao de input: `AppException(code="VALIDATION_ERROR", status_code=422)`

### Architecture Compliance

- **Boundaries existentes (MANTER):**
  - Router em `backend/app/api/v1`
  - Service em `backend/app/services`
  - Schemas em `backend/app/schemas`
  - Excecoes via `AppException` (`backend/app/core/exceptions.py`)
  - Wrapper de resposta via `success_response`/`error_response` (`backend/app/core/response.py`)
  - RBAC via `require_role` (`backend/app/api/deps.py`)
- **Novo modulo:** `backend/app/services/agent_provider.py` — unico ponto de contato com runtimes externos.
- **agent_service continua como facade:** orquestra provider, circuit breaker, retry, audit, contexto do usuario.
- **Frontend nao muda nesta story.** Os endpoints HTTP permanecem com os mesmos paths. O frontend continua consumindo a mesma API.
- **WebSocket router continua funcional** mas internamente usa provider ao inves de SDK.
- **Naming:** `snake_case` em todo o backend (Python, API, Firestore).

### Library / Framework Requirements

- **Remover:** `google-cloud-aiplatform` de `backend/requirements.txt`
- **Manter:** `tenacity==9.1.4` (retry/backoff), `httpx==0.28.1` (chamadas HTTP ao runtime), `structlog==25.4.0` (logging estruturado)
- **NAO adicionar dependencias novas.** Tudo necessario ja esta no requirements.txt.
- **NAO promover upgrades** de versao da stack existente.
- Baseline: `fastapi==0.135.0`, `pydantic==2.11.7`, `firebase-admin==7.1.0`, `uvicorn==0.35.0`

### File Structure Requirements

- **Backend (NOVOS):**
  - `backend/app/services/agent_provider.py` — Protocol `AgentProvider` + `CloudRunAgentProvider`
  - `backend/tests/services/test_agent_provider.py` — testes do provider
- **Backend (ALTERAR — ja existem):**
  - `backend/app/services/agent_service.py` — refatorar para usar provider
  - `backend/app/schemas/agent.py` — adicionar `AgentEnvelope`, `AgentResult`, `AgentError`
  - `backend/app/core/config.py` — renomear settings `agent_engine_*` → `agent_runtime_*`
  - `backend/app/api/v1/agent_engine_router.py` — renomear para `agent_runtime_router.py`
  - `backend/app/api/v1/agents_ws_router.py` — usar provider ao inves de SDK
  - `backend/app/main.py` — atualizar import do router renomeado
  - `backend/requirements.txt` — remover `google-cloud-aiplatform`
  - `backend/tests/services/test_agent_service.py` — atualizar mocks e assertions
  - `backend/tests/api/test_agent_engine_router.py` — renomear e atualizar
- **Frontend (NAO ALTERAR nesta story)**

### Testing Requirements

- **Provider (novo):**
  - Chamada HTTP sucesso → `AgentEnvelope` com `result`
  - Timeout → excecao tipada (marcada como transiente)
  - HTTP 5xx → excecao transiente
  - HTTP 4xx → excecao nao-transiente (nao entra em retry)
  - Streaming → gera chunks iteraveis
  - Todos os testes com `httpx` mockado (nao fazer chamada real)

- **Service (refatorar testes existentes):**
  - Invoke sucesso → provider chamado, resultado normalizado em envelope
  - Invoke com timeout → retry executado ate limit, breaker registra falha
  - Circuit breaker abre → chamadas bloqueadas com 503
  - Circuit breaker fecha → apos cooldown + sucesso
  - Agente inativo → erro 400 SEM retry, SEM afetar breaker
  - Agente nao encontrado → erro 404
  - Session CRUD → delegado ao provider

- **Router (renomear + atualizar):**
  - `POST /api/v1/agents/{id}/invoke` retorna envelope canonico
  - Indisponibilidade retorna `503` com `AGENT_RUNTIME_UNAVAILABLE`
  - Contrato `{data, meta}` / `{error, meta}` preservado
  - RBAC: apenas role `trader` acessa endpoints de execucao

- **Regressao:**
  - `GET /api/v1/agents` (discovery) sem quebra
  - `GET /api/v1/admin/agents` (admin CRUD) sem quebra
  - Health check endpoint sem quebra

### Previous Story Intelligence

**Story 5.2 (review — implementada nesta sessao):**
- CRUD admin agora inclui `runtime_endpoint`, `interaction_mode`, `transport_mode`, `result_mode`, `renderer_key`, `supports_session`, `input_schema` — esses campos sao lidos pelo `agent_service` para configurar a chamada ao provider.
- Validacoes cruzadas ja garantem consistencia (action+session=erro, action+stream=erro).
- Retrocompatibilidade `engine_endpoint` → `runtime_endpoint` na leitura ja implementada no `_to_payload`.
- API client frontend converte automaticamente snake_case/camelCase.

**Story 5.1 (review):**
- `AgentRegistryService` tem `_sanitize_config()` que filtra chaves sensiveis — o provider NAO deve expor config completa ao runtime.
- Frontend usa `apiRequest()` para chamadas REST. WebSocket usa `websocket-client.ts`.

**Codigo atual de `agent_service.py` (1087 linhas) — o que reutilizar vs remover:**
- **REUTILIZAR:** circuit breaker (`_is_circuit_open`, `_record_success`, `_record_failure_and_maybe_open`), retry com backoff (`_invoke_with_retry`), validacao de agente ativo (`_is_active`), contexto de usuario (`_load_user_profile`, `_merge_state`, `_compose_input_with_state`), logging estruturado.
- **REMOVER:** `_call_agent_engine`, `_stream_query_adk`, `_parse_endpoint_parts`, imports de `google.cloud.aiplatform`, `google.genai`, `vertexai`. Toda logica especifica do SDK Vertex AI.
- **REFATORAR:** `invoke_agent` e session CRUD para usar `provider.invoke()` e `provider.session_*()`.
- **ATENÇÃO:** `generate_session_title` usa `google.genai` (Gemini 2.0 Flash) para gerar titulos. Essa funcionalidade pode ser mantida como chamada direta ao Gemini API (separada do provider de agentes) OU simplificada para logica local. Decisao do dev.

**Testes existentes:**
- `test_agent_service.py` e `test_agent_engine_router.py` usam mocks do Agent Engine SDK. Precisam ser atualizados para mockar o provider ao inves do SDK.
- Pattern de fakes/fixtures ja consolidado no projeto.

### Git Intelligence Summary

Commits recentes relevantes:
- `c483259` feat(admin): add runtime metadata fields to agent registry CRUD (story 5.2)
- `62f4ae4` fix(auth): enforce onboarding redirect when role claim is missing
- `b4425ae` fix(backend): resolve ruff violations in agents and education services
- `b5a4d29` fix(frontend): resolve lint blockers in agents chat and websocket
- `f2c1b5f` feat(agents): make /agents a chat workspace with left agent list
- `1506cb2` feat(agents): migrate sessions to Agent Engine SDK and align table with design system
- `d12e2f6` feat(agents): redesign agent chat page with async engine, markdown and charts

Insights:
- Dominio de agentes tem muita atividade recente. Varios commits de SDK → importante migrar com cuidado.
- O commit `1506cb2` migrou sessoes PARA Agent Engine SDK — agora estamos migrando DE volta para HTTP.
- Frontend ja esta estavel com WebSocket e chat — nao alterar nesta story.

### Security / Compliance Notes

- NAO logar prompt completo, tokens, credenciais ou payloads sensiveis.
- `runtime_endpoint` pode conter URLs internas — NAO expor ao frontend (ja protegido pelo `_sanitize_config`).
- Sanitizar erro do runtime antes de devolver ao cliente (sem stack trace interno).
- Validar agente ativo antes de invocar — agente inativo deve falhar com erro funcional.
- Manter rastreabilidade via `request_id` e `agent_id` para auditoria (base para Story 5.4).
- `httpx` chamadas ao runtime devem usar timeout explicito (nunca indefinido).
- NAO confiar em dados vindos do runtime — validar/sanitizar resposta antes de repassar ao frontend.

### Project Context Reference

- Contexto derivado de `epics.md`, `architecture.md`, `prd.md`, `sprint-change-proposal-2026-03-08.md`, stories 5.1 e 5.2, e codigo existente do backend.
- Correct-course aprovado: migrar de `Agent Engine/WebSocket-first` para `runtime abstraction` com `CloudRunAgentProvider`.
- Contrato canonico definido na sprint-change-proposal (secao 3).

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.3-Agent-Runtime-Provider-via-Cloud-Run]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-Runtime-Abstraction]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-08.md#Story-5.3]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-08.md#Contrato-canonico]
- [Source: _bmad-output/planning-artifacts/architecture.md#Service-Boundaries-Backend]
- [Source: _bmad-output/planning-artifacts/architecture.md#API-Communication-Patterns]
- [Source: _bmad-output/implementation-artifacts/5-2-admin-crud-registry-de-agentes.md]
- [Source: backend/app/services/agent_service.py]
- [Source: backend/app/services/agent_provider.py] (a criar)
- [Source: backend/app/api/v1/agent_engine_router.py]
- [Source: backend/app/api/v1/agents_ws_router.py]
- [Source: backend/app/schemas/agent.py]
- [Source: backend/app/core/config.py]
- [Source: backend/app/core/exceptions.py]
- [Source: backend/app/core/response.py]
- [Source: backend/requirements.txt]

## Story Completion Status

- Story status definido para `review`.
- Implementacao completa: 155 testes passando, ruff limpo, zero regressoes.
- Migracao de Agent Engine SDK para runtime abstraction via CloudRunAgentProvider concluida.

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story alvo definida por solicitacao do usuario: `5.3`.
- Contexto analisado: sprint status, epics (correct-course), architecture, sprint-change-proposal, stories 5.1 e 5.2, codigo completo de agent_service.py (1087 linhas), agent_engine_router.py, agents_ws_router.py, agent_provider.py, schemas, config, deps, requirements.txt, frontend agent components.
- Story 5.3 original (status `in-progress`) referenciava Agent Engine SDK e google-cloud-aiplatform — completamente desatualizada.
- Story recriada com provider abstraction, envelope canonico, e migracao de dependencias conforme correct-course.

### Completion Notes List

- Story 5.3 recriada com escopo de refatoracao: SDK wrapper → provider abstraction.
- Envelope canonico `AgentEnvelope` definido com suporte a conversation e action.
- Provider `CloudRunAgentProvider` usa httpx para chamadas HTTP ao runtime.
- Circuit breaker, retry e timeout reutilizados do agent_service existente.
- Session CRUD migra de SDK para proxy HTTP via provider.
- Dependencia `google-cloud-aiplatform` a ser removida.
- Config settings migrados de `agent_engine_*` para `agent_runtime_*`.
- Frontend nao e alterado nesta story — mesmos endpoints HTTP mantidos.

### File List

- backend/app/services/agent_provider.py (criado — Protocol + CloudRunAgentProvider)
- backend/app/services/agent_service.py (refatorado — ~400 linhas, removido SDK)
- backend/app/schemas/agent.py (expandido — AgentEnvelope, AgentResult, AgentError)
- backend/app/core/config.py (migrado — agent_engine_* → agent_runtime_*)
- backend/app/api/v1/agent_runtime_router.py (renomeado de agent_engine_router.py)
- backend/app/api/v1/agent_engine_router.py (removido)
- backend/app/main.py (atualizado import)
- backend/requirements.txt (removido google-cloud-aiplatform)
- backend/tests/services/test_agent_provider.py (criado — 10 testes)
- backend/tests/services/test_agent_service.py (reescrito — 17 testes com _FakeProvider)
- backend/tests/services/test_agent_session_service.py (atualizado — runtime_endpoint)
- backend/tests/api/test_agent_runtime_router.py (renomeado + atualizado — 10 testes)
- _bmad-output/implementation-artifacts/5-3-infraestrutura-agent-engine.md

## Change Log

- 2026-03-07: Story 5.3 original criada com Agent Engine SDK e google-cloud-aiplatform.
- 2026-03-08: Story recriada com correct-course — provider abstraction, CloudRunAgentProvider via HTTP, envelope canonico, remocao do SDK.
