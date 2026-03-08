# Story 5.5: WebSocket para Paginas de Agentes

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want receber dados em tempo real nas paginas de interacao com agentes,
so that eu veja respostas e atualizacoes instantaneamente.

## Acceptance Criteria

1. **Given** um trader autenticado na pagina de um agente
   **When** a pagina carrega
   **Then** conexao WebSocket e estabelecida em `ws://api/v1/agents/{id}/stream`
   **And** handshake inclui Firebase ID token para autenticacao
   **And** mensagens seguem formato JSON: `{type, payload}` (`agent_thinking`, `agent_response`, `agent_error`)
2. **Given** uma conexao WebSocket ativa
   **When** o agente processa uma solicitacao
   **Then** mensagens de progresso sao enviadas em real-time (latencia < 500ms - NFR4)
   **And** indicador de progresso visual e exibido durante processamento (NFR7)
3. **Given** a conexao WebSocket perdida
   **When** o frontend detecta desconexao
   **Then** reconexao automatica com backoff e tentada
   **And** estado da UI reflete a desconexao temporaria
   **And** componentes: `AgentChat`, `useWebSocket` hook

## Tasks / Subtasks

- [ ] Backend: criar endpoint WebSocket autenticado para stream de agente (AC: 1, 2)
- [ ] Criar `backend/app/api/v1/agents_ws_router.py` com rota `GET ws /api/v1/agents/{agent_id}/stream`
- [ ] Validar token Firebase no handshake (`Authorization: Bearer <id_token>` e fallback `?token=` para compatibilidade)
- [ ] Exigir role `trader` e subscription ativa no handshake (close code `1008` em violacao de politica)
- [ ] Registrar router WebSocket no `backend/app/main.py`

- [ ] Backend: orquestrar fluxo de mensagens de progresso e resposta (AC: 2)
- [ ] Criar metodo de stream em `backend/app/services/agent_service.py` (ou service dedicado) para emitir eventos progressivos
- [ ] Emitir ao menos: `agent_thinking` (inicio), `agent_response` (resultado), `agent_error` (falha)
- [ ] Reusar infraestrutura da story 5.3 (circuit breaker, retry, timeout por agente) sem regressao
- [ ] Reusar trilha da story 5.4 para auditoria (`audit_service`) no resultado final

- [ ] Backend: contrato, validacao e resiliencia do canal (AC: 1, 2, 3)
- [ ] Definir schema de mensagem JSON versionado (ex.: `v: 1`) e payload serializavel
- [ ] Implementar heartbeat/ping para detectar conexao zumbi
- [ ] Tratar `WebSocketDisconnect` sem erro ruidoso no log
- [ ] Garantir isolamento por agente (falha de um stream nao derruba outros)

- [ ] Frontend: criar cliente WebSocket e hook de reconexao (AC: 1, 3)
- [ ] Criar `frontend/src/lib/websocket-client.ts` com wrapper `connect/send/close`
- [ ] Criar `frontend/src/hooks/use-websocket.ts` com estado (`connecting`, `open`, `reconnecting`, `closed`, `error`)
- [ ] Implementar reconexao com exponential backoff + jitter, limite maximo e reset apos sucesso
- [ ] Enviar token Firebase no handshake sem persistir token em logs/client storage

- [ ] Frontend: evoluir pagina do agente para chat/stream em tempo real (AC: 1, 2, 3)
- [ ] Evoluir `frontend/src/components/agents/AgentPage.tsx` para exibir timeline de eventos (`agent_thinking`, `agent_response`, `agent_error`)
- [ ] Evoluir `frontend/src/app/(auth)/agents/[id]/page.tsx` para inicializar sessao e abrir stream no mount
- [ ] Criar componente `frontend/src/components/agents/AgentChat.tsx`
- [ ] Refletir estados visuais obrigatorios: processando, desconectado temporariamente, reconectando

- [ ] Seguranca e compliance (AC: 1)
- [ ] Nao aceitar conexao sem token valido/revogado (`verify_id_token(..., check_revoked=True)`)
- [ ] Aplicar RBAC no handshake e validar ownership da sessao/recomendacao durante stream
- [ ] Nao expor stack trace em `agent_error` para o frontend
- [ ] Preservar regras append-only de auditoria (story 5.4) e isolamento NFR15

- [ ] Observabilidade e operacao (AC: 2, 3)
- [ ] Log estruturado de ciclo de vida do socket: `connect`, `auth_fail`, `disconnect`, `reconnect`, `message_sent`, `message_error`
- [ ] Incluir `request_id`/`connection_id`, `agent_id`, `user_id`, `duration_ms`, `event_type`
- [ ] Medir latencia do evento de progresso para verificar NFR4 (< 500ms)
- [ ] Expor metrica simples de conexoes ativas por agente

- [ ] Testes automatizados (AC: 1, 2, 3)
- [ ] Backend: `backend/tests/api/test_agents_ws_router.py` cobrindo auth, RBAC, handshake invalido, close policy, eventos e disconnect
- [ ] Backend: expandir `backend/tests/services/test_agent_service.py` para fluxo de stream e erro transitorio
- [ ] Frontend: criar `frontend/src/hooks/use-websocket.test.ts` (reconnect/backoff/state machine)
- [ ] Frontend: expandir `frontend/src/components/agents/AgentPage.test.tsx` para estados de stream
- [ ] Regressao: garantir que `POST /api/v1/agents/{id}/invoke` e `POST /feedback` permanecem funcionais

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Dependencias diretas:
- 5.3 entregou invocacao com resiliencia (`retry`, `timeout`, `circuit breaker`) e erro `503`.
- 5.4 entregou auditoria append-only e feedback de recomendacao.
- 5.5 conecta UX real-time a essa base, sem substituir os contratos REST existentes.

### Technical Requirements

- Endpoint de stream: `ws://api/v1/agents/{id}/stream` (usar `wss://` em producao).
- Formato minimo de evento:
- `{"type":"agent_thinking","payload":{...}}`
- `{"type":"agent_response","payload":{...}}`
- `{"type":"agent_error","payload":{...}}`
- Autenticacao no handshake com Firebase ID token.
- Latencia alvo para evento de progresso: < 500ms (NFR4).
- Indicador de progresso obrigatorio na UI durante processamento (NFR7).

### Architecture Compliance

- Boundaries obrigatorios:
- Router WebSocket em `backend/app/api/v1`.
- Logica de negocio no service (`backend/app/services`).
- Regras de auth/RBAC reaproveitando `app/core/security.py` e `require_role` equivalente para WebSocket.
- Frontend com hook em `src/hooks` e client em `src/lib`.
- Nao bypassar padroes:
- Backend continua como unica camada que fala com Agent Engine.
- Frontend nao escreve em Firestore diretamente.
- Auditoria continua via `audit_service`.

### Library / Framework Requirements

- Baseline do repositorio (nao alterar amplamente):
- `fastapi==0.135.0`
- `firebase-admin==7.1.0`
- `google-cloud-aiplatform==1.137.0`
- `tenacity==9.1.4`
- Uso tecnico esperado:
- FastAPI/Starlette WebSockets nativos para endpoint de stream.
- `firebase-admin` para verificar ID token no handshake.
- Reaproveitar fluxo de invocacao existente no `AgentService`.

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/api/v1/agents_ws_router.py` (novo)
- `backend/app/main.py` (registro do router)
- `backend/app/services/agent_service.py` (stream/events + reuse invoke)
- `backend/tests/api/test_agents_ws_router.py` (novo)
- `backend/tests/services/test_agent_service.py` (alterado)

- Frontend (novos/alterados esperados):
- `frontend/src/lib/websocket-client.ts` (novo)
- `frontend/src/hooks/use-websocket.ts` (novo)
- `frontend/src/hooks/use-websocket.test.ts` (novo)
- `frontend/src/components/agents/AgentChat.tsx` (novo)
- `frontend/src/components/agents/AgentPage.tsx` (alterado)
- `frontend/src/components/agents/AgentPage.test.tsx` (alterado)
- `frontend/src/app/(auth)/agents/[id]/page.tsx` (alterado)

### Testing Requirements

- Backend:
- handshake com token valido conecta; sem token ou token invalido fecha com politica apropriada.
- role diferente de `trader` e subscription cancelada sao bloqueadas.
- eventos `agent_thinking` -> `agent_response` no fluxo de sucesso.
- erro transitorio gera `agent_error` e nao derruba processo.

- Frontend:
- estado inicial `connecting` e transicao para `open`.
- desconexao dispara reconexao com backoff.
- ao reconectar, UI volta para estado operacional.
- erros de stream exibem mensagem sem quebrar tela.

### Previous Story Intelligence

Licoes reaproveitaveis de 5.3 e 5.4:
- `AgentService` ja possui resiliencia e tratamento de indisponibilidade; stream deve aproveitar essa base para evitar logica duplicada.
- `AgentPage` e rota `[id]` ja tratam fallback de indisponibilidade e feedback; integrar stream sem regressao no fluxo existente.
- `api-client` centraliza token e erros para REST; para WebSocket criar cliente dedicado mantendo mesmo rigor de auth/erros.
- `audit_service` ja centraliza recomendacoes/feedback; manter ponto unico de auditoria.

### Git Intelligence Summary

Commits recentes relevantes:
- `2049a61` fix(agents): show retry button only when engine is unavailable
- `f2547a4` feat(admin): enrich audit logs with agent and user names
- `30cfeb5` feat(admin): add audit logs observability API and dashboard
- `a9da3bb` feat(agents): add per-user session context and onboarding state model
- `c0411f7` feat(agents): implement story 5.4 audit logs and feedback flow

Insights acionaveis:
- Dominio de agentes esta evoluindo incrementalmente e com testes; manter esse padrao.
- Estados de erro/retry ja existem na UI de agente; stream deve compor com eles, nao substituir.
- Sessao por usuario/agente ja foi introduzida, util para correlacao de stream.

### Latest Tech Information

Pesquisa tecnica oficial para reduzir risco de implementacao desatualizada:
- FastAPI documenta autenticacao/autorizacao em WebSocket via dependencias, query/cookie e tratamento explicito de desconexao (`WebSocketDisconnect`).
- Starlette/FastAPI permitem fechamento com violacao de politica (`1008`) para auth/RBAC invalido no handshake.
- Firebase Admin SDK (Python) suporta verificacao de ID token com `check_revoked=True`, alinhado ao padrao ja usado no backend.
- MDN reforca tratamento de ciclo de vida (`open/message/error/close`) no cliente WebSocket, base para reconexao robusta no hook.

Observacao de inferencia:
- A recomendacao de usar `wss://` em producao e inferida de praticas padrao de seguranca para transporte criptografado.

### Security / Compliance Notes

- Nao aceitar conexao sem token valido e nao revogado.
- Validar role/subscription antes de iniciar stream de eventos.
- Sanitizar payload de erro para nao vazar detalhes internos.
- Preservar trilha auditavel de recomendacoes e manter isolamento por usuario.

### Project Context Reference

- Arquivo `project-context.md` nao foi encontrado no workspace durante esta execucao.
- Contexto consolidado a partir de `epics.md`, `architecture.md`, `prd.md`, `ux-design-specification.md`, stories 5.3/5.4 e codigo atual.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.5-WebSocket-para-Paginas-de-Agentes]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-de-IA--Infraestrutura]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Real-time-Patterns]
- [Source: _bmad-output/implementation-artifacts/5-3-infraestrutura-agent-engine.md]
- [Source: _bmad-output/implementation-artifacts/5-4-audit-logs-e-sistema-de-feedback.md]
- [Source: backend/app/services/agent_service.py]
- [Source: backend/app/api/v1/agent_engine_router.py]
- [Source: backend/app/core/security.py]
- [Source: frontend/src/app/(auth)/agents/[id]/page.tsx]
- [Source: frontend/src/components/agents/AgentPage.tsx]
- [Source: https://fastapi.tiangolo.com/advanced/websockets/]
- [Source: https://firebase.google.com/docs/auth/admin/verify-id-tokens]
- [Source: https://developer.mozilla.org/en-US/docs/Web/API/WebSocket]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story alvo definida via input explicito do usuario: `5-5-websocket-para-paginas-de-agentes`.
- Artefatos carregados: `sprint-status.yaml`, `epics.md`, `architecture.md`, `prd.md`, `ux-design-specification.md`.
- Inteligencia adicional: stories 5.3 e 5.4, codigo atual de agentes e ultimos 5 commits.

### Completion Notes List

- Documento inclui requisitos funcionais, tarefas acionaveis, guardrails arquiteturais, seguranca, observabilidade e estrategia de testes.
- Continuidade com stack e contratos atuais preservada para reduzir regressao.
- Story preparada para execucao direta por `dev-story`.

### File List

- _bmad-output/implementation-artifacts/5-5-websocket-para-paginas-de-agentes.md

## Change Log

- 2026-03-07: Story 5.5 criada com contexto completo de implementacao e status `ready-for-dev`.
