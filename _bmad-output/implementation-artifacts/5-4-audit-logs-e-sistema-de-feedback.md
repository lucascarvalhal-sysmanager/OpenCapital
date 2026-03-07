# Story 5.4: Audit Logs e Sistema de Feedback

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want registrar todas as recomendacoes dos agentes em logs imutaveis e coletar feedback dos traders,
so that haja auditoria completa e melhoria continua dos agentes.

## Acceptance Criteria

1. **Given** uma recomendacao de agente processada
   **When** o resultado e gerado
   **Then** log e criado na colecao `audit_logs/{logId}` com: `userId`, `agentId`, `action`, `inputData`, `decision`, `justification`, `result`, `timestamp`, `requestId`
   **And** documento e append-only (NUNCA update ou delete)
   **And** apenas backend (Admin SDK) escreve na colecao
   **And** `audit_service` e chamado por qualquer service que gere recomendacoes
2. **Given** um trader visualizando uma recomendacao
   **When** o trader submete feedback
   **Then** feedback (`rating`, `comentario`) e salvo na colecao `recommendations/{recId}` campo `feedback`
   **And** API REST `POST /api/v1/agents/{id}/feedback` processa o feedback
   **And** infraestrutura pronta para quando agentes estiverem operacionais

## Tasks / Subtasks

- [ ] Backend: criar camada de auditoria imutavel para recomendacoes (AC: 1)
- [ ] Criar `backend/app/services/audit_service.py` com metodo `log_recommendation(...)`
- [ ] Persistir em `audit_logs` com `timestamp` server-side e `request_id`
- [ ] Garantir contrato append-only no service (sem metodo de update/delete)
- [ ] Encapsular serializacao segura de payloads (`inputData`, `decision`, `result`)

- [ ] Backend: integrar auditoria ao fluxo de invocacao de agente (AC: 1)
- [ ] Atualizar `backend/app/services/agent_service.py` para chamar `audit_service` ao final de invocacoes bem-sucedidas
- [ ] Em falha de invocacao, registrar evento minimo de erro auditavel sem quebrar resposta principal
- [ ] Preservar isolamento por agente (NFR22) e nao impactar circuit breaker/retry ja existentes

- [ ] Backend: implementar endpoint de feedback (AC: 2)
- [ ] Criar `AgentFeedbackPayload` em `backend/app/schemas/agent.py` com `rating` e `comment`
- [ ] Criar endpoint `POST /api/v1/agents/{id}/feedback` em `backend/app/api/v1/agent_engine_router.py` (ou novo router de feedback se preferir separacao)
- [ ] Proteger endpoint com `require_role("trader")`
- [ ] Persistir feedback em `recommendations/{recId}` no campo `feedback` com `submitted_at` e `user_id`
- [ ] Validar ownership da recomendacao (usuario so pode enviar feedback do proprio contexto)

- [ ] Backend: observabilidade, seguranca e contrato de resposta (AC: 1, 2)
- [ ] Log estruturado com `request_id`, `agent_id`, `recommendation_id`, `status`
- [ ] Retornar wrapper padrao `{data, meta}` e `{error, meta}`
- [ ] Nao expor stack traces ou dados sensiveis ao cliente
- [ ] Revisar mensagens de erro para `400/401/403/404/422`

- [ ] Firestore e regras: reforcar trilha de auditoria (AC: 1)
- [ ] Atualizar `firebase/firestore.rules` para bloquear update/delete em `audit_logs`
- [ ] Manter escrita backend-only (Admin SDK), sem write direto do frontend
- [ ] Revisar indices em `firebase/firestore.indexes.json` para consultas por `userId+timestamp` e `agentId+timestamp` se necessario

- [ ] Frontend: enviar feedback em UX de agente (AC: 2)
- [ ] Evoluir `frontend/src/components/agents/AgentPage.tsx` com UI de feedback (rating + comentario)
- [ ] Atualizar `frontend/src/app/(auth)/agents/[id]/page.tsx` para chamar `POST /api/v1/agents/{id}/feedback`
- [ ] Exibir estados `enviando/sucesso/erro` e evitar envio duplicado
- [ ] Manter experiencia atual de fallback `503` sem regressao

- [ ] Testes automatizados (AC: 1, 2)
- [ ] Criar `backend/tests/services/test_audit_service.py` (append-only, payload, erro)
- [ ] Expandir `backend/tests/services/test_agent_service.py` para validar chamada ao `audit_service`
- [ ] Expandir `backend/tests/api/test_agent_engine_router.py` com casos de `POST /feedback`
- [ ] Atualizar `frontend/src/components/agents/AgentPage.test.tsx` com fluxo de envio de feedback
- [ ] Testar regressao: `POST /api/v1/agents/{id}/invoke` continua com comportamento da story 5.3

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Sequencia do epic:
- 5.1 entregou listagem e pagina de detalhe para trader.
- 5.2 entregou CRUD admin de `agent_configs`.
- 5.3 entregou invocacao via Agent Engine com retry/circuit breaker/fallback 503.
- 5.4 adiciona rastreabilidade completa (auditoria) e feedback do trader sem quebrar a base de 5.3.
- Dependencias para frente:
- 5.5 (WebSocket) deve consumir os mesmos ids/contratos de recomendacao e eventos auditados.

### Technical Requirements

- Colecoes de dados envolvidas:
- `audit_logs/{logId}`: trilha imutavel de recomendacoes.
- `recommendations/{recId}`: entidade de recomendacao com subcampo `feedback`.
- Campos minimos de auditoria por recomendacao:
- `userId`, `agentId`, `action`, `inputData`, `decision`, `justification`, `result`, `timestamp`, `requestId`.
- Campos minimos de feedback:
- `feedback.rating`, `feedback.comment`, `feedback.submitted_at`, `feedback.user_id`.
- Contratos de erro recomendados:
- `RECOMMENDATION_NOT_FOUND` (404)
- `RECOMMENDATION_FEEDBACK_FORBIDDEN` (403)
- `RECOMMENDATION_FEEDBACK_INVALID` (422)

### Architecture Compliance

- Boundaries obrigatorios:
- Router em `backend/app/api/v1`.
- Service em `backend/app/services`.
- Schemas em `backend/app/schemas`.
- Excecoes via `AppException`.
- Respostas via `success_response/error_response`.
- Regras arquiteturais explicitadas nos artefatos:
- `audit_logs` e append-only; nunca update/delete.
- Apenas backend escreve em trilhas criticas (Admin SDK).
- Frontend nao escreve direto no Firestore; usa API REST.
- RBAC em todos endpoints com `require_role`.

### Library / Framework Requirements

- Baseline atual no repositorio:
- `fastapi==0.135.0`
- `firebase-admin==7.1.0`
- `google-cloud-aiplatform==1.137.0`
- `tenacity==9.1.4`
- Diretrizes para esta story:
- Nao fazer upgrade amplo de dependencias.
- Reusar stack e padroes introduzidos em 5.3.
- Para timestamps de auditoria, usar server timestamp (Firestore) para consistencia.

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/services/audit_service.py` (novo)
- `backend/app/services/agent_service.py` (integrar escrita de audit log)
- `backend/app/schemas/agent.py` (novo schema de feedback)
- `backend/app/api/v1/agent_engine_router.py` (novo endpoint feedback)
- `backend/tests/services/test_audit_service.py` (novo)
- `backend/tests/services/test_agent_service.py` (alterado)
- `backend/tests/api/test_agent_engine_router.py` (alterado)
- `firebase/firestore.rules` (ajuste append-only de `audit_logs`)
- `firebase/firestore.indexes.json` (se necessario para queries)

- Frontend (alterados esperados):
- `frontend/src/components/agents/AgentPage.tsx` (UI de feedback)
- `frontend/src/app/(auth)/agents/[id]/page.tsx` (chamada de feedback)
- `frontend/src/components/agents/AgentPage.test.tsx` (casos de sucesso/erro)
- `frontend/src/lib/api-client.ts` (reuso, sem quebra de contrato)

### Testing Requirements

- Backend service:
- `audit_service` cria documento com schema esperado e `timestamp` server-side.
- Nao existe caminho de update/delete de `audit_logs` no service.
- `agent_service` continua retornando `503` em indisponibilidade e registra auditoria de sucesso/erro de forma controlada.

- Backend API:
- `POST /api/v1/agents/{id}/feedback` exige autenticacao e role `trader`.
- Validar payload (`rating` limite definido, comentario opcional com max length).
- Responder com wrapper padrao e codigos corretos.

- Frontend:
- Fluxo de feedback envia payload correto ao backend.
- Estados visuais de envio/sucesso/erro cobertos.
- Fallback de indisponibilidade de engine (story 5.3) permanece funcional.

### Previous Story Intelligence

Aprendizados reutilizaveis da story 5.3:
- A rota `POST /api/v1/agents/{id}/invoke` e `agent_service` ja estao estabilizados com retry e circuit breaker.
- `AgentPage` ja trata indisponibilidade com UX de retry; feedback deve ser adicional, sem substituir este fluxo.
- `api-client` ja padroniza token + parse de `{data, meta}` e `ApiError`.
- Padrao de testes backend/frontend para dominio de agentes ja existe e deve ser reaproveitado para minimizar regressao.

Aplicacao pratica para 5.4:
- Introduzir `audit_service` como dependencia interna sem acoplar a detalhes de UI.
- Evitar escrita de auditoria no frontend em qualquer hipotese.
- Preservar responsividade da tela de agente (feedback nao pode bloquear consulta/detalhes).

### Git Intelligence Summary

Commits recentes relevantes:
- `b882dbb` feat(agent-engine): implement story 5.3 invoke infra and fallback UI
- `2ac7cef` feat(admin): implement agents registry CRUD and story 5-2
- `025fef4` feat(agents): implement trader registry pages and fix auth redirects

Insights acionaveis:
- O modulo de agentes evoluiu incrementalmente com boa separacao service/router/testes.
- `backend/app/main.py`, `schemas/agent.py` e testes de agentes sao hotspots de mudanca; reduzir diffs e manter padrao existente.
- O frontend de agentes ja possui contratos de erro e estados basicos, facilitando acoplamento do formulario de feedback.

### Latest Tech Information

Pesquisa tecnica usada para esta story (fontes oficiais):
- Firestore Security Rules suportam modelagem de create-only por colecao (base para append-only em `audit_logs`).
- Firestore recomenda uso de server timestamp para trilhas temporais consistentes.
- FastAPI documenta uso de `status_code` explicito por endpoint e validacao via Pydantic em payloads de entrada.
- Tenacity 9.1.4 e `google-cloud-aiplatform` 1.137.0 estao alinhados com baseline do repositorio (ja aplicados em 5.3).

Diretriz:
- Nao alterar baseline desta stack; apenas expandir para auditoria/feedback com os mesmos contratos e conventions.

### Security / Compliance Notes

- Logs de auditoria devem excluir segredos e PII desnecessaria.
- `inputData` e `result` devem ser sanitizados antes de persistencia/log.
- Nenhum endpoint novo pode pular verificacao de RBAC.
- Operacoes de feedback devem validar ownership para evitar contaminacao cruzada entre usuarios.
- Manter alinhamento com NFR11 (logs imutaveis) e NFR15 (isolamento por usuario).

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `prd.md`, `architecture.md`, story 5.3 e codigo atual do repositorio.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-5-Registry-de-Agentes-de-IA--Infraestrutura]
- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.4-Audit-Logs-e-Sistema-de-Feedback]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#Cross-Cutting-Concerns-Identified]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#Enforcement-Guidelines]
- [Source: backend/app/services/agent_service.py]
- [Source: backend/app/api/v1/agent_engine_router.py]
- [Source: backend/app/schemas/agent.py]
- [Source: frontend/src/components/agents/AgentPage.tsx]
- [Source: frontend/src/app/(auth)/agents/[id]/page.tsx]
- [Source: frontend/src/lib/api-client.ts]
- [Source: https://firebase.google.com/docs/firestore/security/rules-conditions]
- [Source: https://firebase.google.com/docs/firestore/manage-data/add-data#server_timestamp]
- [Source: https://fastapi.tiangolo.com/tutorial/path-operation-configuration/]
- [Source: https://pypi.org/project/tenacity/]
- [Source: https://pypi.org/project/google-cloud-aiplatform/]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story selecionada via sprint status: `5-4-audit-logs-e-sistema-de-feedback`.
- Contexto carregado de epics, prd, architecture, story anterior (5.3), codigo atual e commits recentes.
- Regras de arquitetura de append-only/RBAC/API wrapper aplicadas como guardrails centrais.

### Completion Notes List

- Documento inclui requisitos funcionais, guardrails arquiteturais e tarefas acionaveis para backend, frontend, regras Firestore e testes.
- Continuidade com a story 5.3 preservada para evitar regressao em invocacao e fallback.
- Story preparada para implementacao direta via `dev-story`.

### File List

- _bmad-output/implementation-artifacts/5-4-audit-logs-e-sistema-de-feedback.md

## Change Log

- 2026-03-07: Story 5.4 criada com contexto completo de implementacao e status `ready-for-dev`.
