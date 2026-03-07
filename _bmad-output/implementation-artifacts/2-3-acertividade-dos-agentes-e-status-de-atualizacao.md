# Story 2.3: Acertividade dos Agentes e Status de Atualizacao

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want ver a taxa de acertividade das recomendacoes e o status de atualizacao dos dados,
so that eu saiba a qualidade das recomendacoes e quando os dados foram atualizados.

## Acceptance Criteria

1. Dado um trader autenticado no dashboard, quando dados de recomendacoes dos agentes estao disponiveis, entao um card exibe taxa de acertividade (% de recomendacoes com resultado positivo).
2. O card possui tooltip explicando como a acertividade e calculada.
3. Dado operacoes atualizadas pelo operador, quando o trader visualiza o dashboard, entao um indicador mostra data/hora da ultima atualizacao de dados.
4. Se os dados tiverem mais de 24h sem atualizacao, o indicador muda para amarelo com aviso.
5. O status de atualizacao fica visivel em todas as paginas relevantes do trader.
6. Dado nenhum dado de recomendacao (agentes ainda nao operacionais), quando o trader visualiza o card de acertividade, entao aparece mensagem "Disponivel quando agentes estiverem operacionais".

## Tasks / Subtasks

- [x] Implementar backend para metricas de acertividade e status de atualizacao (AC: 1, 3, 4, 6)
- [x] Criar endpoint `GET /api/v1/dashboard/accuracy-status` em `backend/app/api/v1/dashboard_router.py`
- [x] Expandir `DashboardService` com `get_accuracy_status(uid: str)` em `backend/app/services/dashboard_service.py`
- [x] Calcular `accuracy_rate_pct` a partir de recomendacoes finalizadas com resultado positivo/negativo (ignorar pendentes/sem resultado)
- [x] Retornar `accuracy_available=false` quando nao houver base minima e mensagem de fallback do AC6
- [x] Resolver `last_data_update_at` com base em `operations` do usuario (campo `timestamp` ou `created_at`)
- [x] Definir `stale_data=true` quando `last_data_update_at` estiver acima de 24h
- [x] Manter wrapper padronizado `{data, meta}` com `success_response`

- [x] Implementar card de acertividade e indicador de atualizacao no frontend do dashboard (AC: 1, 2, 3, 4, 6)
- [x] Criar `frontend/src/components/dashboard/AgentAccuracyCard.tsx`
- [x] Exibir taxa de acertividade formatada em percentual quando disponivel
- [x] Exibir estado fallback com texto do AC6 quando indisponivel
- [x] Adicionar tooltip "Como calculamos" com formula de acertividade
- [x] Criar `frontend/src/components/dashboard/DataUpdateStatus.tsx`
- [x] Exibir data/hora da ultima atualizacao no formato `pt-BR`
- [x] Exibir badge/estado visual amarelo quando `stale_data=true` (24h+)

- [x] Expor status de atualizacao nas paginas relevantes do trader (AC: 5)
- [x] Definir componente compartilhado para status (reuso em dashboard e demais paginas trader)
- [x] Integrar status em layout/base trader em `frontend/src/app/(auth)/layout.tsx` (ou ponto equivalente ja adotado)
- [x] Garantir que ausencia de dados nao quebre renderizacao das paginas

- [x] Integrar fetch no hook de dashboard sem regressao das stories 2.1 e 2.2 (AC: 1-6)
- [x] Evoluir `frontend/src/hooks/use-dashboard.ts` para incluir `accuracyStatus`, loading/error e `reloadAccuracyStatus`
- [x] Manter separacao de estado entre performance, historico e acertividade/status
- [x] Preservar listener realtime existente de performance sem side effects

- [x] Testes automatizados e validacoes de regressao (AC: 1-6)
- [x] Backend: criar `backend/tests/api/test_dashboard_accuracy_status.py` cobrindo disponibilidade, fallback, stale 24h+, isolamento por `user_id`
- [x] Frontend: criar `frontend/src/components/dashboard/AgentAccuracyCard.test.tsx`
- [x] Frontend: criar `frontend/src/components/dashboard/DataUpdateStatus.test.tsx`
- [x] Frontend: expandir `frontend/src/hooks/use-dashboard.test.ts` para fluxo de `accuracy-status`
- [x] Rodar suites completas do backend e frontend sem regressao

## Dev Notes

### Contexto do Desenvolvedor

- Esta story completa o Epic 2 junto com 2.1 e 2.2; deve reutilizar os mesmos contratos de API, padroes de estado e componentes de dashboard.
- 2.1 ja entrega performance com realtime; 2.2 ja entrega historico paginado. 2.3 adiciona camada de confianca operacional (qualidade da recomendacao + frescor dos dados).
- Agentes ainda podem nao estar operacionais no MVP; fallback explicitado no AC6 e obrigatorio.

### Technical Requirements

- Novo endpoint: `GET /api/v1/dashboard/accuracy-status`.
- Contrato sugerido de `data`:
  - `accuracy_available: boolean`
  - `accuracy_rate_pct: number | null`
  - `accuracy_sample_size: number`
  - `accuracy_formula_hint: string`
  - `last_data_update_at: string | null` (ISO 8601)
  - `stale_data: boolean`
  - `stale_threshold_hours: 24`
  - `fallback_message: string | null`
- Formula recomendada: `acertividade = (recomendacoes_com_resultado_positivo / recomendacoes_com_resultado_valido) * 100`.
- Fonte de dados inicial:
  - `recommendations` para acerto (ou colecao equivalente ja adotada no codigo)
  - `operations` para `last_data_update_at`
- Se o schema real de recomendacoes diferir, mapear explicitamente no service e documentar no Dev Agent Record.

### Architecture Compliance

- Backend:
  - Router HTTP: `backend/app/api/v1/dashboard_router.py`
  - Regras: `backend/app/services/dashboard_service.py`
  - RBAC trader em endpoint (`require_role("trader")`)
- Frontend:
  - Hook central: `frontend/src/hooks/use-dashboard.ts`
  - Componentes no namespace `frontend/src/components/dashboard/`
- Padroes obrigatorios:
  - API wrapper `{data, meta}` / `{error, meta}`
  - Backend em `snake_case`; frontend com normalizacao para `camelCase`
  - Frontend nao escreve no Firestore

### Library/Framework Requirements

- FastAPI + Pydantic v2 para endpoint e validacao.
- Firebase Admin SDK no backend para consultas em Firestore.
- Next.js 16 + React 19 no frontend (padrao do repositorio).
- TanStack Query/fluxo atual do hook para server-state.
- shadcn/ui para card, tooltip, badge e estado de loading.

### File Structure Requirements

- Backend:
  - `backend/app/api/v1/dashboard_router.py`
  - `backend/app/services/dashboard_service.py`
  - `backend/tests/api/test_dashboard_accuracy_status.py` (novo)
- Frontend:
  - `frontend/src/components/dashboard/AgentAccuracyCard.tsx` (novo)
  - `frontend/src/components/dashboard/AgentAccuracyCard.test.tsx` (novo)
  - `frontend/src/components/dashboard/DataUpdateStatus.tsx` (novo)
  - `frontend/src/components/dashboard/DataUpdateStatus.test.tsx` (novo)
  - `frontend/src/hooks/use-dashboard.ts`
  - `frontend/src/hooks/use-dashboard.test.ts`
  - `frontend/src/app/(auth)/dashboard/page.tsx`
  - `frontend/src/app/(auth)/layout.tsx` (ou componente compartilhado equivalente)

### Testing Requirements

- Backend:
  - retornar fallback quando nao houver recomendacoes validas
  - calcular percentual corretamente com base de recomendacoes validas
  - validar `stale_data` falso (<24h) e verdadeiro (>=24h)
  - garantir isolamento por `uid`
- Frontend:
  - estado com taxa disponivel
  - estado fallback sem taxa
  - tooltip com explicacao da formula
  - indicador amarelo para dados defasados
  - renderizacao segura quando `last_data_update_at` for nulo
  - sem regressao nas renderizacoes de performance/historico

### Previous Story Intelligence

- Story 2.2 consolidou padrao de:
  - endpoint no router de dashboard
  - estado separado no hook
  - componente dedicado por secao
  - testes backend + frontend por feature
- Reaproveitar utilitarios de formatacao em `frontend/src/lib/dashboard.ts`.
- Evitar duplicar regra de periodo/filtros da 2.2 quando nao necessario para 2.3.

### Git Intelligence Summary

- Commits recentes relevantes:
  - `a916cef` implementou stories 2.1 e 2.2 com testes
  - `4d90e37` consolidou design system OpenCapital
  - `1b16679` corrigiu init Firebase em prerender
- Implicacao para 2.3:
  - manter componentes client-safe
  - evitar qualquer alteracao que reabra risco de auth redirect loop/prerender
  - seguir visual do design system ja adotado

### Latest Tech Information

- Referencial de stack deve seguir o baseline ja definido no repositorio:
  - Next.js 16 + React 19
  - FastAPI + Pydantic v2
  - Firebase Admin SDK + Firestore
  - TanStack Query para server-state
- Nao introduzir novas dependencias para esta story sem aprovacao explicita.

### Project Context Reference

- Nenhum `project-context.md` encontrado no workspace.
- Fontes utilizadas:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 2 / Story 2.3)
  - `_bmad-output/planning-artifacts/prd.md` (FR21, FR49)
  - `_bmad-output/planning-artifacts/architecture.md` (boundaries, RBAC, API wrapper)
  - `_bmad-output/planning-artifacts/ux-design-specification.md` (loading/empty/error states, tooltip e feedback)
  - `_bmad-output/implementation-artifacts/2-2-historico-de-operacoes-e-resultados.md` (padroes reutilizaveis)

### Story Completion Status

- Status inicial para desenvolvimento: `ready-for-dev`.
- Nota: story criada com contexto completo para execucao direta via workflow `dev-story`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-2.3-Acertividade-dos-Agentes-e-Status-de-Atualizacao]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Feedback-Patterns]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Loading--Empty-States]
- [Source: _bmad-output/implementation-artifacts/2-2-historico-de-operacoes-e-resultados.md]

## Project Structure Notes

- Manter tudo no modulo `dashboard` existente; nao criar namespace paralelo para acertividade.
- Expor status de atualizacao como componente reutilizavel para cumprir AC5 sem duplicacao de UI.
- Preservar contratos ja consolidados no hook e nos testes para evitar regressao.

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story` (modo YOLO apos aprovacao do usuario).
- Sprint status atualizado de `ready-for-dev` para `in-progress` no inicio da implementacao.
- Backend tests (novo): `.venv/bin/pytest -q backend/tests/api/test_dashboard_accuracy_status.py`
- Backend regression: `.venv/bin/pytest -q backend/tests`
- Frontend tests: `npm test`
- Frontend quality: `npm run lint && npm run type-check`

### Completion Notes List

- Endpoint `GET /api/v1/dashboard/accuracy-status` implementado com RBAC trader e wrapper padronizado.
- `DashboardService.get_accuracy_status` implementado com calculo de acertividade, fallback sem base valida e deteccao de stale 24h+ pela ultima operacao.
- Dashboard frontend expandido com `AgentAccuracyCard` (taxa + tooltip) e `DataUpdateStatus` (ultima atualizacao + estado stale).
- Status de atualizacao exposto globalmente no layout trader com componente compartilhado `GlobalDataUpdateStatus`.
- Hook `use-dashboard` atualizado com estado/fetch dedicado para `accuracy-status` sem regressao dos fluxos de performance e historico.
- Testes novos adicionados no backend e frontend, com suites de regressao executadas e verdes.

### File List

- _bmad-output/implementation-artifacts/2-3-acertividade-dos-agentes-e-status-de-atualizacao.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/app/api/v1/dashboard_router.py
- backend/app/services/dashboard_service.py
- backend/tests/api/test_dashboard_accuracy_status.py
- frontend/src/app/(auth)/dashboard/page.tsx
- frontend/src/app/(auth)/layout.tsx
- frontend/src/app/login/page.tsx
- frontend/src/components/dashboard/AgentAccuracyCard.tsx
- frontend/src/components/dashboard/AgentAccuracyCard.test.tsx
- frontend/src/components/dashboard/DataUpdateStatus.tsx
- frontend/src/components/dashboard/DataUpdateStatus.test.tsx
- frontend/src/components/dashboard/GlobalDataUpdateStatus.tsx
- frontend/src/hooks/use-dashboard.ts
- frontend/src/hooks/use-dashboard.test.ts
- frontend/src/lib/dashboard.ts

## Change Log

- 2026-03-07: Story 2.3 criada com status `ready-for-dev` e contexto completo para implementacao.
- 2026-03-07: Story 2.3 implementada com backend/frontend/testes; status atualizado para `review`.
