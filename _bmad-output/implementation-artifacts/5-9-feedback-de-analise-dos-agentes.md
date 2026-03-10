# Story 5.9: Feedback de Analise dos Agentes

Status: review

## Story

As a trader autenticado,
I want avaliar a qualidade das analises dos agentes (acertou/errou, nota, comentario),
so that a plataforma possa medir a acertividade dos agentes e eu possa revisar meu historico com o resultado real de cada recomendacao.

## Acceptance Criteria

1. **Given** um trader visualizando o resultado de uma analise (resultado atual ou historico)
   **When** o resultado e do tipo `structured_json` com `renderer_key = "trade_card"`
   **Then** um componente de feedback aparece abaixo do TradeCard (inline) e dentro do modal de detalhes
   **And** o componente oferece: thumbs up/down (acertou/errou), rating 1-5 estrelas, campo de comentario opcional (max 500 chars)

2. **Given** um trader submetendo feedback sobre um resultado
   **When** o feedback e enviado
   **Then** `POST /api/v1/agents/{slug}/results/{result_id}/feedback` persiste o feedback no documento `flow_results/{resultId}` como campo aninhado `feedback`
   **And** o campo `feedback` contem: `outcome` ("hit" | "miss"), `rating` (1-5), `comment` (string), `submittedAt` (timestamp)
   **And** o endpoint retorna 200 com o feedback salvo
   **And** toast de confirmacao e exibido na UI

3. **Given** um trader que ja submeteu feedback para um resultado
   **When** visualiza o mesmo resultado novamente (inline ou historico)
   **Then** o componente de feedback mostra o feedback ja submetido (read-only)
   **And** nao permite resubmissao (botao desabilitado ou oculto)

4. **Given** um resultado no historico que possui feedback
   **When** o trader visualiza a lista de historico
   **Then** o `FlowHistoryCard` exibe um indicador visual do feedback (icone de check verde para "hit", X vermelho para "miss")

5. **Given** um usuario tentando submeter feedback para resultado de outro usuario
   **When** o backend recebe a request
   **Then** retorna 404 (resultado nao encontrado para este usuario)
   **And** nunca revela que o resultado existe para outro usuario

6. **Given** um resultado do tipo `markdown` ou sem `renderer_key`
   **When** o trader visualiza o resultado
   **Then** nenhum componente de feedback e exibido (feedback so para trade_card por enquanto)

## Tasks / Subtasks

- [x] Backend: endpoint de feedback no flow result (AC: 2, 5)
  - [x] Adicionar `POST /api/v1/agents/{slug}/results/{result_id}/feedback` em `flow_results_router.py`
  - [x] Criar schema `FlowFeedbackPayload` em `backend/app/schemas/agent.py` com `outcome`, `rating`, `comment`
  - [x] Implementar `submit_feedback()` em `FlowResultService`: valida ownership (userId), salva campo `feedback` no doc, retorna feedback salvo
  - [x] Proteger com `require_role("trader", "admin")`

- [x] Backend: retornar feedback existente na listagem (AC: 3, 4)
  - [x] Modificar `_to_response()` em `FlowResultService` para incluir campo `feedback` na resposta
  - [x] Incluir `feedback` no response do endpoint de run (se existir)

- [x] Backend: testes (AC: 2, 3, 5)
  - [x] Testar submit de feedback com sucesso
  - [x] Testar que feedback ja existente impede resubmissao (409 Conflict)
  - [x] Testar que usuario nao consegue dar feedback em resultado de outro usuario (404)
  - [x] Testar que feedback aparece na listagem de resultados

- [x] Frontend: componente de feedback (AC: 1, 3, 6)
  - [x] Criar `frontend/src/components/agents/feedback/FlowFeedbackForm.tsx`
  - [x] Implementar UI: thumbs up/down, 5 estrelas clicaveis, textarea de comentario
  - [x] Estado read-only quando `feedback` ja existe no resultado
  - [x] Chamar `POST .../feedback` via `apiRequest`
  - [x] Confirmacao inline apos submit (sem toast externo — lib nao instalada)

- [x] Frontend: integrar feedback no TradeCard e modal (AC: 1)
  - [x] Modificar `TradeCard.tsx`: renderizar `FlowFeedbackForm` abaixo do card (quando `resultId` disponivel)
  - [x] Renderizar dentro do `DialogContent` do modal de detalhes
  - [x] Passar `resultId`, `slug`, `existingFeedback` como props

- [x] Frontend: indicador de feedback no historico (AC: 4)
  - [x] Modificar `FlowHistoryCard.tsx`: exibir icone de check/X quando `item.feedback` existe
  - [x] Modificar `types.ts`: adicionar campo `feedback` em `FlowHistoryItem`

- [x] Frontend: propagar `result_id` do hook para o layout (AC: 1)
  - [x] Modificar `FlowResult` type em `use-agent-flow.ts` para incluir `result_id`
  - [x] Passar `resultId` para `FlowResultView` e para `StructuredResult`/`TradeCard`

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Paginas de Agentes & Orquestracao de Flows**
- Requisitos: FR11 (Feedback do trader sobre qualidade das recomendacoes), FR21 (Taxa de acertividade)
- Story 5.4 implementou feedback na colecao legada `recommendations` — esta story migra o conceito para `flow_results`
- Story 5.8 implementou persistencia de resultados em `flow_results` e o historico visual — esta story adiciona feedback sobre esses resultados

### Technical Requirements

- **Colecao Firestore:** Reutilizar `flow_results/{resultId}` — adicionar campo aninhado `feedback`:
  ```
  feedback: {
    outcome: "hit" | "miss",
    rating: 1-5,
    comment: string (max 500),
    submittedAt: SERVER_TIMESTAMP
  }
  ```
- **NAO criar colecao separada** — feedback e parte do resultado, manter junto
- **Validacao de ownership:** Sempre verificar que `flow_results/{resultId}.userId == user_id` do token JWT
- **Idempotencia:** Primeira submissao cria o campo, resubmissao retorna 409 Conflict (feedback ja existe)

### Architecture Compliance

- RBAC: `require_role("trader", "admin")` no endpoint de feedback
- Pydantic v2: schema `FlowFeedbackPayload` com validacao de `outcome` (Literal["hit", "miss"]), `rating` (ge=1, le=5), `comment` (max_length=500)
- Wrapper padrao `success_response()` na resposta
- Frontend consome somente via API REST
- Audit log: registrar feedback via `audit_service.log_flow_execution()` com action="flow.feedback" (reusar padrao existente)

### Library / Framework Requirements

- Backend: FastAPI + Pydantic v2 (stack existente, zero libs novas)
- Frontend: React 19 + shadcn/ui (componentes existentes: Button, Dialog, toast via sonner)
- Icones: `lucide-react` (ThumbsUp, ThumbsDown, Star, etc.)
- Sem lib externa de rating — implementar 5 estrelas com botoes simples

### File Structure Requirements

Backend (alterados):
- `backend/app/api/v1/flow_results_router.py` (adicionar POST feedback endpoint)
- `backend/app/services/flow_result_service.py` (adicionar `submit_feedback()`)
- `backend/app/schemas/agent.py` (adicionar `FlowFeedbackPayload`)
- `backend/tests/services/test_flow_result_service.py` (adicionar testes de feedback)

Frontend (novos):
- `frontend/src/components/agents/feedback/FlowFeedbackForm.tsx` (novo)

Frontend (alterados):
- `frontend/src/hooks/use-agent-flow.ts` (adicionar `result_id` ao FlowResult type)
- `frontend/src/components/agents/renderers/TradeCard.tsx` (renderizar feedback)
- `frontend/src/components/agents/renderers/index.tsx` (propagar `resultId` e `slug`)
- `frontend/src/components/agents/history/FlowHistoryCard.tsx` (indicador de feedback)
- `frontend/src/components/agents/history/FlowHistorySection.tsx` (passar feedback data)
- `frontend/src/components/agents/history/types.ts` (adicionar campo `feedback`)
- `frontend/src/components/agents/pages/AgentFlowLayout.tsx` (propagar `result_id` e `slug`)

### Testing Requirements

Backend:
- Feedback salvo corretamente no documento `flow_results/{resultId}`
- Ownership validada (404 para resultado de outro usuario)
- Resubmissao retorna 409
- Feedback aparece na listagem paginada de resultados
- Schema valida bounds de rating (1-5), outcome enum, comment max length

### Previous Story Intelligence

Aprendizados de stories anteriores:
- 5.8: `FlowResultService` ja tem `_to_response()` que converte doc para API response — adicionar `feedback` ali
- 5.8: `flow_results_router.py` ja tem o router com prefix `/api/v1/agents` — adicionar endpoint no mesmo router
- 5.8: `_FakeFlowResultService` no teste precisa de `submit_feedback()` stub (fix CI aprendido em f96f0ad)
- 5.4: `audit_service.submit_feedback()` salva na colecao `recommendations` — NAO reusar, criar metodo separado em `FlowResultService`
- 5.8: `AgentFlowLayout` ja propaga `imagePreview` como `imageUrl` — seguir mesmo padrao para `resultId`
- 5.8: Hidden div pattern com `defaultOpen` e `onClose` para abrir modal do historico — feedback deve funcionar dentro desse fluxo tambem

### Git Intelligence Summary

Commits recentes relevantes:
- `f96f0ad` fix(ci): stub FlowResultService — lembrar de adicionar `submit_feedback` no fake
- `5559e92` feat(history): persist flow results — base que esta story estende
- `49e37d6` feat(observability): audit logs metadata — padrao de log reutilizavel

### Security / Compliance Notes

- Feedback so permitido pelo dono do resultado (userId do JWT == userId do documento)
- Nunca aceitar `user_id` via body/query — sempre extrair do token
- Rate limiting implicito: 1 feedback por resultado (idempotente)
- Comentario sanitizado via Pydantic max_length=500

### References

- [Source: backend/app/services/flow_result_service.py — service a estender]
- [Source: backend/app/api/v1/flow_results_router.py — router a estender]
- [Source: backend/app/schemas/agent.py — schemas existentes]
- [Source: frontend/src/components/agents/renderers/TradeCard.tsx — componente a integrar]
- [Source: frontend/src/components/agents/history/FlowHistoryCard.tsx — indicador visual]
- [Source: frontend/src/hooks/use-agent-flow.ts — hook a estender com result_id]
- [Source: _bmad-output/implementation-artifacts/5-8-historico-de-resultados-e-imagem-do-flow.md — story anterior]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Implementacao completa em sessao unica sem HALTs.
- 5 testes de feedback adicionados (success, not_found, wrong_user, already_submitted, list_includes_feedback).
- TypeScript e ESLint sem erros (apenas warnings pre-existentes de `<img>`).
- 225 testes backend passando, zero regressoes.

### Completion Notes List

- `FlowFeedbackPayload` schema com outcome (hit/miss), rating (1-5), comment (max 500)
- `FlowResultService.submit_feedback()` valida ownership, impede resubmissao (409), salva campo aninhado `feedback`
- `POST /api/v1/agents/{slug}/results/{result_id}/feedback` protegido com RBAC trader/admin
- `_to_response()` agora inclui campo `feedback` formatado na listagem
- `FlowFeedbackForm` componente com thumbs up/down, 5 estrelas, comentario, estado read-only pos-submit
- TradeCard renderiza feedback form no modal de detalhes (quando resultId disponivel)
- FlowHistoryCard exibe indicador visual (check verde / X vermelho) para feedback existente
- `use-agent-flow.ts` agora inclui `result_id` no tipo FlowResult
- Props propagadas: AgentFlowLayout → FlowResultView → StructuredResult → TradeCard → FlowFeedbackForm

### File List

- backend/app/schemas/agent.py (alterado — FlowFeedbackPayload)
- backend/app/services/flow_result_service.py (alterado — submit_feedback, _format_feedback, feedback em _to_response)
- backend/app/api/v1/flow_results_router.py (alterado — POST feedback endpoint)
- backend/tests/services/test_flow_result_service.py (alterado — 5 testes de feedback)
- backend/tests/services/test_agent_flow_service.py (alterado — submit_feedback no fake)
- frontend/src/components/agents/feedback/FlowFeedbackForm.tsx (novo)
- frontend/src/components/agents/renderers/TradeCard.tsx (alterado — feedback props e form)
- frontend/src/components/agents/renderers/index.tsx (alterado — feedback props propagadas)
- frontend/src/components/agents/history/types.ts (alterado — FlowHistoryFeedback type)
- frontend/src/components/agents/history/FlowHistoryCard.tsx (alterado — indicador de feedback)
- frontend/src/components/agents/history/FlowHistorySection.tsx (alterado — feedback props no modal)
- frontend/src/components/agents/pages/AgentFlowLayout.tsx (alterado — resultId e slug propagados)
- frontend/src/hooks/use-agent-flow.ts (alterado — result_id no FlowResult type)

## Change Log

- 2026-03-10: Story 5.9 implementada — feedback de analise dos agentes com backend (endpoint, service, testes) e frontend (componente, integracao TradeCard, indicador historico).
