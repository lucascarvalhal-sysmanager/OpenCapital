# Story 7.1: Dashboard de Metricas de Negocio

Status: done

## Story

As a admin,
I want visualizar metricas de negocio em tempo real,
so that eu acompanhe a saude da plataforma e tome decisoes baseadas em dados.

## Acceptance Criteria

1. **Given** um admin autenticado em `/admin/metrics` **When** o admin acessa o dashboard **Then** metricas sao exibidas: MRR, churn mensal, total de assinantes ativos, DAU/MAU, engajamento **And** graficos de evolucao temporal para cada metrica principal **And** dados calculados a partir de colecoes Firestore (users, subscriptions, xp_events) **And** dashboard carrega em < 3s **And** skeleton loading durante carregamento

2. **Given** dados de metricas disponiveis **When** o admin filtra por periodo (7d, 30d, 90d, ytd) **Then** metricas sao recalculadas para o periodo selecionado **And** comparativo com periodo anterior e exibido (ex: churn este mes vs mes passado)

## Tasks / Subtasks

- [x] Task 1: Backend - Criar admin_metrics_service.py (AC: #1, #2)
  - [x] 1.1 Criar service com metodos para calcular metricas a partir do Firestore
  - [x] 1.2 Metrica MRR: contar usuarios com subscription status=active, multiplicar por valor da assinatura (R$299)
  - [x] 1.3 Metrica Churn: usuarios que cancelaram no periodo / total ativos no inicio do periodo
  - [x] 1.4 Metrica Assinantes Ativos: count de users com subscription status=active
  - [x] 1.5 Metrica DAU: usuarios unicos com xp_events no dia (proxy de atividade)
  - [x] 1.6 Metrica MAU: usuarios unicos com xp_events nos ultimos 30 dias
  - [x] 1.7 Metrica Engajamento: DAU/MAU ratio
  - [x] 1.8 Suportar filtro por periodo (7d, 30d, 90d, ytd) com comparativo periodo anterior
  - [x] 1.9 Retornar series temporais para graficos (dados agrupados por dia/semana conforme periodo)

- [x] Task 2: Backend - Criar admin_metrics_router.py (AC: #1, #2)
  - [x] 2.1 Endpoint GET /api/v1/admin/metrics com query param period (7d, 30d, 90d, ytd)
  - [x] 2.2 Proteger com require_role("admin")
  - [x] 2.3 Criar schemas Pydantic para response (MetricsResponse, MetricValue, TimeSeriesPoint)
  - [x] 2.4 Registrar router em main.py

- [x] Task 3: Frontend - Criar pagina /admin/metrics (AC: #1, #2)
  - [x] 3.1 Criar page.tsx em frontend/src/app/(admin)/admin/metrics/
  - [x] 3.2 Cards de metricas no topo: MRR, Churn, Assinantes, DAU/MAU, Engajamento
  - [x] 3.3 Cada card mostra valor atual + variacao vs periodo anterior (seta verde/vermelha + %)
  - [x] 3.4 Seletor de periodo (7d, 30d, 90d, ytd)
  - [x] 3.5 Graficos de evolucao temporal (usar recharts - ja existe como dependencia do shadcn/ui charts)
  - [x] 3.6 Skeleton loading durante carregamento
  - [x] 3.7 Estado vazio se nao ha dados suficientes

- [x] Task 4: Atualizar pagina admin principal (AC: #1)
  - [x] 4.1 Adicionar card "Metricas" em /admin/page.tsx com link para /admin/metrics

- [x] Task 5: Testes (AC: #1, #2)
  - [x] 5.1 Testes unitarios do admin_metrics_service (mock Firestore)
  - [x] 5.2 Testes do router (autorizacao admin, response format)

## Dev Notes

### Fontes de Dados no Firestore

As metricas sao derivadas das colecoes existentes:

- **MRR**: `users` collection — filtrar por campo `subscription_status == "active"`. MRR = count * 299 (valor fixo da assinatura Hotmart)
- **Churn**: Comparar users que tinham `subscription_status == "active"` no inicio do periodo vs users que agora tem status cancelado/expirado. Dados de subscription vem dos webhooks Hotmart processados em `users/{userId}/subscriptions`
- **Assinantes Ativos**: Count simples de `users` com `subscription_status == "active"`
- **DAU**: Usuarios unicos com documentos em subcollection `xp_events` no dia corrente (proxy — toda acao gera XP)
- **MAU**: Usuarios unicos com `xp_events` nos ultimos 30 dias
- **DAU/MAU**: Ratio simples

**IMPORTANTE**: Os campos de user no Firestore usam snake_case no backend. Verificar os campos reais consultando `user_service.py` e `auth_service.py` para os nomes exatos dos campos de subscription.

### Patterns do Projeto a Seguir

**Backend:**
- Router: seguir padrao de `admin_gamification_router.py` — usar `require_role("admin")` como dependency
- Service: seguir padrao de `admin_audit_logs_service.py` — instanciar `firestore.client()` via `firebase.py`
- Response: usar `success_response(data, request_id=request_id)` de `core/response.py`
- Schemas: criar em `backend/app/schemas/admin_metrics.py` com Pydantic BaseModel
- Registrar router em `main.py` seguindo padrao existente: `app.include_router(admin_metrics_router.router)`

**Frontend:**
- Pagina: criar em `frontend/src/app/(admin)/admin/metrics/page.tsx`
- Componentes UI: reusar `Card`, `CardHeader`, `CardTitle`, `CardContent` de `@/components/ui/card`
- API calls: usar `apiRequest<T>()` de `@/lib/api-client.ts`
- Layout: seguir padrao `<main className="mx-auto max-w-6xl space-y-4 p-6">`
- Estado: useState + useCallback + useEffect (padrao de todas as admin pages)
- Skeleton: usar componente de loading consistente com resto da app

### Graficos

- Usar `recharts` (compativel com shadcn/ui charts) — verificar se ja esta em package.json, senao instalar
- Graficos de linha para series temporais (MRR, Assinantes ao longo do tempo)
- Evitar graficos complexos — manter simples e legivel

### Alertas Visuais (Preview para Story 7.3)

- NAO implementar alertas nesta story — apenas exibir metricas e graficos
- Story 7.3 adicionara alertas visuais quando limites criticos forem atingidos (churn > 5%, DAU/MAU < 40%)
- Estruturar o codigo de forma que seja facil adicionar badges/alertas nos cards posteriormente

### Project Structure Notes

- Backend router: `backend/app/api/v1/admin_metrics_router.py`
- Backend service: `backend/app/services/admin_metrics_service.py`
- Backend schemas: `backend/app/schemas/admin_metrics.py`
- Frontend page: `frontend/src/app/(admin)/admin/metrics/page.tsx`
- Nenhum conflito com estrutura existente — path `/admin/metrics` e novo

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 7 - Story 7.1]
- [Source: _bmad-output/planning-artifacts/prd.md#FR44 - Dashboard de metricas]
- [Source: _bmad-output/planning-artifacts/architecture.md#Modelo de dados - colecoes Firestore]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#MetricsDashboard]
- [Source: frontend/src/app/(admin)/admin/page.tsx - Admin landing page pattern]
- [Source: backend/app/api/v1/admin_gamification_router.py - Admin router pattern]
- [Source: backend/app/services/admin_audit_logs_service.py - Admin service pattern]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Story 7.1 was already fully implemented in a previous session
- Backend: AdminMetricsService with get_metrics() — calculates MRR, churn, active subscribers, DAU, MAU, engagement from Firestore
- Backend: AdminMetricsRouter with GET /api/v1/admin/metrics?period= protected by require_role("admin")
- Backend: Pydantic schemas in admin_metrics.py
- Frontend: /admin/metrics page with AdminPageShell, 6 metric cards (MRR, Churn, Assinantes, DAU, MAU, Engajamento), period selector (7d/30d/90d/ytd), recharts line charts, skeleton loading
- Frontend: "Metricas" card added to admin landing page
- 8 service tests + 6 router tests = 14 tests, all passing
- All tasks verified complete, all ACs satisfied

### File List

- backend/app/services/admin_metrics_service.py (existing)
- backend/app/api/v1/admin_metrics_router.py (existing)
- backend/app/schemas/admin_metrics.py (existing)
- backend/app/main.py (existing - admin_metrics_router registered)
- backend/tests/services/test_admin_metrics_service.py (existing)
- backend/tests/api/test_admin_metrics_router.py (existing)
- frontend/src/app/(admin)/admin/metrics/page.tsx (existing)
- frontend/src/app/(admin)/admin/page.tsx (existing - metrics card added)
