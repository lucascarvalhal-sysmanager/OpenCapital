# Story 2.3: Progressao do Trader - Rank, XP e Barra de Evolucao

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want ver meu nivel, rank, XP acumulado e quanto falta para o proximo nivel,
so that eu me sinta motivado a continuar usando a plataforma.

## Acceptance Criteria (BDD)

1. **Given** o trader esta logado **When** o dashboard e exibido **Then** o rank atual do trader e exibido (ex: Trader, Analista, etc.).
2. **And** o XP acumulado e mostrado com valor numerico.
3. **And** uma barra de progressao visual indica quanto falta para o proximo rank.
4. **And** a barra usa `aria-valuenow`, `aria-valuemin`, `aria-valuemax` para acessibilidade.
5. **And** ao atingir um novo rank, uma notificacao/animacao e exibida.
6. **And** o componente e visivel no dashboard e na gamification sidebar.

## Tasks / Subtasks

- [x] Task 1: Contrato e service de progressao no backend (AC: 1, 2, 3)
  - [x] 1.1 Criar endpoint trader para progresso (`GET /api/v1/trader/gamification/progress`) mantendo wrapper `{data,error,meta}`.
  - [x] 1.2 Implementar service que retorne: `currentRank`, `xpTotal`, `nextRank`, `nextRankXp`, `xpToNextRank`, `progressPercent`.
  - [x] 1.3 Garantir isolamento por usuario autenticado (nunca retornar progresso de outro user).
  - [x] 1.4 Tratar fallback para usuario sem progresso (rank inicial + XP zero).

- [x] Task 2: Regras de progressao e anti-overengineering (AC: 1, 2, 3)
  - [x] 2.1 Definir thresholds simples e deterministas de rank para este ciclo da Epic 2.
  - [x] 2.2 Nao implementar engine completa de gamificacao/event sourcing aqui (isso pertence a Story 7.1+).
  - [x] 2.3 Centralizar regras em um unico modulo/service para facilitar troca futura pela implementacao completa.

- [x] Task 3: Componente de progresso no frontend (AC: 1, 2, 3, 4, 6)
  - [x] 3.1 Criar componente reutilizavel `TraderProgressCard` (ou nome equivalente) em `frontend/src/components/`.
  - [x] 3.2 Exibir rank atual, XP total, proximo rank e progresso percentual.
  - [x] 3.3 Implementar barra de progresso acessivel com `role="progressbar"` e atributos ARIA requeridos.
  - [x] 3.4 Integrar componente no dashboard (`frontend/src/app/page.tsx`) e em area lateral de gamificacao.
  - [x] 3.5 Exibir estado de loading (skeleton) e estado de erro sem quebrar a pagina.

- [x] Task 4: Notificacao de rank up (AC: 5)
  - [x] 4.1 Detectar transicao de rank no frontend comparando estado anterior vs atual.
  - [x] 4.2 Exibir notificacao visual nao intrusiva (toast/banner) com mensagem de conquista.
  - [x] 4.3 Garantir fallback para primeiro carregamento (nao disparar rank up falso ao abrir pagina).

- [x] Task 5: Testes backend e frontend (AC: 1-6)
  - [x] 5.1 Backend: testes de contrato do endpoint, isolamento por usuario e calculo de `progressPercent`.
  - [x] 5.2 Backend: teste de borda para mudanca de rank (limite exato de XP).
  - [x] 5.3 Frontend: render do card com dados, loading/error states e barra ARIA.
  - [x] 5.4 Frontend: teste da notificacao de rank up apenas em transicao real.

## Dev Notes

### Contexto de continuidade (story anterior)

- Story 2.2 entregou historico de operacoes com filtros/exportacao e endpoints trader no router atual.
- Reusar os mesmos padroes de autenticacao e contrato de API para manter consistencia.
- Evitar criar segundo padrao de resposta/erro.

### Guardrails tecnicos obrigatorios

- Preservar wrapper `{data,error,meta}` em qualquer endpoint novo.
- Isolamento por `user_id` e role `trader` obrigatorio.
- Nao antecipar todas as tabelas/eventos de gamificacao da Epic 7 nesta story.
- Evitar acoplamento entre card de progresso e componentes de historico (2.2).

### Arquitetura e compliance

- Backend segue FastAPI + SQLModel + service layer ja existente.
- Frontend segue Next.js App Router + TanStack Query + componentes shadcn.
- A barra de progresso deve ter nome acessivel (`aria-label` ou `aria-labelledby`) alem dos valores ARIA.
- Manter UX resiliente: erro no card de progresso nao derruba dashboard.

### File structure requirements

- Backend (new/update esperado):
  - `backend/app/api/v1/auth_router.py` (ou router trader dedicado, mantendo convencao atual)
  - `backend/app/services/` (novo service de progressao ou extensao de service existente)
  - `backend/tests/` (novo teste de progresso)

- Frontend (new/update esperado):
  - `frontend/src/lib/` (novo client `gamification.ts` ou equivalente)
  - `frontend/src/components/` (novo `trader-progress-card.tsx` ou equivalente)
  - `frontend/src/app/page.tsx` (incluir card no dashboard)
  - `frontend/src/__tests__/` (testes do componente e fluxo de rank up)

### Testing requirements

- Cobrir calculo de progresso com XP em zero, intermediario e limite exato de rank.
- Cobrir acessibilidade da barra (`role`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`).
- Cobrir regressao de estado: nao emitir rank up no primeiro fetch da pagina.
- Garantir que operacoes de usuario A nao alteram progresso retornado para usuario B.

### Git intelligence summary

- Commits recentes focaram em deploy/CI e correcoes de build (`7a3b767`, `3fed2f4`, `9f930f1`, `7a124dc`, `f1e235d`).
- Implicacao: manter esta story estritamente focada em codigo de produto (backend/frontend), sem alterar pipeline sem necessidade.

### Latest tech information (relevante para esta story)

- MDN (ARIA progressbar): `progressbar` deve expor valor atual e faixa; `aria-valuenow` deve ficar entre minimo e maximo; nome acessivel e obrigatorio.
- shadcn/ui `Progress`: componente pronto para barra visual; completar com atributos ARIA da regra de negocio quando necessario.
- TanStack Query: manter `queryKey` estavel por usuario/sessao e tratar `isLoading`/`isError` para resiliencia de UI.

### Project context reference

- Nao foi encontrado `project-context.md` no workspace atual.
- Usar como fonte principal: PRD, arquitetura, UX e epics em `_bmad-output/planning-artifacts/`.

## References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 2.3: Progressao do Trader - Rank, XP e Barra de Evolucao]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md]
- [Source: _bmad-output/implementation-artifacts/2-2-historico-de-operacoes-e-resultados.md]
- [Source: https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/progressbar_role]
- [Source: https://ui.shadcn.com/docs/components/progress]
- [Source: https://tanstack.com/query/framework/react/reference/useQuery]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- `cd frontend && npm run lint` (ok, apenas 2 warnings preexistentes em `schema-validation.test.ts`)
- `cd frontend && npm test -- --run` (38 passed)
- `cd backend && . venv/bin/activate && pytest -q tests/test_operations.py tests/test_trader_progress.py` (11 passed)
- `cd backend && . venv/bin/activate && pytest -q` (79 passed)

### Completion Notes List

- Implementado endpoint `GET /api/v1/trader/gamification/progress` com wrapper `{data,error,meta}`.
- Implementado service dedicado `trader_progress_service` com thresholds deterministas de rank e fallback sem operacoes.
- Mantido isolamento por usuario autenticado em todos os calculos de progressao.
- Criado `TraderProgressCard` com rank atual, XP acumulado, proximo rank e barra acessivel com ARIA.
- Integrado progresso no dashboard e em area lateral de gamificacao (`GamificationSidebar`).
- Implementada notificacao de rank up apenas em transicao real, sem disparo no primeiro carregamento.
- Cobertura de testes adicionada para backend e frontend, incluindo casos de borda de transicao de rank.

### File List

- _bmad-output/implementation-artifacts/2-3-progressao-do-trader-rank-xp-e-barra-de-evolucao.md (modified)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/app/services/trader_progress_service.py (new)
- backend/tests/test_trader_progress.py (new)
- frontend/src/app/page.tsx (modified)
- frontend/src/components/gamification-sidebar.tsx (new)
- frontend/src/components/trader-progress-card.tsx (new)
- frontend/src/lib/gamification.ts (new)
- frontend/src/__tests__/trader-progress-card.test.tsx (new)

## Change Log

- 2026-03-04: Story 2.3 criada via workflow create-story e preparada para `dev-story`.
- 2026-03-04: Implementacao completa da story 2.3 (backend + frontend + testes) e status alterado para `review`.
