# Story 5.4: Audit Logs e Feedback por Fluxo de Agente

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want registrar execucoes dos agentes em logs imutaveis e coletar feedback dos traders,
so that haja auditoria completa e melhoria continua em cada pagina de agente.

## Acceptance Criteria

1. **Given** um fluxo de agente executado
   **When** o resultado e gerado
   **Then** log e criado na colecao `audit_logs/{logId}` com: userId, agentSlug, inputData resumido, outputData resumido, status, timestamp e requestId
   **And** documento e append-only (NUNCA update ou delete)
   **And** apenas backend (Admin SDK) escreve na colecao

2. **Given** um trader visualizando o resultado de um agente
   **When** o trader submete feedback
   **Then** feedback (rating, comentario) e salvo na colecao `recommendations/{recId}` campo `feedback`
   **And** API REST de feedback do agente processa o envio

## Tasks / Subtasks

- [x] Refatorar o schema logado para orientacao por `agentSlug` e fluxo (AC: 1)
  - [x] Revisar `backend/app/services/audit_service.py`
  - [x] Garantir campos minimos: `agentSlug`, `requestId`, `status`, `timestamp`
  - [x] Definir estrategia de resumo/truncamento para `inputData` e `outputData`

- [x] Adaptar pontos de integracao de auditoria nos flows novos (AC: 1)
  - [x] Cada flow deve chamar `audit_service` no resultado final
  - [x] Erros operacionais tambem devem ser logados com status apropriado
  - [x] Evitar payload bruto gigante ou campos sensiveis nos logs

- [x] Manter feedback por agente/pagina (AC: 2)
  - [x] Revisar endpoint de feedback do dominio de agentes
  - [x] Garantir associacao por `agentSlug` ou identificador equivalente do modulo
  - [x] Definir quando um resultado aceita feedback e quando nao aceita

- [x] Compatibilizar observabilidade admin (AC: 1, 2)
  - [x] Garantir que a futura leitura admin de `audit_logs` funcione com o novo schema
  - [x] Alinhar filtros com `agent_slug`, `status`, `request_id`, periodo

- [x] Testes automatizados (AC: 1, 2)
  - [x] Log de execucao bem-sucedida
  - [x] Log de execucao falha
  - [x] Sanitizacao/truncamento de payload
  - [x] Submissao de feedback

## Dev Notes

### Story Foundation

- A auditoria agora precisa refletir `flows por agente`, nao conversas genericas.
- O feedback continua existindo, mas anexado ao resultado de uma pagina/processo de agente.
- Esta story sustenta `5.6` (observabilidade admin) no novo modelo.

### Technical Requirements

- `audit_logs` devem ser estaveis e enxutos o bastante para leitura administrativa.
- `inputData` e `outputData` precisam de sanitizacao/truncamento.
- Se um flow tiver varias etapas, o log final precisa deixar claro o status final do processo.
- `agentSlug` e o identificador funcional principal no novo modelo.

### Architecture Compliance

- Apenas backend escreve em `audit_logs`.
- Manter append-only.
- Nao expor segredos, URLs internas ou payload bruto sensivel.
- Reusar `audit_service` e evitar um segundo mecanismo paralelo de logging.

### Library / Framework Requirements

- FastAPI + Firebase Admin SDK.
- Reusar a estrutura atual de `audit_service`, `recommendations` e admin audit logs.

### File Structure Requirements

- Backend:
  - `backend/app/services/audit_service.py`
  - `backend/app/services/agent_service.py` ou flows dedicados
  - `backend/app/api/v1/agents_router.py`
- Dependentes:
  - `backend/app/services/admin_audit_logs_service.py`
  - `backend/app/api/v1/admin_audit_logs_router.py`

### Testing Requirements

- Cobrir escrita append-only
- Cobrir schema minimo esperado no log
- Cobrir truncamento/sanitizacao
- Cobrir feedback vinculado ao agente correto

### Previous Story Intelligence

- A story 5.6 ja existe e le `audit_logs` no admin.
- Se esta story mudar o schema de logs, 5.6 precisa continuar funcional.
- O ajuste aqui deve ser evolutivo e nao quebrar o painel admin existente.

### Git Intelligence Summary

Commits recentes relevantes:
- `5a28ac5` feat(agents): rewrite agent provider to ADK protocol and add runtime metadata
- `b6b1a18` feat(admin): add runtime metadata fields to agent registry CRUD

Insight acionavel:
- A observabilidade admin ja existe; esta story deve preservar esse investimento enquanto troca o significado do dominio.

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `architecture.md`, `audit_service.py` e story existente 5.6.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.4-Audit-Logs-e-Feedback-por-Fluxo-de-Agente]
- [Source: _bmad-output/planning-artifacts/architecture.md#Cross-Cutting-Concerns-Identified]
- [Source: backend/app/services/audit_service.py]
- [Source: _bmad-output/implementation-artifacts/5-6-observabilidade-e-visualizacao-de-audit-logs.md]

## Story Completion Status

- Story status definido para `review`.
- Nota de conclusao: Auditoria reorientada para `agentSlug` e flows, com truncamento/sanitizacao, logging de sucesso e erro, e compatibilidade admin preservada.

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story regenerada com dependencia explicita da 5.6 ja existente.
- Testes de `test_agent_flow_service.py` corrigidos para injetar `_FakeAuditService` (evitar Firebase no CI).

### Completion Notes List

- `audit_service.py`: adicionadas funcoes `_truncate_str` e `_sanitize_and_truncate` com limite de 500 chars.
- `audit_service.py`: novo metodo `log_flow_execution()` grava em `audit_logs` com campos `agentSlug`, `inputData`, `outputData`, `status`, `durationMs`, `errorDetail`, `requestId`, `timestamp`.
- `agent_flow_service.py`: aceita `audit_service` por DI, chama `_log_execution()` em sucesso e erro (wrapper never-raises).
- `admin_audit_logs_service.py`: `_map_log()` inclui `agent_slug`, `output_data`, `duration_ms`, `error_detail`. `list_logs()` aceita e filtra por `agent_slug`.
- `admin_audit_logs_router.py`: query param `agent_slug` adicionado e repassado ao service.
- Feedback existente (`submit_feedback`, `record_recommendation`) mantido inalterado — ja funcional por `agentId`.
- 169 testes passando (8 novos), zero regressoes.

### File List

- backend/app/services/audit_service.py (modificado — log_flow_execution, truncamento)
- backend/app/services/agent_flow_service.py (modificado — integracao com audit_service)
- backend/app/services/admin_audit_logs_service.py (modificado — agent_slug, novos campos)
- backend/app/api/v1/admin_audit_logs_router.py (modificado — query param agent_slug)
- backend/tests/services/test_audit_service.py (modificado — 3 testes novos)
- backend/tests/services/test_admin_audit_logs_service.py (modificado — 2 testes novos)
- backend/tests/api/test_admin_audit_logs_router.py (modificado — 1 teste novo)
- backend/tests/services/test_agent_flow_service.py (modificado — fix: injecao de FakeAuditService)
- _bmad-output/implementation-artifacts/5-4-audit-logs-e-feedback-por-fluxo-de-agente.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
