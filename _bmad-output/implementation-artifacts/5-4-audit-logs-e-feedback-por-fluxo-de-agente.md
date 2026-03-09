# Story 5.4: Audit Logs e Feedback por Fluxo de Agente

Status: ready-for-dev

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

- [ ] Refatorar o schema logado para orientacao por `agentSlug` e fluxo (AC: 1)
  - [ ] Revisar `backend/app/services/audit_service.py`
  - [ ] Garantir campos minimos: `agentSlug`, `requestId`, `status`, `timestamp`
  - [ ] Definir estrategia de resumo/truncamento para `inputData` e `outputData`

- [ ] Adaptar pontos de integracao de auditoria nos flows novos (AC: 1)
  - [ ] Cada flow deve chamar `audit_service` no resultado final
  - [ ] Erros operacionais tambem devem ser logados com status apropriado
  - [ ] Evitar payload bruto gigante ou campos sensiveis nos logs

- [ ] Manter feedback por agente/pagina (AC: 2)
  - [ ] Revisar endpoint de feedback do dominio de agentes
  - [ ] Garantir associacao por `agentSlug` ou identificador equivalente do modulo
  - [ ] Definir quando um resultado aceita feedback e quando nao aceita

- [ ] Compatibilizar observabilidade admin (AC: 1, 2)
  - [ ] Garantir que a futura leitura admin de `audit_logs` funcione com o novo schema
  - [ ] Alinhar filtros com `agent_slug`, `status`, `request_id`, periodo

- [ ] Testes automatizados (AC: 1, 2)
  - [ ] Log de execucao bem-sucedida
  - [ ] Log de execucao falha
  - [ ] Sanitizacao/truncamento de payload
  - [ ] Submissao de feedback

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

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Story rebaselined para auditoria e feedback por fluxo de agente.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- Story regenerada com dependencia explicita da 5.6 ja existente.

### Completion Notes List

- O schema de auditoria foi reorientado para `agentSlug` e execucao por fluxo.
- A observabilidade admin precisa continuar funcionando apos essa mudanca.

### File List

- _bmad-output/implementation-artifacts/5-4-audit-logs-e-feedback-por-fluxo-de-agente.md
