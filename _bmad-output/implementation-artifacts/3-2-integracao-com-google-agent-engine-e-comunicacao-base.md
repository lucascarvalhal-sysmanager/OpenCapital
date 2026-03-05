# Story 3.2: Integracao com Google Agent Engine e Comunicacao Base

Status: review

## Story

As a plataforma,
I want uma camada de comunicacao robusta com o Google Agent Engine,
so that todos os agentes possam ser invocados de forma confiavel com tratamento de falhas.

## Acceptance Criteria (BDD)

1. **Given** o backend precisa invocar um agente no Agent Engine **When** uma requisicao e feita ao servico de agentes **Then** o `agent_service.py` (nesta implementacao: `agent_engine_service.py`) se comunica com o Agent Engine.
2. **And** circuit breaker esta implementado - apos falhas consecutivas, circuito abre e retorna degradacao graciosa.
3. **And** timeout handling esta configurado por agente.
4. **And** retry automatico com backoff exponencial para falhas transientes.
5. **And** cada invocacao e logada com agente, input, output, latencia e status.
6. **And** agente indisponivel retorna mensagem amigavel sem quebrar a plataforma.
7. **And** o servico suporta chamadas concorrentes para diferentes agentes.

## Tasks / Subtasks

- [x] Task 1: Camada de comunicacao com Agent Engine (AC: 1, 3, 4, 7)
  - [x] 1.1 Criar `agent_engine_service.py` dedicado para invocacao externa.
  - [x] 1.2 Implementar timeout por perfil de agente.
  - [x] 1.3 Implementar retry com backoff exponencial (tenacity).
  - [x] 1.4 Suportar URL real de consulta do Reasoning Engine (`:query`).

- [x] Task 2: Resiliencia e degradacao graciosa (AC: 2, 6)
  - [x] 2.1 Implementar circuit breaker simples (falhas consecutivas).
  - [x] 2.2 Retornar status `degraded` com mensagem amigavel quando indisponivel.
  - [x] 2.3 Evitar excecao nao tratada para o consumidor da API.

- [x] Task 3: Endpoint de invocacao base (AC: 1, 6, 7)
  - [x] 3.1 Expor `POST /api/v1/agents/invoke` para role trader.
  - [x] 3.2 Definir contrato de entrada `agentName` + `inputData`.
  - [x] 3.3 Retornar wrapper padrao `{data,error,meta}` com `status` (`success|degraded`).

- [x] Task 4: Seguranca e autenticacao de chamada externa (AC: 1)
  - [x] 4.1 Persistir endpoint de invocacao por agente no banco (`agents.engine_query_url`).
  - [x] 4.2 Ajustar invoke para carregar endpoint a partir do cadastro do agente.
  - [x] 4.3 Adicionar fallback para token do metadata server em ambiente GCP (quando endpoint for `googleapis.com`).

- [x] Task 5: Testes focados da story (AC: 1-7)
  - [x] 5.1 Testar endpoint de invoke com resposta de sucesso.
  - [x] 5.2 Testar resposta degradada quando Agent Engine indisponivel.
  - [x] 5.3 Validar contrato de resposta e estabilidade do endpoint.

## Dev Notes

- O endpoint de invocacao passou a ser definido por agente via banco de dados.
- Integramos resiliencia sem acoplar ainda as regras de cada agente especifico (fica para stories 3.3+).
- Mantivemos padrao de observabilidade com logs estruturados (`agent_invoke_success` / `agent_invoke_failed` / `agent_invoke_circuit_open`).

## References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 3.2: Integração com Google Agent Engine e Comunicação Base]
- [Source: _bmad-output/planning-artifacts/architecture.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- `cd backend && DATABASE_URL=sqlite:///./test.db pytest -q tests/test_agent_engine_invoke.py tests/test_agents_registry.py` (4 passed)
- `cd backend && python -m py_compile app/services/agent_engine_service.py app/api/v1/auth_router.py tests/test_agent_engine_invoke.py` (ok)

### Completion Notes List

- Criado `agent_engine_service.py` com retry (tenacity), timeout por agente, circuit breaker e logging estruturado.
- Adicionado campo `engine_query_url` no cadastro de agentes e uso desse valor no invoke.
- Implementada tentativa de obter token do metadata server GCP quando URL aponta para `googleapis.com`.
- Adicionado endpoint `POST /api/v1/agents/invoke` com retorno `success/degraded`.
- Testes focados cobrindo sucesso, indisponibilidade e agente sem endpoint configurado adicionados.

### File List

- _bmad-output/implementation-artifacts/3-2-integracao-com-google-agent-engine-e-comunicacao-base.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/core/config.py (modified)
- backend/alembic/versions/20260304_193000_add_engine_query_url_to_agents.py (new)
- backend/app/services/agent_engine_service.py (new)
- backend/app/api/v1/auth_router.py (modified)
- backend/tests/test_agent_engine_invoke.py (new)

## Change Log

- 2026-03-04: Implementacao da story 3.2 concluida e status alterado para `review`.
