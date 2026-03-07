# Story 2.1: Dashboard Principal - Carteira vs CDI

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want visualizar meu dashboard com comparativo de performance da carteira vs CDI,
so that eu acompanhe se meus investimentos estao superando o benchmark.

## Acceptance Criteria

1. Dado um trader autenticado com dados de operacoes disponiveis, quando acessa `/dashboard`, entao a secao de performance e exibida acima do ecossistema de IAs na tela principal.
2. O dashboard exibe grafico de linha com evolucao da carteira vs CDI no periodo selecionado.
3. Cards de resumo exibem: rentabilidade total, rentabilidade vs CDI (multiplicador) e saldo atual.
4. Filtros de periodo disponiveis: `7d`, `30d`, `90d`, `YTD`, `todos`.
5. Dados do dashboard carregam com atualizacao real-time via Firebase `onSnapshot`.
6. Durante carregamento, skeleton loading e exibido (nunca tela em branco).
7. Tempo de carregamento do dashboard deve permanecer abaixo de 3s (NFR3) em condicoes-alvo.
8. Dado trader sem dados de operacoes, quando acessa o dashboard, entao estado vazio orientativo e exibido e a tela permanece funcional.

## Tasks / Subtasks

- [x] Implementar endpoint backend de performance para dashboard (AC: 1, 2, 3, 4, 8)
- [x] Criar `GET /api/v1/dashboard/performance` em `backend/app/api/v1/dashboard_router.py`
- [x] Retornar serie temporal carteira vs CDI, KPIs de resumo e metadados de periodo/fonte
- [x] Validar filtro de periodo (`7d`, `30d`, `90d`, `ytd`, `all`) com fallback seguro
- [x] Padronizar resposta com wrapper de API (`success_response`/`error_response`)
- [x] Implementar service de agregacao de performance (AC: 2, 3, 4, 8)
- [x] Criar/atualizar `backend/app/services/dashboard_service.py` para agregar operacoes por periodo
- [x] Calcular rentabilidade acumulada, saldo atual e multiplicador vs CDI
- [x] Produzir estado vazio consistente quando nao houver operacoes
- [x] Garantir isolamento por usuario (`user_id`) em todas as consultas (NFR15)
- [x] Integrar atualizacao real-time no frontend com Firebase onSnapshot (AC: 5)
- [x] Criar hook `frontend/src/hooks/use-dashboard.ts` com listener de atualizacao
- [x] Sincronizar onSnapshot com leitura inicial REST (hidratar + atualizar)
- [x] Garantir cleanup adequado do listener para evitar leak
- [x] Construir secao visual de performance no dashboard (AC: 1, 2, 3, 4, 6, 8)
- [x] Criar componente `frontend/src/components/dashboard/PerformanceDashboard.tsx`
- [x] Exibir secao de performance acima do ecossistema de IAs na pagina `frontend/src/app/(auth)/dashboard/page.tsx` (ou rota equivalente)
- [x] Renderizar grafico de linha carteira vs CDI e cards de resumo
- [x] Implementar filtros de periodo e refletir no grafico/KPIs
- [x] Exibir skeleton loading e estado vazio orientativo conforme especificacao UX
- [x] Garantir guardrails de performance e resiliencia (AC: 6, 7, 8)
- [x] Evitar tela em branco em erro/carregamento via fallback visual
- [x] Instrumentar medicao basica de tempo de carregamento para verificacao NFR3
- [x] Testes automatizados backend e frontend (AC: 1-8)
- [x] Backend: testes de contrato e calculo em `backend/tests/api/test_dashboard_performance.py`
- [x] Frontend: testes de renderizacao/estados em `frontend/src/components/dashboard/PerformanceDashboard.test.tsx`
- [x] Frontend: testes de hook/listener em `frontend/src/hooks/use-dashboard.test.ts`
## Dev Notes

### Contexto do Desenvolvedor

- Esta e a primeira story de implementacao do Epic 2 (Dashboard do Trader & Performance) e abre a trilha de visibilidade de resultado para o trader.
- Epic 1 encontra-se com stories em `review`, entao os fundamentos de autenticacao/onboarding e guard de rotas ja existem para suportar o acesso a `/dashboard`.
- A story exige posicionamento de UX explicito: secao de performance deve aparecer acima do ecossistema de IAs na tela principal, reforcando o principio "resultado visivel primeiro".
- O fluxo deve funcionar em dois cenarios: com dados de operacoes (grafico + KPIs) e sem dados (estado vazio orientativo, sem quebrar dashboard).
- O carregamento nao pode exibir tela em branco; usar skeleton em estrutura equivalente ao layout final.
- Recomendacao de implementacao incremental:
- contrato backend de performance
- componente de UI com dados mockados/shape final
- integracao REST + onSnapshot
- testes e verificacao de performance (NFR3)

### Previous Story Intelligence

- Story 1.6 consolidou padroes de:
- response wrapper padronizado (`success_response`/`error_response`)
- idempotencia e logs estruturados no backend
- guard de rotas no frontend em Next 16
- boundaries de camadas (router -> service -> infra)
- Esses padroes devem ser preservados sem excecao na 2.1 para evitar regressao de arquitetura.
- Historico recente de commits indica foco em:
- design system e componentes frontend (`feat(frontend): implement OpenCapital design system...`)
- robustez de onboarding (`feat(onboarding): implement assessment wizard...`)
- estabilidade de bootstrap Firebase no frontend (`fix(frontend): guard firebase init during prerender`)
- Implicacao pratica: para dashboard real-time, evitar inicializacao indevida de SDK em contexto de prerender/SSR e manter separacao client/server.

### Git Intelligence Summary

- Ultimos commits observados:
- `4d90e37` feat(frontend): design system OpenCapital + correcoes de redirect auth
- `35ae8db` feat(onboarding): wizard de assessment + classificacao de perfil
- `7b25616` feat(onboarding): consentimento de termos + gate de onboarding
- `1b16679` fix(frontend): protecao de init Firebase no prerender
- `d038fde` chore(ci): ajustes de variaveis por ambiente
- Diretrizes derivadas:
- reaproveitar componentes/padroes de layout existentes para dashboard
- nao reintroduzir acoplamento de auth/redirect no componente de performance
- manter observabilidade minima para depuracao de latencia de carregamento
### Requisitos Tecnicos

- API backend obrigatoria para dashboard de performance:
- `GET /api/v1/dashboard/performance?period=7d|30d|90d|ytd|all`
- resposta padronizada com:
- `kpis`: `total_return_pct`, `vs_cdi_multiple`, `current_balance`
- `series`: pontos temporais de `portfolio` e `cdi`
- `period`: periodo aplicado
- `updated_at`: timestamp da ultima atualizacao consolidada
- Regras de calculo minimas:
- rentabilidade carteira no periodo com base em operacoes consolidadas do usuario
- benchmark CDI no mesmo periodo para comparativo
- multiplicador `vs_cdi_multiple = portfolio_return / cdi_return` com tratamento de divisor zero
- Campos monetarios em centavos (backend) com formatacao BRL no frontend
- Datas em ISO-8601 com timezone
- Isolamento de dados:
- toda consulta de operacoes deve filtrar por `user_id` autenticado
- nunca agregar dados cruzados entre traders
- Real-time:
- leitura inicial via endpoint REST para primeira pintura consistente
- atualizacao incremental via Firebase `onSnapshot` em fonte definida para dashboard
- listener deve ser cancelado em unmount/troca de filtro para evitar leak/double subscription
- Estados de interface obrigatorios:
- `loading`: skeleton estrutural
- `ready`: grafico + cards + filtros
- `empty`: mensagem orientativa quando sem dados
- `error`: fallback visual sem tela em branco
- Performance NFR3:
- alvo de carregamento funcional do dashboard < 3s em ambiente de referencia do projeto
- medir tempo de carregamento do modulo de performance (client timing ou equivalente) para verificacao objetiva
### Conformidade Arquitetural

- Seguir boundaries definidos:
- Router HTTP em `backend/app/api/v1/dashboard_router.py`
- Logica de negocio em `backend/app/services/dashboard_service.py`
- Acesso Firestore somente no backend via Firebase Admin SDK
- Wrapper de resposta API obrigatorio em todos os retornos:
- sucesso: `{data, meta}`
- erro: `{error, meta}`
- Naming conventions obrigatorias:
- backend/api/firestore em `snake_case`
- frontend/typescript em `camelCase` (com transformacao de borda quando aplicavel)
- Frontend NUNCA escreve diretamente no Firestore para este modulo.
- leituras real-time via Firebase JS SDK sao permitidas para dashboard
- mutacoes/cargas de dados operacionais seguem backend API
- Estado no frontend:
- TanStack Query para server-state via REST
- Firebase `onSnapshot` para updates real-time
- Zustand apenas para estado de UI/local (nao para cache de dados de performance)
- Error boundaries:
- garantir isolamento de falhas no modulo de dashboard sem derrubar pagina inteira
- Logging:
- manter logs estruturados no backend para diagnostico de agregacao/performance
### Requisitos de Bibliotecas e Frameworks

- Frontend (Next.js 16 + React 19):
- implementar dashboard em componentes client quando houver uso de hooks (`useEffect`, `useMemo`, listeners)
- evitar dependencia de dados dinâmicos no SSR para o grafico de performance desta story
- Firebase JS SDK:
- usar `onSnapshot` para atualizacao real-time de fonte de dashboard conforme padrao do projeto
- garantir unsubscribe no cleanup do hook
- evitar inicializacao duplicada do app Firebase (respeitar bootstrap existente)
- TanStack Query v5:
- usar query para carregamento inicial REST de performance
- configurar stale/refetch de forma conservadora para nao conflitar com real-time listener
- UI e graficos:
- usar stack de componentes existente do projeto (shadcn/ui + bibliotecas de chart ja adotadas)
- skeleton obrigatorio durante `loading`
- Backend FastAPI + Pydantic v2:
- schemas de request/response tipados
- validacao estrita de parametro `period`
- manter endpoint sob router versionado `/api/v1/`
- Firebase Admin SDK (backend):
- consultas e agregacoes com filtros por `user_id`
- nenhum bypass de regras de negocio em camada de router
### Requisitos de Estrutura de Arquivos

- Backend (novos/ajustes esperados):
- `backend/app/api/v1/dashboard_router.py` (novo router de performance ou extensao de router existente)
- `backend/app/services/dashboard_service.py` (novo service de agregacao de carteira vs CDI)
- `backend/app/schemas/dashboard.py` (schemas de resposta se o projeto separar schemas por dominio)
- `backend/app/api/v1/router.py` (inclusao do router de dashboard, se necessario)
- Frontend (novos/ajustes esperados):
- `frontend/src/components/dashboard/PerformanceDashboard.tsx`
- `frontend/src/hooks/use-dashboard.ts`
- `frontend/src/app/(auth)/dashboard/page.tsx` (ou rota equivalente ja adotada no projeto)
- `frontend/src/lib/dashboard.ts` (helpers de transformacao/formatacao, se necessario)
- Testes:
- `backend/tests/api/test_dashboard_performance.py`
- `frontend/src/components/dashboard/PerformanceDashboard.test.tsx`
- `frontend/src/hooks/use-dashboard.test.ts`
- Atualizacoes transversais (se necessario):
- tipos compartilhados de API em `frontend/src/types/api.ts` ou `frontend/src/types/dashboard.ts`
- ajustes de indexacao Firestore em `firebase/firestore.indexes.json` caso consultas compostas exijam
### Requisitos de Testes

- Backend:
- validar contrato de `GET /api/v1/dashboard/performance` para todos os periodos suportados
- validar isolamento por `user_id` (usuario nao acessa dados de outro)
- validar estado vazio sem operacoes
- validar calculo de KPIs e serie temporal (incluindo divisor zero no multiplicador vs CDI)
- validar erros de parametro invalido em `period`
- Frontend:
- renderizar skeleton durante loading sem tela em branco
- renderizar estado `ready` com grafico + KPIs + filtros
- renderizar estado vazio orientativo
- validar mudanca de periodo e refresh de dados
- validar integracao do listener real-time com cleanup de subscription
- Regressao:
- manter navegacao e guards existentes de auth/onboarding sem impacto
- garantir que dashboard continua funcional em condicao de erro de API/listener (fallback visual)

### Latest Tech Information

- Next.js 16:
- `middleware` foi renomeado para `proxy`; novos guards/request interception devem seguir convencao `proxy.ts`
- evitar uso de proxy para logica pesada de dados; manter foco em redirects/rewrite/controle de acesso
- Firebase Firestore:
- `onSnapshot` permanece abordagem recomendada para listeners real-time no cliente web
- listeners devem sempre liberar subscription no cleanup
- TanStack Query v5:
- manter uso para carga inicial/caching de dados REST; combinar com real-time listener sem duplicar fonte da verdade
- FastAPI + Pydantic v2:
- validacao de parametros por schema e tipos fortes para reduzir ambiguidade no contrato da API

### Project Context Reference

- Nenhum arquivo `project-context.md` foi encontrado no workspace.
- Contexto utilizado para esta story:
- `_bmad-output/planning-artifacts/epics.md` (Epic 2 / Story 2.1)
- `_bmad-output/planning-artifacts/prd.md` (FR20, NFR3 e escopo de dashboard)
- `_bmad-output/planning-artifacts/architecture.md` (boundaries, stack, naming, real-time pattern)
- `_bmad-output/planning-artifacts/ux-design-specification.md` (principio "resultado visivel primeiro", skeleton e estados)
- `_bmad-output/implementation-artifacts/1-6-assessment-de-nivel-e-configuracao-do-ambiente.md` (padroes de story/contexto)
- `git log -n 5` para inteligencia de implementacao recente

### Story Completion Status

- Status final da story: `review`
- Nota de conclusao: implementacao da Story 2.1 concluida com backend, frontend, real-time listener e suite de testes/lint/type-check/build validados.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-2-Dashboard-do-Trader--Performance]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/prd.md#Non-Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#Requirements-to-Structure-Mapping]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#PerformanceDashboard]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Loading--Empty-States]
- [Source: https://nextjs.org/docs/app/getting-started/proxy]
- [Source: https://nextjs.org/docs/messages/middleware-to-proxy]
- [Source: https://firebase.google.com/docs/firestore/query-data/listen]
- [Source: https://tanstack.com/query/latest/docs/framework/react/overview]
- [Source: https://fastapi.tiangolo.com/]
- [Source: https://docs.pydantic.dev/latest/]
## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- Story implementada via workflow `bmad-bmm-dev-story`
- Backend tests: `../.venv/bin/pytest -q`
- Frontend tests: `npm test`
- Frontend lint/type-check: `npm run lint && npm run type-check`
- Frontend build: `npm run build`

### Completion Notes List

- Implementado endpoint `GET /api/v1/dashboard/performance` com filtro de periodo e wrapper padronizado.
- Implementado `DashboardService` com agregacao de operacoes por usuario, serie carteira vs CDI e estado vazio.
- Integrada secao visual de performance acima do ecossistema de IAs em `/dashboard`, incluindo filtros, KPIs, grafico e fallbacks de erro/loading.
- Implementado hook `useDashboard` com carga inicial REST, listener real-time via Firestore `onSnapshot` e medicao basica de tempo de carregamento.
- Adicionados testes backend de contrato/calculo e testes frontend de componente/hook.
- Validacoes executadas com sucesso: backend pytest, frontend vitest, eslint, type-check e next build.

### File List

- _bmad-output/implementation-artifacts/2-1-dashboard-principal-carteira-vs-cdi.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/app/api/v1/dashboard_router.py
- backend/app/main.py
- backend/app/services/dashboard_service.py
- backend/tests/api/test_dashboard_performance.py
- frontend/src/app/(auth)/dashboard/page.tsx
- frontend/src/components/dashboard/PerformanceDashboard.tsx
- frontend/src/components/dashboard/PerformanceDashboard.test.tsx
- frontend/src/hooks/use-dashboard.ts
- frontend/src/hooks/use-dashboard.test.ts
- frontend/src/lib/dashboard.ts
- frontend/src/lib/firebase.ts
- frontend/vitest.config.ts

## Change Log

- 2026-03-07: Story 2.1 implementada end-to-end (backend + frontend + testes + validacoes) e atualizada para `review`.
