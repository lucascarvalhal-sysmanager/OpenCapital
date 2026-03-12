# Story 7.3: Alertas de Metricas Criticas

Status: review

## Story

As a admin,
I want receber alertas quando metricas atingem limites criticos,
so that eu possa agir rapidamente antes que problemas escalonem.

## Acceptance Criteria

1. **Given** metricas configuradas com limites criticos **When** churn mensal ultrapassa 5% **Then** alerta visual e exibido no dashboard admin com destaque vermelho **And** detalhes do alerta incluem: metrica, valor atual, limite, tendencia

2. **Given** outras metricas com limites **When** DAU/MAU cai abaixo de 40% ou MRR cai abaixo do target **Then** alertas correspondentes sao exibidos

3. **Given** um admin visualizando alertas **When** o admin acessa a secao de alertas **Then** historico de alertas disparados e exibido com timestamps **And** admin pode marcar alertas como "tratados" **And** limites de alerta sao configuraveis pelo admin

## Tasks / Subtasks

- [x] Task 1: Backend - Adicionar alertas ao admin_metrics_service.py (AC: #1, #2)
  - [x] 1.1 Criar modelo de dados AlertThreshold com campos: metric_key, operator (gt/lt), threshold_value, severity (warning/critical), message_template
  - [x] 1.2 Definir thresholds default: churn > 5% (critical), engagement < 40% (warning), mrr change_pct < -10% (critical)
  - [x] 1.3 Metodo evaluate_alerts(metrics: MetricsResponse) → lista de alertas ativos com: metric, current_value, threshold, severity, message, triggered_at
  - [x] 1.4 Incluir campo `alerts` no response de GET /api/v1/admin/metrics (lista de alertas avaliados)

- [x] Task 2: Backend - Persistencia e historico de alertas (AC: #3)
  - [x] 2.1 Colecao Firestore `admin_alerts` com docs: {id, metric_key, severity, value, threshold, message, triggered_at, acknowledged_by, acknowledged_at, status: "active"|"acknowledged"}
  - [x] 2.2 Metodo save_alert(alert) — persiste novo alerta se nao existe alerta ativo duplicado (mesma metric_key) nas ultimas 24h
  - [x] 2.3 Metodo list_alerts(page, page_size, status_filter) — lista historico com paginacao
  - [x] 2.4 Metodo acknowledge_alert(alert_id, admin_uid) — marca como tratado

- [x] Task 3: Backend - Configuracao de thresholds pelo admin (AC: #3)
  - [x] 3.1 Colecao Firestore `admin_alert_config` com doc unico "thresholds" contendo mapa de metric_key → {operator, value, severity, enabled}
  - [x] 3.2 Metodo get_thresholds() — retorna config salva ou defaults
  - [x] 3.3 Metodo update_thresholds(thresholds) — salva config customizada

- [x] Task 4: Backend - Router endpoints para alertas (AC: #1, #2, #3)
  - [x] 4.1 GET /api/v1/admin/alerts — lista historico de alertas com query params: page, page_size, status (active|acknowledged|all)
  - [x] 4.2 PATCH /api/v1/admin/alerts/{alert_id}/acknowledge — marca alerta como tratado
  - [x] 4.3 GET /api/v1/admin/alerts/config — retorna thresholds atuais
  - [x] 4.4 PUT /api/v1/admin/alerts/config — atualiza thresholds
  - [x] 4.5 Proteger todos com require_role("admin")
  - [x] 4.6 Criar schemas Pydantic: AlertResponse, AlertConfigResponse, AlertConfigPayload
  - [x] 4.7 Registrar router em main.py

- [x] Task 5: Frontend - Alertas visuais no dashboard de metricas (AC: #1, #2)
  - [x] 5.1 Modificar /admin/metrics/page.tsx para exibir badges de alerta nos metric cards quando threshold e ultrapassado
  - [x] 5.2 Banner de alerta no topo da pagina quando ha alertas criticos ativos (usar role="alert" para acessibilidade)
  - [x] 5.3 Destaque visual: borda vermelha/amarela no card, icone AlertTriangle, pulse animation sutil
  - [x] 5.4 Tooltip ou section expandivel com: valor atual, limite configurado, recomendacao de acao

- [x] Task 6: Frontend - Pagina de historico e config de alertas (AC: #3)
  - [x] 6.1 Criar page.tsx em frontend/src/app/(admin)/admin/alerts/page.tsx usando AdminPageShell
  - [x] 6.2 Secao superior: cards de alertas ativos (criticos primeiro, depois warnings)
  - [x] 6.3 Cada card de alerta: metrica, valor, threshold, severity badge, timestamp, botao "Marcar como tratado"
  - [x] 6.4 Secao inferior: tabela/lista de historico de alertas com filtro por status (ativos/tratados/todos)
  - [x] 6.5 Dialog de configuracao de thresholds: form com inputs para cada metrica (valor limite, operador, habilitado/desabilitado)
  - [x] 6.6 Skeleton loading durante carregamento

- [x] Task 7: Frontend - Indicador de alertas no Centro de Controle admin (AC: #1)
  - [x] 7.1 Adicionar modulo "Alertas" na constante MODULES do /admin/page.tsx
  - [x] 7.2 Badge com contagem de alertas ativos no metrics strip do Centro de Controle
  - [x] 7.3 Indicador visual (dot vermelho) no card "Metricas Detalhadas" quando ha alertas criticos

- [x] Task 8: Testes (AC: #1, #2, #3)
  - [x] 8.1 Testes unitarios do evaluate_alerts — verifica disparo correto para cada threshold
  - [x] 8.2 Testes de save_alert — verifica deduplicacao de alertas nas 24h
  - [x] 8.3 Testes do acknowledge_alert — verifica atualizacao de status
  - [x] 8.4 Testes do router — autorizacao admin, CRUD alertas, config thresholds
  - [x] 8.5 Teste do admin/metrics response incluindo campo alerts

## Dev Notes

### Estrategia de Implementacao

Story 7.3 adiciona alertas **em cima** da infraestrutura de metricas existente (Story 7.1). A abordagem e:
1. Avaliar alertas no momento do calculo de metricas (inline, sem job separado)
2. Persistir alertas no Firestore para historico
3. Exibir alertas inline nos cards de metricas existentes + pagina dedicada

### Thresholds Default

| Metrica | Operador | Valor | Severity | Mensagem |
|---------|----------|-------|----------|----------|
| churn | > | 0.05 (5%) | critical | "Churn acima de 5% — investigar cancelamentos" |
| engagement | < | 0.40 (40%) | warning | "Engajamento abaixo de 40% — revisar ativacoes" |
| mrr (change_pct) | < | -10.0 | critical | "MRR caiu mais de 10% — verificar receita" |
| active_subscribers (change_pct) | < | -15.0 | warning | "Assinantes caiu mais de 15% — revisar retencao" |

### Firestore Collections

**`admin_alerts`** (nova):
```
{
  id: string (auto-generated),
  metric_key: string ("churn" | "engagement" | "mrr" | "active_subscribers"),
  severity: string ("warning" | "critical"),
  current_value: float,
  threshold_value: float,
  operator: string ("gt" | "lt"),
  message: string,
  triggered_at: ISO timestamp,
  status: string ("active" | "acknowledged"),
  acknowledged_by: string | null (admin uid),
  acknowledged_at: ISO timestamp | null
}
```

**`admin_alert_config`** (nova):
```
doc "thresholds":
{
  churn: { operator: "gt", value: 0.05, severity: "critical", enabled: true },
  engagement: { operator: "lt", value: 0.40, severity: "warning", enabled: true },
  mrr_change: { operator: "lt", value: -10.0, severity: "critical", enabled: true },
  subscribers_change: { operator: "lt", value: -15.0, severity: "warning", enabled: true }
}
```

### Integracao com Metricas Existentes

O `admin_metrics_service.py` ja calcula todas as metricas necessarias. A avaliacao de alertas deve:
1. Receber o `MetricsResponse` ja calculado
2. Carregar thresholds do Firestore (ou usar defaults)
3. Comparar cada metrica com seu threshold
4. Retornar lista de alertas ativos
5. Persistir novos alertas (com deduplicacao por metric_key nas ultimas 24h)

**Adicionar ao MetricsResponse:**
```python
class AlertItem(BaseModel):
    metric_key: str
    severity: str  # "warning" | "critical"
    current_value: float
    threshold_value: float
    message: str

class MetricsResponse(BaseModel):
    # ... campos existentes ...
    alerts: list[AlertItem] = []
```

### Patterns do Projeto a Seguir

**Backend:**
- Router: seguir `admin_metrics_router.py` — usar `require_role("admin")`, `success_response(data, request_id=request_id)`
- Service: pode ser `admin_alerts_service.py` separado ou metodos adicionais no `admin_metrics_service.py` — preferir service separado para SRP
- `__init__` do service: `self.db = db_client or firestore.client(app=get_firebase_app())`
- Schemas: criar em `backend/app/schemas/admin_alerts.py`
- Registrar em `main.py`: `from app.api.v1 import admin_alerts_router` + `app.include_router(admin_alerts_router.router)`

**Frontend:**
- Pagina alertas: usar `AdminPageShell` com overline="Central de", title="Alertas", titleAccent="Criticos", icon=AlertTriangle
- API calls: `apiRequest<T>()` de `@/lib/api-client.ts`
- Componentes: reusar Card, Badge, Button, Dialog de `@/components/ui/*`
- Acessibilidade: usar `role="alert"` em containers de alertas criticos
- Estilo alertas: `border-red-500/40 bg-red-500/5` (critical), `border-amber-500/40 bg-amber-500/5` (warning)
- Animacao: `animate-pulse` sutil no badge/dot de alerta ativo

### Modificacoes em Arquivos Existentes

1. **`backend/app/schemas/admin_metrics.py`** — adicionar campo `alerts: list[AlertItem]` ao MetricsResponse
2. **`backend/app/services/admin_metrics_service.py`** — chamar evaluate_alerts apos calculo de metricas
3. **`backend/app/main.py`** — registrar admin_alerts_router
4. **`frontend/src/app/(admin)/admin/metrics/page.tsx`** — adicionar badges/banners de alerta nos metric cards
5. **`frontend/src/app/(admin)/admin/page.tsx`** — adicionar modulo "Alertas" e indicador no metrics strip

### Seguranca

- Todos endpoints protegidos com `require_role("admin")`
- Validar metric_key contra lista fixa de metricas suportadas
- Validar threshold values (numeros positivos para gt, negativos para lt onde apropriado)
- Log de acknowledge com admin uid e timestamp

### UX Notes

- Do UX spec: "Destaque visual + recomendacao de acao" quando limite critico atingido
- Alertas nao devem causar panico — usar linguagem neutra e profissional
- Alertas criticos: borda vermelha, icone AlertTriangle, badge "Critico"
- Alertas warning: borda amarela, icone AlertTriangle, badge "Atencao"
- Tooltip com acao recomendada (ex: "Investigar cancelamentos recentes")

### Project Structure Notes

- Backend router: `backend/app/api/v1/admin_alerts_router.py` (novo)
- Backend service: `backend/app/services/admin_alerts_service.py` (novo)
- Backend schemas: `backend/app/schemas/admin_alerts.py` (novo)
- Frontend page: `frontend/src/app/(admin)/admin/alerts/page.tsx` (novo)
- Modificacoes: admin_metrics_service.py, admin_metrics.py, metrics/page.tsx, admin/page.tsx, main.py
- Nenhum conflito com estrutura existente — path `/admin/alerts` e novo

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 7 - Story 7.3]
- [Source: _bmad-output/planning-artifacts/prd.md#FR45 - Alertas de metricas criticas]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#MetricsDashboard - alertas visuais]
- [Source: _bmad-output/implementation-artifacts/7-1-dashboard-de-metricas-de-negocio.md - metricas existentes]
- [Source: backend/app/services/admin_metrics_service.py - servico de metricas existente]
- [Source: backend/app/schemas/admin_metrics.py - schemas de metricas existente]
- [Source: backend/app/api/v1/admin_metrics_router.py - router de metricas existente]
- [Source: frontend/src/app/(admin)/admin/metrics/page.tsx - pagina de metricas existente]
- [Source: frontend/src/app/(admin)/admin/page.tsx - Centro de Controle admin]
- [Source: frontend/src/components/admin/admin-page-shell.tsx - AdminPageShell]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Backend: AdminAlertsService com evaluate_alerts(), save_alert() (dedup 24h), list_alerts() (paginacao), acknowledge_alert(), get/update_thresholds()
- Backend: AdminAlertsRouter com 5 endpoints protegidos: GET /alerts, PATCH /alerts/{id}/acknowledge, GET /alerts/config, PUT /alerts/config, GET /alerts/count
- Backend: Schemas Pydantic em admin_alerts.py (AlertItem, AlertRecord, ThresholdConfig, AlertConfigPayload, AlertConfigResponse)
- Backend: Router registrado em main.py
- Backend: MetricsResponse estendido com campo `alerts: list[AlertItem]`
- Backend: admin_metrics_router agora avalia e persiste alertas inline com metricas
- Frontend: Pagina /admin/metrics atualizada com banner de alertas (role="alert"), badges nos cards, mensagens de alerta
- Frontend: Nova pagina /admin/alerts com listagem de historico, filtros (ativos/tratados/todos), acknowledge, paginacao
- Frontend: Dialog de configuracao de thresholds na pagina de alertas
- Frontend: Modulo "Alertas Criticos" adicionado ao Centro de Controle admin
- Frontend: Badge de contagem de alertas no metrics strip do Centro de Controle
- Thresholds default: churn > 5% (critical), engagement < 40% (warning), MRR queda > 10% (critical), assinantes queda > 15% (warning)
- 15 testes do service + 9 testes do router = 24 novos testes backend, todos passando
- 93 testes frontend passando, 0 regressoes
- TypeScript: zero erros

### File List

- backend/app/services/admin_alerts_service.py (new)
- backend/app/api/v1/admin_alerts_router.py (new)
- backend/app/schemas/admin_alerts.py (new)
- backend/app/schemas/admin_metrics.py (modified - added AlertItem, alerts field to MetricsResponse)
- backend/app/api/v1/admin_metrics_router.py (modified - integrates alert evaluation)
- backend/app/main.py (modified - registered admin_alerts_router)
- backend/tests/services/test_admin_alerts_service.py (new)
- backend/tests/api/test_admin_alerts_router.py (new)
- frontend/src/app/(admin)/admin/metrics/page.tsx (modified - alert banners and badges)
- frontend/src/app/(admin)/admin/alerts/page.tsx (new)
- frontend/src/app/(admin)/admin/page.tsx (modified - added Alertas module and alert count badge)
