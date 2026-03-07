# Story 3.1: Grade Semanal e Aulas ao Vivo via Zoom

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want visualizar a grade da semana com aulas ao vivo e acessar via Zoom,
so that eu participe das aulas ao vivo e organize minha agenda de aprendizado.

## Acceptance Criteria

1. **Given** um trader autenticado
   **When** o trader acessa `/education/live`
   **Then** grade da semana exibe todas as aulas programadas com: titulo, professor, categoria, horario, duracao
   **And** aulas sao organizadas por dia da semana em formato de calendario/timeline
   **And** aulas filtradas pelo nivel do trader (iniciante/intermediario/avancado)
   **And** cada aula exibe botao para acessar a sala Zoom (link/embed)
   **And** aulas passadas sao visualmente diferenciadas das futuras
   **And** colecao `education_live_classes` no Firestore armazena os dados
2. **Given** uma aula ao vivo em andamento
   **When** o trader clica no botao de acesso
   **Then** Zoom abre em nova aba ou embed na pagina
3. **Given** nenhuma aula programada para a semana
   **When** o trader acessa a grade
   **Then** mensagem "Nenhuma aula programada para esta semana" e exibida

## Tasks / Subtasks

- [x] Implementar backend de aulas ao vivo com filtro por nivel (AC: 1)
  - [x] Criar `education_router.py` com endpoint `GET /api/v1/education/live`
  - [x] Criar `education_service.py` para consultar `education_live_classes`
  - [x] Filtrar por `trader_level` do usuario autenticado
  - [x] Ordenar por dia/horario (semana atual) e marcar aula passada/futura
  - [x] Aplicar RBAC `require_role("trader")`
  - [x] Manter wrapper padrao `{data, meta}`
- [x] Implementar tela `/education/live` com grade semanal (AC: 1)
  - [x] Criar rota em `frontend/src/app/(auth)/education/live/page.tsx`
  - [x] Criar componentes `LiveClassCard` e `WeeklySchedule` em `frontend/src/components/education/`
  - [x] Exibir titulo, professor, categoria, horario, duracao, status temporal
  - [x] Implementar visual distinto para aulas passadas vs futuras
  - [x] Usar skeleton no carregamento
- [x] Implementar acesso Zoom (AC: 2)
  - [x] Exibir CTA "Entrar na Sala"
  - [x] Abrir Zoom em nova aba por padrao (`target="_blank" rel="noopener noreferrer"`)
  - [x] Permitir embed opcional via flag/config sem bloquear entrega do AC
- [x] Implementar estado vazio (AC: 3)
  - [x] Exibir texto literal: "Nenhuma aula programada para esta semana"
  - [x] Garantir renderizacao segura quando lista vier vazia
- [x] Criar testes e validacoes (AC: 1, 2, 3)
  - [x] Backend: testes de filtro por nivel, ordenacao semanal, classificacao passada/futura, RBAC trader
  - [x] Frontend: testes de renderizacao da grade, CTA Zoom e estado vazio
  - [x] Validar acessibilidade minima (WCAG 2.1 A) dos componentes de aulas ao vivo

## Dev Notes

### Contexto do Desenvolvedor

- Story alvo: primeira story do Epic 3 (educacao). Nao depende de story anterior do mesmo epic para comecar.
- Repositorio atual ainda nao possui `education_router.py` nem `education_service.py`; esta story abre o dominio de educacao no backend.
- Frontend atual tem dashboard/auth/onboarding; rota `/education/live` ainda nao existe e deve ser adicionada no grupo `(auth)`.

### Technical Requirements

- Endpoint sugerido: `GET /api/v1/education/live?week_start=YYYY-MM-DD` (opcional, default semana atual).
- Contrato de resposta sugerido (`data`):
  - `week_start`: string ISO date
  - `week_end`: string ISO date
  - `classes`: lista ordenada
  - item de `classes`:
    - `id`, `title`, `professor`, `category`, `zoom_link`, `scheduled_at`, `duration_minutes`, `trader_level`
    - `is_past`: boolean
    - `is_live_now`: boolean
- Regra de nivel para MVP: mostrar conteudo do nivel do trader e inferior (conforme diretriz de Epic 3.4).
- Se usuario nao tiver nivel definido, fallback seguro: `iniciante`.

### Architecture Compliance

- Backend:
  - Criar `backend/app/api/v1/education_router.py`
  - Criar `backend/app/services/education_service.py`
  - Registrar router em `backend/app/main.py`
  - Autorizacao via `require_role` em `backend/app/api/deps.py`
- Frontend:
  - Rota em `frontend/src/app/(auth)/education/live/page.tsx`
  - Componentes em `frontend/src/components/education/`
  - Reuso de componentes `ui/*` (Card, Badge, Button, Skeleton)
- Regras obrigatorias:
  - Frontend nao escreve direto no Firestore
  - API usa wrapper padrao de resposta
  - Campos backend em `snake_case`; frontend normaliza para `camelCase` quando aplicavel

### Library/Framework Requirements

- Frontend baseline do repo:
  - `next@16.0.10`, `react@19.2.0`, `firebase@12.10.0`, `zustand@5.0.11`
- Backend baseline do repo:
  - `fastapi==0.135.0`, `pydantic==2.11.7`, `firebase-admin==7.1.0`, `pytest==8.4.1`
- Nao introduzir novas dependencias para esta story sem aprovacao.
- Zoom nesta story: link/embed, sem adocao de SDK novo obrigatorio.

### File Structure Requirements

- Backend (novos/alterados):
  - `backend/app/api/v1/education_router.py` (novo)
  - `backend/app/services/education_service.py` (novo)
  - `backend/app/main.py` (registrar router)
  - `backend/tests/api/test_education_live.py` (novo)
  - `backend/tests/services/test_education_service.py` (novo)
- Frontend (novos/alterados):
  - `frontend/src/app/(auth)/education/live/page.tsx` (novo)
  - `frontend/src/components/education/LiveClassCard.tsx` (novo)
  - `frontend/src/components/education/WeeklySchedule.tsx` (novo)
  - `frontend/src/components/education/LiveClassCard.test.tsx` (novo)
  - `frontend/src/components/education/WeeklySchedule.test.tsx` (novo)

### Testing Requirements

- Backend:
  - Deve retornar apenas aulas permitidas para nivel do trader
  - Deve retornar ordenacao cronologica por semana
  - Deve calcular `is_past` e `is_live_now` corretamente
  - Deve negar acesso para role fora de trader (403)
- Frontend:
  - Renderiza grade semanal com dados essenciais da aula
  - Botao Zoom abre em nova aba com atributos seguros
  - Estado vazio com mensagem literal do AC
  - Diferenciacao visual para aula passada
- Validacao final:
  - `pytest` backend sem regressao
  - `npm test` frontend sem regressao
  - `npm run lint` e `npm run type-check`

### Git Intelligence Summary

- Commits recentes mostram foco forte em dashboard/trader UI e polimento visual.
- Implicacao para esta story:
  - manter padrao visual existente no frontend
  - evitar quebrar layout `(auth)` e componentes do dashboard
  - seguir convencoes de testes ja usadas em `frontend/src/components/dashboard/*.test.tsx`

### Latest Tech Information

- Esta story usa stack ja fixada no repositrio; seguir versoes pinadas locais para evitar drift.
- Zoom requirement no PRD/Epics e de link/embed para aula ao vivo; implementacao por link em nova aba satisfaz AC e reduz risco tecnico.
- Panda Video nao entra nesta story (escopo da 3.2).

### Project Context Reference

- `project-context.md` nao encontrado.
- Referencias principais usadas para esta story:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 3 / Story 3.1)
  - `_bmad-output/planning-artifacts/prd.md` (FR25, FR27, FR29, FR30)
  - `_bmad-output/planning-artifacts/architecture.md` (boundaries backend/frontend, wrappers, RBAC)
  - `_bmad-output/planning-artifacts/ux-design-specification.md` (LiveClassCard, WeeklySchedule, empty/loading states)

### Story Completion Status

- Story criada com contexto completo para execucao do `dev-story`.
- Status alvo apos criacao: `ready-for-dev`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-3.1-Grade-Semanal-e-Aulas-ao-Vivo-via-Zoom]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#EducationSection]
- [Source: backend/requirements.txt]
- [Source: frontend/package.json]

## Project Structure Notes

- Alinhamento com estrutura atual do repo:
  - backend usa routers em `app/api/v1` e services em `app/services`
  - frontend usa App Router com grupos `(auth)/(admin)/(operator)`
- Variancia proposital:
  - arquitetura alvo cita `frontend/src/app/(auth)/education/*`, mas ainda inexistente no codigo atual; esta story inaugura esse namespace.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex (bmad-agent-bmm-dev)

### Debug Log References

- Workflow executado: `dev-story` na story `3-1-grade-semanal-e-aulas-ao-vivo-via-zoom`.
- RED backend: `.venv/bin/pytest -q backend/tests/services/test_education_service.py backend/tests/api/test_education_live.py` (falha inicial esperada por modulo ausente).
- GREEN backend: `.venv/bin/pytest -q backend/tests/services/test_education_service.py backend/tests/api/test_education_live.py`.
- Regressao backend: `.venv/bin/pytest -q backend/tests` (55 passed).
- Testes frontend: `npm test -- src/components/education/LiveClassCard.test.tsx src/components/education/WeeklySchedule.test.tsx`.
- Regressao frontend: `npm test` (10 files, 41 tests).
- Qualidade frontend: `npm run lint` e `npm run type-check`.

### Completion Notes List

- Endpoint `GET /api/v1/education/live` implementado com RBAC trader e wrapper padrao `{data, meta}`.
- `EducationService` criado para resolver semana, nivel do trader (com fallback), filtro por nivel e ordenacao cronologica.
- Flags `is_past` e `is_live_now` implementadas com base em `scheduled_at` + `duration_minutes`.
- Pagina `/education/live` implementada com fetch da API, faixa semanal e timeline por dia.
- Componentes `LiveClassCard` e `WeeklySchedule` implementados com CTA Zoom em nova aba e estado vazio literal do AC.
- Testes backend/frontend adicionados e toda regressao executada sem falhas.

### File List

- _bmad-output/implementation-artifacts/3-1-grade-semanal-e-aulas-ao-vivo-via-zoom.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/app/api/v1/education_router.py
- backend/app/main.py
- backend/app/services/education_service.py
- backend/tests/api/test_education_live.py
- backend/tests/services/test_education_service.py
- frontend/src/app/(auth)/education/live/page.tsx
- frontend/src/components/education/LiveClassCard.test.tsx
- frontend/src/components/education/LiveClassCard.tsx
- frontend/src/components/education/WeeklySchedule.test.tsx
- frontend/src/components/education/WeeklySchedule.tsx

## Change Log

- 2026-03-07: Story criada com contexto tecnico completo e status `ready-for-dev`.
- 2026-03-07: Implementacao concluida (backend + frontend + testes), status atualizado para `review`.
