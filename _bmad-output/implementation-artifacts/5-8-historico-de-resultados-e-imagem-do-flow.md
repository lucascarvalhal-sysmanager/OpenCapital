# Story 5.8: Historico de Resultados e Imagem do Flow

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader autenticado,
I want que os resultados das analises dos agentes (incluindo a imagem enviada) sejam salvos no meu historico e que eu possa consulta-los depois,
so that eu consiga revisar recomendacoes anteriores sem precisar re-executar a analise e tenha contexto visual da imagem que originou cada resultado.

## Acceptance Criteria

1. **Given** um trader executa um flow de agente com sucesso
   **When** o resultado e retornado
   **Then** o resultado completo (kind, data, renderer_key) e persistido na colecao `flow_results/{resultId}` no Firestore
   **And** o documento contem: `userId`, `agentSlug`, `agentName`, `input`, `resultKind`, `resultData`, `rendererKey`, `durationMs`, `requestId`, `createdAt`
   **And** se uma imagem foi enviada, ela e salva no Firebase Storage em `flow-results/{userId}/{resultId}.png` e o campo `imageUrl` do documento recebe o path

2. **Given** um trader autenticado
   **When** acessa `GET /api/v1/agents/{slug}/results`
   **Then** recebe lista paginada dos seus proprios resultados (ordenados por `createdAt` DESC)
   **And** cada item inclui `imageUrl` como signed URL temporaria (se houver imagem)
   **And** nao consegue ver resultados de outros usuarios

3. **Given** um trader na pagina do agente
   **When** ja possui resultados anteriores
   **Then** ve uma secao "Historico" abaixo do resultado atual com cards resumidos dos ultimos resultados
   **And** cada card mostra: thumbnail da imagem (se houver), decisao/resumo, data relativa ("ha 2 horas")
   **And** ao clicar em um card, o resultado completo e exibido no mesmo formato do resultado atual

4. **Given** um flow que falhou (erro)
   **When** o resultado e de erro
   **Then** nao e salvo no historico do usuario (apenas no audit_logs como ja funciona)

5. **Given** um resultado com imagem no historico
   **When** o trader visualiza o resultado completo
   **Then** a imagem original e exibida acima do resultado da analise
   **And** a imagem usa signed URL com expiracao de 30 minutos

## Tasks / Subtasks

- [x] Backend: service de persistencia de resultados de flow (AC: 1, 4)
  - [x] Criar `backend/app/services/flow_result_service.py`
  - [x] Implementar `save_result()` que persiste em `flow_results` no Firestore
  - [x] Implementar upload de imagem base64 para Firebase Storage em `flow-results/{userId}/{resultId}.png`
  - [x] Retornar `result_id` e `image_path` para inclusao na resposta

- [x] Backend: integrar persistencia no AgentFlowService (AC: 1, 4)
  - [x] Modificar `backend/app/services/agent_flow_service.py` para chamar `FlowResultService.save_result()` apos execucao com sucesso
  - [x] Passar `result_id` na resposta do endpoint `POST /api/v1/agents/{slug}/run`

- [x] Backend: endpoint de listagem de resultados do usuario (AC: 2)
  - [x] Criar `backend/app/api/v1/flow_results_router.py` com `GET /api/v1/agents/{slug}/results`
  - [x] Proteger com `require_role("trader", "admin")` e filtrar por `user_id` do token
  - [x] Implementar paginacao (page/page_size) e ordenacao por `createdAt` DESC
  - [x] Gerar signed URLs temporarias para `imageUrl` nos resultados
  - [x] Registrar router em `backend/app/main.py`

- [x] Backend: testes automatizados (AC: 1, 2, 4)
  - [x] Criar `backend/tests/services/test_flow_result_service.py`
  - [x] Testar persistencia de resultado com e sem imagem
  - [x] Testar que erros nao sao persistidos
  - [x] Testar listagem paginada e filtro por usuario

- [x] Frontend: secao de historico na pagina do agente (AC: 3, 5)
  - [x] Criar `frontend/src/components/agents/history/FlowHistorySection.tsx`
  - [x] Criar `frontend/src/components/agents/history/FlowHistoryCard.tsx`
  - [x] Integrar na pagina do agente abaixo do resultado atual
  - [x] Exibir thumbnail da imagem, resumo do resultado e data relativa
  - [x] Ao clicar, expandir resultado completo com imagem original e renderer adequado

- [x] Frontend: exibir imagem original no resultado (AC: 5)
  - [x] Modificar `frontend/src/components/agents/pages/AgentFlowLayout.tsx` para exibir a imagem enviada acima do resultado
  - [x] Usar mesma logica para resultados do historico (signed URL) e resultado atual (base64 local)

## Dev Notes

### Story Foundation

- Epic: **Epic 5 - Registry de Agentes de IA & Infraestrutura**.
- Sequencia do epic:
  - 5.4 entregou gravacao de auditoria e feedback.
  - 5.5 entregou paginas especificas por agente.
  - 5.6 entregou observabilidade admin de audit logs.
  - 5.8 complementa com persistencia de resultados orientada ao usuario.

### Technical Requirements

- **Colecao Firestore:** `flow_results/{resultId}` (append-only para o usuario)
  - Campos: `id`, `userId`, `agentSlug`, `agentName`, `input` (texto truncado), `resultKind`, `resultData`, `rendererKey`, `durationMs`, `requestId`, `imageStoragePath` (se houver), `createdAt` (SERVER_TIMESTAMP)
  - Indice composto: `userId + agentSlug + createdAt DESC` para listagem eficiente
  - Nao armazenar `image_base64` no Firestore (campo muito grande) — usar Firebase Storage

- **Firebase Storage:** Bucket ja configurado em `get_storage_bucket()`
  - Path: `flow-results/{userId}/{resultId}.png`
  - Reusar padrao de `file_service.py` para upload e signed URL
  - Signed URLs com expiracao de 30 minutos (1800 segundos)
  - Aceitar qualquer mime type de imagem (png, jpg, jpeg) — detectar do base64 header ou usar default png

- **Paginacao:** Padrao page/page_size com `has_next`
  - Default: page_size=10, max page_size=50
  - Ordenacao: `createdAt` DESC (mais recente primeiro)

- **Filtro de seguranca:** Sempre filtrar por `userId` extraido do token JWT (nunca aceitar userId via query param)

### Architecture Compliance

- RBAC: endpoint de listagem protegido com `require_role("trader", "admin")`
- Wrapper padrao `{data, meta}` / `{error, meta}` via `success_response()`
- Service dedicado em `backend/app/services/flow_result_service.py`
- Frontend consome somente API REST (sem acesso direto ao Firestore)
- Reusar `file_service.py` patterns para Firebase Storage (upload, signed URL)
- Nao modificar colecao `audit_logs` — historico do usuario e separado de auditoria admin

### Library / Framework Requirements

- Reusar stack atual:
  - FastAPI + Pydantic v2 no backend
  - Next.js App Router no frontend
  - `firebase_admin.storage` para upload e signed URL (ja usado em `file_service.py`)
  - `firebase_admin.firestore` para persistencia (padrao existente)
- Data relativa no frontend: usar `Intl.RelativeTimeFormat` ou calculo manual simples (sem lib externa)

### File Structure Requirements

- Backend (novos/alterados):
  - `backend/app/services/flow_result_service.py` (novo)
  - `backend/app/api/v1/flow_results_router.py` (novo)
  - `backend/app/services/agent_flow_service.py` (alterado — integrar save_result)
  - `backend/app/main.py` (incluir router)
  - `backend/tests/services/test_flow_result_service.py` (novo)

- Frontend (novos/alterados):
  - `frontend/src/components/agents/history/FlowHistorySection.tsx` (novo)
  - `frontend/src/components/agents/history/FlowHistoryCard.tsx` (novo)
  - `frontend/src/components/agents/pages/AgentFlowLayout.tsx` (alterado — imagem + historico)

### Testing Requirements

- Backend:
  - Resultado salvo com campos corretos no Firestore mock
  - Imagem base64 convertida e salva no Storage mock
  - Resultado de erro nao e salvo
  - Listagem retorna apenas resultados do usuario autenticado
  - Paginacao funciona corretamente (page, page_size, has_next)
  - Signed URL gerada com expiracao correta

### Previous Story Intelligence

Aprendizados reutilizaveis:
- 5.4 padronizou `audit_service` e colecao `audit_logs` — historico do usuario e separado.
- 5.6 implementou admin de audit logs com filtros e paginacao — reusar padroes de paginacao.
- `file_service.py` ja implementa upload e signed URL para Firebase Storage — reusar mesma abordagem.
- `agent_flow_service.py` ja faz log de execucao no `_log_execution` — persistencia de resultado segue mesma logica (chamar service apos sucesso).
- Frontend de agentes usa pattern de mount/unmount condicional para evitar lint errors do React 19.
- `FlowResult.extra` carrega metadata de tokens — nao incluir no historico do usuario (dado admin-only).

Aplicacao pratica:
- Reusar `generate_signed_download_url()` de `file_service.py` para gerar URLs das imagens.
- Seguir padrao de `admin_audit_logs_router.py` para paginacao no endpoint de resultados.
- Integrar persistencia no `agent_flow_service.py` da mesma forma que `_log_execution` (try/except que nunca raises).

### Git Intelligence Summary

Commits recentes relevantes:
- `49e37d6` feat(observability): extract ADK token usage metadata into audit logs
- `54e16f4` feat(agents): add print-and-trade agent with ADK session protocol
- `ba0f637` feat(agents): image-only upload mode, processing stages modal, and pattern badges
- `4f2ec90` feat(dashboard): replace hardcoded agents with API-driven listing

Insights acionaveis:
- Dominio de agentes segue padrao consistente de router + service + testes.
- `AgentFlowLayout.tsx` ja gerencia `imageBase64` e `imagePreview` no state — reusar para exibir imagem no resultado.
- Pattern de `ProcessingDialog` (mount/unmount condicional) deve ser mantido ao adicionar secao de historico.

### Security / Compliance Notes

- Nunca retornar `image_base64` bruto na listagem — usar signed URLs com expiracao.
- Filtrar por `userId` do token JWT (RBAC enforced) — nunca aceitar userId via parametro.
- Truncar `input` antes de salvar (reusar `_truncate_str` do `audit_service.py`).
- Signed URLs expiram em 30 minutos — frontend deve tratar erro 403 de URL expirada.

### References

- [Source: backend/app/services/agent_flow_service.py — orquestracao de flow e log de execucao]
- [Source: backend/app/services/audit_service.py — padrao de persistencia append-only]
- [Source: backend/app/services/file_service.py — upload e signed URL para Firebase Storage]
- [Source: backend/app/core/firebase.py — get_storage_bucket()]
- [Source: frontend/src/components/agents/pages/AgentFlowLayout.tsx — UI de resultado e imagem]
- [Source: backend/app/api/v1/admin_audit_logs_router.py — padrao de paginacao admin]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Story criada com contexto completo para persistencia de resultados de flow e exibicao de imagem no historico do usuario.

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story criada por solicitacao do usuario para salvar resultados de analise com foto no historico.
- Contexto analisado: agent_flow_service, audit_service, file_service, AgentFlowLayout, architecture.md, stories 5.4/5.6.

### Completion Notes List

- FlowResultService criado com save_result (Firestore + Storage) e list_results (paginado + signed URLs)
- AgentFlowService integrado: chama save_result apos sucesso, retorna result_id na resposta
- Router GET /api/v1/agents/{slug}/results protegido com RBAC trader/admin, filtra por userId do token
- Frontend: secao Historico com cards resumidos, thumbnail, data relativa, expansao do resultado completo
- Frontend: imagem original exibida acima do resultado (base64 local para resultado atual, signed URL para historico)
- 6 testes unitarios cobrindo persistencia com/sem imagem, truncamento, paginacao, signed URLs
- 220 testes backend passando, zero regressoes. TypeScript e ESLint sem erros.

### File List

- backend/app/services/flow_result_service.py (novo)
- backend/app/api/v1/flow_results_router.py (novo)
- backend/app/services/agent_flow_service.py (alterado)
- backend/app/main.py (alterado)
- backend/tests/services/test_flow_result_service.py (novo)
- frontend/src/components/agents/history/FlowHistorySection.tsx (novo)
- frontend/src/components/agents/history/FlowHistoryCard.tsx (novo)
- frontend/src/components/agents/history/types.ts (novo)
- frontend/src/components/agents/pages/AgentFlowLayout.tsx (alterado)

## Change Log

- 2026-03-10: Story 5.8 criada com escopo de historico de resultados e imagem do flow.
- 2026-03-10: Implementacao completa — backend (service, router, integracao) e frontend (historico, imagem).
