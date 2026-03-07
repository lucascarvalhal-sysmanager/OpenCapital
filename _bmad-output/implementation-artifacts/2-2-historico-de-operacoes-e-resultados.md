# Story 2.2: Historico de Operacoes e Resultados

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want visualizar o historico completo das minhas operacoes e resultados,
so that eu acompanhe cada trade realizado e seus resultados.

## Acceptance Criteria

1. Dado um trader autenticado, quando acessa a secao de historico no dashboard, entao tabela exibe lista de operacoes com: data, ativo, mercado, entrada, saida, volume, P&L.
2. Ordenacao por data (mais recente primeiro) e padrao.
3. Filtros por mercado (`B3`, `indice`, `cripto`), periodo e ativo estao disponiveis.
4. Paginacao implementada com 20 itens por pagina.
5. Dados individuais sao isolados: trader visualiza apenas suas proprias operacoes (NFR15).
6. Valores monetarios sao exibidos em BRL (R$) com centavos.
7. P&L positivo em verde e negativo em vermelho.
8. Dado trader sem operacoes, quando acessa o historico, entao estado vazio informativo e exibido.

## Tasks / Subtasks

- [x] Implementar endpoint de historico no backend (AC: 1, 2, 3, 4, 5, 8)
- [x] Criar `GET /api/v1/dashboard/history` em `backend/app/api/v1/dashboard_router.py`
- [x] Aceitar query params: `period`, `market`, `asset`, `page`, `page_size` (default `20`)
- [x] Validar `period` com o mesmo contrato de `performance` (`7d|30d|90d|ytd|all`)
- [x] Retornar dados com wrapper padronizado `{data, meta}` e metadados de paginacao
- [x] Implementar agregacao e consulta de historico em service dedicado (AC: 1, 2, 3, 4, 5, 8)
- [x] Expandir `backend/app/services/dashboard_service.py` com `get_history(...)`
- [x] Consultar `operations` filtrando obrigatoriamente por `user_id = uid`
- [x] Aplicar filtros opcionais por `market`, `asset` e `period`
- [x] Ordenar por data decrescente no backend (mais recente primeiro)
- [x] Implementar paginacao com `page_size=20` por padrao
- [x] Normalizar dados de resposta com campos consistentes para frontend (data ISO, valores em centavos)
- [x] Implementar secao de historico no frontend (AC: 1, 2, 3, 4, 6, 7, 8)
- [x] Criar `frontend/src/components/dashboard/OperationsHistoryTable.tsx`
- [x] Exibir colunas: data, ativo, mercado, entrada, saida, volume, P&L
- [x] Colorir P&L (`text-profit` para positivo, `text-loss` para negativo)
- [x] Formatar valores monetarios em BRL no cliente (a partir de centavos)
- [x] Exibir filtros de mercado, periodo e ativo com atualizacao reativa
- [x] Exibir controles de paginacao com estado atual e total de paginas
- [x] Integrar dados no hook de dashboard (AC: 1, 3, 4, 8)
- [x] Evoluir `frontend/src/hooks/use-dashboard.ts` para incluir leitura de historico via REST
- [x] Garantir separacao entre estado de `performance` e estado de `history` para evitar regressao na Story 2.1
- [x] Implementar loading com skeleton de linhas e empty state orientativo
- [x] Manter fallback de erro sem tela em branco
- [x] Testes automatizados (AC: 1-8)
- [x] Backend: criar `backend/tests/api/test_dashboard_history.py` cobrindo filtros, ordenacao, paginacao, isolamento por `user_id`
- [x] Frontend: criar `frontend/src/components/dashboard/OperationsHistoryTable.test.tsx`
- [x] Frontend: expandir `frontend/src/hooks/use-dashboard.test.ts` para fluxo de historico (filtros/paginacao)

## Dev Notes

### Contexto do Desenvolvedor

- Esta story e a segunda do Epic 2 e deve reutilizar os padroes ja estabelecidos pela Story 2.1 (`/dashboard/performance`, `use-dashboard`, `PerformanceDashboard`).
- A secao de historico entra no mesmo contexto de `/dashboard`, abaixo da secao de performance, sem quebrar o principio de UX "resultado visivel primeiro".
- A fonte de dados e a colecao Firestore `operations/{operationId}` (escrita por operador, leitura por trader do proprio `user_id`).
- Objetivo principal: entregar tabela operacional confiavel para auditoria pessoal do trader, com filtros e paginacao previsiveis.

### Technical Requirements

- Endpoint novo: `GET /api/v1/dashboard/history`.
- Contrato sugerido de resposta (`data`):
- `items[]` com `operation_id`, `timestamp`, `asset`, `market`, `entry_price_cents`, `exit_price_cents`, `volume`, `pnl_cents`
- `filters` com parametros aplicados (`period`, `market`, `asset`)
- `meta.pagination` com `page`, `page_size`, `total`, `total_pages`
- Filtros:
- `period`: `7d|30d|90d|ytd|all`
- `market`: `b3|indice|cripto` (case-insensitive)
- `asset`: texto parcial ou exato (definir e manter consistente nos testes)
- Paginacao:
- default `page=1`, `page_size=20`
- limite maximo recomendado para `page_size` (ex.: 100) para evitar abuso
- Ordenacao:
- padrao por `timestamp` desc (mais recente primeiro)
- Seguranca:
- sempre filtrar por `uid` autenticado no backend
- nao confiar em `user_id` vindo de query/body

### Architecture Compliance

- Preservar boundaries atuais:
- Router HTTP em `backend/app/api/v1/dashboard_router.py`
- Regra de negocio em `backend/app/services/dashboard_service.py`
- Frontend consome via `apiRequest` (`frontend/src/lib/api-client.ts`)
- Manter wrapper padronizado de resposta no backend com `success_response`.
- Seguir convencoes de naming:
- backend/firestore: `snake_case`
- frontend/typescript: `camelCase` no consumo
- Nao escrever no Firestore pelo frontend para esta story.
- Evitar acoplamento indevido com listener `onSnapshot` da Story 2.1; historico pode iniciar com REST e evoluir depois para real-time parcial apenas se necessario.

### Library/Framework Requirements

- FastAPI + Pydantic v2: tipagem forte para query params e payload de resposta.
- Firebase Admin SDK (backend): leitura em `operations` com filtros por `user_id`.
- TanStack Query (frontend): gerenciar server state do historico (loading/error/refetch).
- shadcn/ui + design tokens do projeto: tabela, filtros e paginacao consistentes com design system.
- Formatações reutilizaveis via `frontend/src/lib/dashboard.ts` (ou utilitario equivalente), evitando duplicacao.

### File Structure Requirements

- Backend:
- `backend/app/api/v1/dashboard_router.py` (novo endpoint `history`)
- `backend/app/services/dashboard_service.py` (novo metodo `get_history`)
- `backend/app/schemas/dashboard.py` (se o projeto consolidar schemas por dominio)
- `backend/tests/api/test_dashboard_history.py` (novo)
- Frontend:
- `frontend/src/components/dashboard/OperationsHistoryTable.tsx` (novo)
- `frontend/src/components/dashboard/OperationsHistoryTable.test.tsx` (novo)
- `frontend/src/hooks/use-dashboard.ts` (expandir estado e fetch do historico)
- `frontend/src/hooks/use-dashboard.test.ts` (expandir cobertura)
- `frontend/src/app/(auth)/dashboard/page.tsx` (incluir tabela abaixo de performance)
- Opcional:
- `frontend/src/lib/dashboard.ts` (helpers para dados de historico)
- `frontend/src/types/dashboard.ts` (tipos separados, se adotado)

### Testing Requirements

- Backend:
- validar retorno paginado com `page_size=20`
- validar ordenacao desc por data
- validar filtros por `market`, `period`, `asset`
- validar isolamento por `user_id` (NFR15)
- validar estado vazio (`items=[]`) com `meta.pagination` consistente
- validar erro para `period` invalido
- Frontend:
- renderizar skeleton de tabela no loading
- renderizar empty state orientativo sem tela em branco
- renderizar tabela com cores corretas de P&L
- validar alteracao de filtros e pagina
- validar retry em erro de API

### Previous Story Intelligence

- Story 2.1 ja estabeleceu:
- endpoint e service em `dashboard_router.py` + `dashboard_service.py`
- hook `use-dashboard` com controle de loading/error/performance e listener Firestore
- fallback visuais sem tela em branco
- usar esse baseline para manter consistencia de arquitetura e UX.
- Historico de commits recentes aponta atencao a:
- estabilidade de auth/redirect
- bootstrap Firebase sem erro no prerender
- consolidacao de design system
- impacto: componentes de historico devem permanecer client-safe e desacoplados de inicializacao Firebase no SSR.

### Git Intelligence Summary

- Commits recentes analisados:
- `4d90e37` feat(frontend): implement OpenCapital design system and fix auth redirect loop
- `35ae8db` feat(onboarding): implement assessment wizard and profile classification
- `7b25616` feat(onboarding): implement terms consent flow and onboarding gate
- `1b16679` fix(frontend): guard firebase init during prerender
- `d038fde` chore(ci): use environment-scoped variable names without suffix
- Diretrizes praticas derivadas:
- manter componentizacao alinhada ao design system
- nao reabrir risco de redirect loop no dashboard
- evitar qualquer init de Firebase fora dos pontos centralizados

### Latest Tech Information

- Contexto tecnico atual do projeto (conforme arquitetura e codigo existente):
- Next.js 16 + React 19 no frontend
- TanStack Query v5 para server state
- Firebase JS SDK para leituras real-time especificas
- FastAPI + Pydantic v2 no backend
- Firebase Admin SDK para acesso Firestore server-side
- Para esta story, seguir estritamente os contratos e padroes ja presentes no repositório e evitar introduzir bibliotecas novas sem necessidade.

### Project Context Reference

- Nenhum arquivo `project-context.md` foi encontrado no workspace.
- Contexto utilizado:
- `_bmad-output/planning-artifacts/epics.md` (Epic 2 / Story 2.2)
- `_bmad-output/planning-artifacts/architecture.md` (stack, boundaries, NFR15, padroes)
- `_bmad-output/planning-artifacts/prd.md` (FR22, requisitos de dashboard)
- `_bmad-output/planning-artifacts/ux-design-specification.md` (skeleton, empty/error states)
- `_bmad-output/implementation-artifacts/2-1-dashboard-principal-carteira-vs-cdi.md` (baseline tecnico)

### Story Completion Status

- Status final da story: `review`
- Nota de conclusao: implementacao concluida end-to-end com backend, frontend, testes automatizados e validacoes de qualidade.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-2.2-Historico-de-Operacoes-e-Resultados]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#Requirements-to-Structure-Mapping]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Loading--Empty-States]
- [Source: _bmad-output/implementation-artifacts/2-1-dashboard-principal-carteira-vs-cdi.md]
- [Source: backend/app/api/v1/dashboard_router.py]
- [Source: backend/app/services/dashboard_service.py]
- [Source: frontend/src/hooks/use-dashboard.ts]
- [Source: frontend/src/components/dashboard/PerformanceDashboard.tsx]

## Project Structure Notes

- Alinhar historico ao modulo existente de dashboard sem criar rotas paralelas fora de `/api/v1/dashboard/*`.
- Reutilizar o hook `use-dashboard` como ponto central de estado para evitar duplicidade de fetch/state.
- Se surgir necessidade de novo hook, manter namespace em `frontend/src/hooks/` e naming consistente (`use-dashboard-history`) com justificativa clara.

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- Story implementada via workflow `bmad-bmm-dev-story`
- Backend tests: `../.venv/bin/pytest -q`
- Frontend tests: `npm test`
- Frontend checks: `npm run lint && npm run type-check && npm run build`

### Completion Notes List

- Endpoint `GET /api/v1/dashboard/history` implementado com filtros (`period`, `market`, `asset`) e paginacao (`page`, `page_size`).
- `DashboardService.get_history` implementado com ordenacao por data desc, isolamento por `user_id` e estado vazio.
- Componente `OperationsHistoryTable` adicionado ao dashboard com filtros, tabela, cores de P&L e navegacao de paginas.
- Hook `use-dashboard` expandido para carregar historico via REST sem regressao do fluxo de performance.
- Testes adicionados para backend (`test_dashboard_history.py`) e frontend (`OperationsHistoryTable.test.tsx` + hook tests).

### File List

- _bmad-output/implementation-artifacts/2-2-historico-de-operacoes-e-resultados.md
- backend/app/api/v1/dashboard_router.py
- backend/app/services/dashboard_service.py
- backend/tests/api/test_dashboard_history.py
- frontend/src/app/(auth)/dashboard/page.tsx
- frontend/src/components/dashboard/OperationsHistoryTable.tsx
- frontend/src/components/dashboard/OperationsHistoryTable.test.tsx
- frontend/src/hooks/use-dashboard.ts
- frontend/src/hooks/use-dashboard.test.ts
- frontend/src/lib/dashboard.ts

## Change Log

- 2026-03-07: Story 2.2 criada com status `ready-for-dev` e contexto completo para implementacao.
- 2026-03-07: Story 2.2 implementada e validada; status atualizado para `review`.
