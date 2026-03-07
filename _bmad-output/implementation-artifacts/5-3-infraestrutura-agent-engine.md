# Story 5.3: Infraestrutura Agent Engine

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want ter a camada de integracao com o Agent Engine pronta,
so that quando os agentes forem provisionados pelo time externo, a comunicacao funcione imediatamente.

## Acceptance Criteria

1. **Given** a camada de integracao implementada em `agent_service.py`
   **When** uma chamada ao Agent Engine e feita
   **Then** SDK Python (`google-cloud-aiplatform`) e utilizado para comunicacao
   **And** circuit breaker implementado via `tenacity` (3 retries, backoff exponencial)
   **And** timeout configuravel por agente
   **And** retry com backoff exponencial em caso de falha transitoria
   **And** logs de cada chamada registrados (`request_id`, `agent_id`, `status`, `duration`)
2. **Given** Agent Engine indisponivel
   **When** a plataforma tenta se comunicar
   **Then** circuit breaker abre apos falhas consecutivas
   **And** resposta `503` retornada ao frontend com mensagem "Agente temporariamente indisponivel"
   **And** fallback UI exibido no frontend (degradacao graciosa - NFR22)
   **And** outros agentes continuam funcionando normalmente

## Tasks / Subtasks

- [ ] Backend: implementar camada `agent_service` para integracao com Agent Engine (AC: 1, 2)
- [ ] Criar `backend/app/services/agent_service.py` com interface explicita `invoke_agent(...)`
- [ ] Integrar com `google.cloud.aiplatform` usando ADC + endpoint regional
- [ ] Resolver `engine_endpoint` por agente a partir de `agent_configs`
- [ ] Aplicar timeout por agente com fallback para timeout default do sistema

- [ ] Backend: resiliência e degradacao graciosa (AC: 1, 2)
- [ ] Implementar retry com `tenacity` (3 tentativas, backoff exponencial, apenas erros transitorios)
- [ ] Implementar estado de circuit breaker por `agent_id` (aberto/fechado + janela de cooldown)
- [ ] Quando breaker aberto, falhar rapido sem chamar Agent Engine
- [ ] Em indisponibilidade, retornar `AppException(code="AGENT_ENGINE_UNAVAILABLE", status_code=503)`

- [ ] Backend: observabilidade e auditoria (AC: 1)
- [ ] Log estruturado por chamada com `request_id`, `agent_id`, `status`, `duration_ms`, `attempt`
- [ ] Registrar falhas e sucesso sem vazar segredos no log
- [ ] Garantir compatibilidade com middleware de `request_id` existente

- [ ] Backend: expor endpoint de invocacao para uso atual/futuro (AC: 1, 2)
- [ ] Criar `backend/app/api/v1/agent_engine_router.py` com endpoint inicial `POST /api/v1/agents/{id}/invoke`
- [ ] Proteger endpoint com `require_role("trader")` (ou mais roles se definido na story de consumo)
- [ ] Manter wrapper de resposta padrao `{data, meta}` / `{error, meta}`
- [ ] Registrar router no `backend/app/main.py`

- [ ] Frontend: fallback UI para indisponibilidade do agente (AC: 2)
- [ ] Evoluir `frontend/src/components/agents/AgentPage.tsx` para estado "temporariamente indisponivel"
- [ ] Exibir mensagem clara e acao de nova tentativa
- [ ] Garantir que erro de um agente nao bloqueia navegacao/listagem de outros agentes

- [ ] Testes automatizados (AC: 1, 2)
- [ ] Backend service: sucesso, timeout, retry, breaker aberto, breaker recuperando
- [ ] Backend API: retorno `503` padronizado em indisponibilidade
- [ ] Frontend: render de fallback para erro `503` e fluxo de retry
- [ ] Regressao: `GET /api/v1/agents` e admin CRUD (`/api/v1/admin/agents`) continuam sem quebra

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Sequencia do epic:
- 5.1 entregou visualizacao trader do registry.
- 5.2 entregou CRUD admin de `agent_configs`, incluindo `engine_endpoint` e `config`.
- 5.3 conecta o registry a uma camada real de execucao remota (Agent Engine), com resiliencia e contrato de erro claro.
- Dependencias para historias seguintes:
- 5.4 (audit logs e feedback) reaproveita dados de chamada/recomendacao produzidos aqui.
- 5.5 (WebSocket) depende da infraestrutura de invocacao e estados de processamento.

### Technical Requirements

- Fonte de configuracao por agente: colecao `agent_configs/{agentId}` ja existente.
- Campos minimos exigidos para invocacao:
- `status` deve ser `active`.
- `engine_endpoint` obrigatorio e valido.
- `config` opcional, usado para timeout e parametros de execucao.
- Contrato de falha indisponivel:
- Codigo HTTP: `503`.
- Payload: `{ "error": { "code": "AGENT_ENGINE_UNAVAILABLE", "detail": "Agente temporariamente indisponivel" }, "meta": {...} }`.
- Retry/breaker:
- Retry apenas para falhas transitorias de rede/servico remoto.
- Erros de validacao local nao devem entrar em retry.
- Breaker por agente para garantir isolamento (NFR22): falha do agente A nao afeta B.

### Architecture Compliance

- Seguir boundaries existentes:
- Router em `backend/app/api/v1`.
- Service em `backend/app/services`.
- Excecoes via `AppException` (`backend/app/core/exceptions.py`).
- Wrapper de resposta via `success_response`/`error_response` (`backend/app/core/response.py`).
- RBAC via `require_role` (`backend/app/api/deps.py`).
- Regras obrigatorias da arquitetura:
- Backend escreve/loga com padrao estruturado e sem segredos.
- Frontend nao faz chamada direta a SDK de Agent Engine.
- Nao criar acoplamento com WebSocket nesta story (fica para 5.5).

### Library / Framework Requirements

- Baseline atual do repositorio (2026-03-07):
- `fastapi==0.135.0`, `pydantic==2.11.7`, `firebase-admin==7.1.0`, `uvicorn==0.35.0`.
- `google-cloud-aiplatform` e `tenacity` ainda nao estao em `backend/requirements.txt`.
- Diretriz para esta story:
- Adicionar explicitamente dependencias faltantes no backend:
- `google-cloud-aiplatform` (SDK Vertex AI).
- `tenacity` (retry/backoff e suporte ao breaker).
- Nao promover upgrades amplos da stack fora do escopo da story.

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/services/agent_service.py` (novo)
- `backend/app/api/v1/agent_engine_router.py` (novo)
- `backend/app/main.py` (registro de router)
- `backend/app/core/config.py` (novos settings para timeout/retry/breaker)
- `backend/requirements.txt` (adicao de dependencias)
- `backend/tests/services/test_agent_service.py` (novo)
- `backend/tests/api/test_agent_engine_router.py` (novo)

- Frontend (alterados esperados):
- `frontend/src/components/agents/AgentPage.tsx` (fallback de indisponibilidade)
- `frontend/src/app/(auth)/agents/[id]/page.tsx` (tratamento de erro 503 e retry)
- `frontend/src/components/agents/AgentPage.test.tsx` (cobertura de fallback)

### Testing Requirements

- Backend service:
- Chamada bem-sucedida ao Agent Engine retorna payload esperado.
- Timeout por agente e timeout default cobertos.
- Retry executa no maximo 3 tentativas em erro transitorio.
- Breaker abre apos limite de falhas consecutivas e bloqueia novas chamadas.
- Breaker fecha apos cooldown e chamada bem-sucedida.

- Backend API:
- `POST /api/v1/agents/{id}/invoke` protegido por autenticacao e role.
- Em indisponibilidade retorna `503` com `AGENT_ENGINE_UNAVAILABLE`.
- Contrato `{data, meta}` / `{error, meta}` preservado.

- Frontend:
- Erro `503` exibe mensagem "Agente temporariamente indisponivel".
- Botao de tentar novamente dispara novo request.
- Erro em um agente nao impacta navegacao para outros agentes.

### Previous Story Intelligence

Licoes reaproveitaveis de 5.1 e 5.2:
- Ja existe padrao solido de service + router + testes no backend para modulo de agentes.
- CRUD admin valida e persiste `engine_endpoint`, `status` e `config`; isso reduz incerteza de modelagem nesta story.
- UI trader atual em `AgentPage` ja possui estados de loading/erro, facilitando adicionar fallback 503 sem refatoracao grande.
- Contrato de erro e middleware global estao estaveis; manter o padrao evita regressao transversal.

Aplicacao pratica:
- Reusar padrao de fixture/fakes dos testes atuais para simular agent engine indisponivel.
- Nao duplicar logica de leitura de `agent_configs`: encapsular no novo `agent_service` consumindo service existente quando fizer sentido.

### Git Intelligence Summary

Commits recentes relevantes:
- `2ac7cef` feat(admin): implement agents registry CRUD and story 5-2
- `025fef4` feat(agents): implement trader registry pages and fix auth redirects
- `74cce9a` feat(admin): implement education CRUD and role-based routing

Insights acionaveis:
- Existe padrao consolidado de endpoints admin/trader com RBAC e wrapper de resposta.
- Alteracoes recentes em rotas e guards recomendam foco em regressao de auth/role nos testes.
- O dominio de agentes foi estruturado nas duas stories anteriores; 5.3 deve estender, nao reinventar.

### Latest Tech Information

Pesquisa oficial em 2026-03-07:
- `google-cloud-aiplatform` no PyPI: versao `1.137.0` (upload em 2026-02-11).
- `tenacity` no PyPI: versao `9.1.4` (upload em 2026-02-07).
- Tenacity documenta uso de `stop_after_attempt`, `wait_exponential`/`wait_random_exponential`, `retry_if_exception_type` e `reraise=True` para retries robustos.
- Documentacao Vertex AI destaca uso de endpoint regional e autenticacao via ADC para o cliente Python.
- Documentacao oficial do Agent Engine com ADK complementa os padroes de uso para integracao da camada de agente.

Diretriz para implementacao:
- Se pin de versao for necessario, iniciar por versoes estaveis atuais acima.
- Preservar compatibilidade com Python 3.12 do projeto.

### Security / Compliance Notes

- Nao logar prompt completo, tokens, credenciais ou payloads sensiveis em plain text.
- Sanitizar erro devolvido ao cliente (sem stack trace interno).
- Validar se agente esta ativo antes da invocacao; agente inativo deve falhar com erro funcional (nao 503).
- Manter rastreabilidade via `request_id` e `agent_id` para auditoria futura (base para Story 5.4).

### Project Context Reference

- Arquivo `project-context.md` nao foi encontrado no workspace durante esta execucao.
- Referencias usadas vieram de `epics.md`, `architecture.md`, stories 5.1/5.2 e codigo atual do repositorio.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.3-Infraestrutura-Agent-Engine]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-de-IA--Infraestrutura]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/architecture.md#Service-Boundaries-Backend]
- [Source: _bmad-output/implementation-artifacts/5-1-registry-de-agentes-visualizacao-trader.md]
- [Source: _bmad-output/implementation-artifacts/5-2-admin-crud-registry-de-agentes.md]
- [Source: backend/app/api/v1/agents_router.py]
- [Source: backend/app/services/agent_registry_service.py]
- [Source: backend/app/services/admin_agent_registry_service.py]
- [Source: backend/app/core/response.py]
- [Source: backend/app/core/exceptions.py]
- [Source: backend/app/api/deps.py]
- [Source: https://pypi.org/project/google-cloud-aiplatform/]
- [Source: https://pypi.org/project/tenacity/]
- [Source: https://tenacity.readthedocs.io/en/stable/index.html]
- [Source: https://cloud.google.com/vertex-ai/docs/samples/aiplatform-predict-sample]
- [Source: https://docs.cloud.google.com/agent-builder/agent-engine/use/adk]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story selecionada via sprint status: `5-3-infraestrutura-agent-engine`.
- Contexto carregado: `epics.md`, `architecture.md`, stories 5.1/5.2, codigo atual backend/frontend e commits recentes.
- Dependencias e padroes atuais verificados no repositório para prevenir conflitos de implementacao.

### Completion Notes List

- Contexto tecnico completo para implementar integracao com Agent Engine sem quebrar padroes existentes.
- Guardrails explicitos de resiliencia (retry + breaker), erro `503` padronizado e fallback UI.
- Estrutura de arquivos e testes proposta alinhada ao que ja foi entregue no Epic 5.

### File List

- _bmad-output/implementation-artifacts/5-3-infraestrutura-agent-engine.md

## Change Log

- 2026-03-07: Story 5.3 criada com contexto completo de implementacao e status `ready-for-dev`.
