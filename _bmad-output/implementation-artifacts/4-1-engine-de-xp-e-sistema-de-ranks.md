# Story 4.1: Engine de XP e Sistema de Ranks

Status: review

## Story

As a trader,
I want acumular XP ao realizar acoes na plataforma e progredir em ranks,
So that eu tenha uma experiencia gamificada que me motive a usar a plataforma.

## Acceptance Criteria

1. **AC1 — award_xp generico**: `gamification_service.award_xp(user_id, source, action, xp_amount)` registra evento em `users/{userId}/xp_events` com campos: `source`, `action`, `xp_amount`, `timestamp` (SERVER_TIMESTAMP) e atualiza campo `xp` (total acumulado) no documento `users/{userId}`.
2. **AC2 — rank up automatico**: Ao conceder XP, se o total atinge o threshold do proximo rank, o campo `rank` em `users/{userId}` e atualizado automaticamente (Trader → Analista → Estrategista → Mestre).
3. **AC3 — endpoint de perfil gamificado**: `GET /api/v1/gamification/me` retorna `{ xp, rank, next_rank_threshold, xp_to_next_rank, rank_progress_pct }` para o trader autenticado.
4. **AC4 — endpoint de historico de XP**: `GET /api/v1/gamification/me/xp-events?page_size=20` retorna lista paginada dos eventos de XP do trader.
5. **AC5 — endpoint admin de regras de rank**: `GET /api/v1/admin/gamification/rank-config` e `PUT /api/v1/admin/gamification/rank-config` permitem ao admin ler e atualizar thresholds de rank. Config armazenada em `gamification_config/ranks`.
6. **AC6 — testes unitarios**: Cobertura completa do `gamification_service` com testes para: concessao de XP, rank up, rank up multiplo, threshold exato, XP sem rank up, perfil sem XP previo, e validacao de inputs.

## BDD Scenarios

```gherkin
Scenario: Concessao de XP registra evento e atualiza total
  Given um trader autenticado com 80 XP e rank "Trader"
  When gamification_service.award_xp e chamado com source="platform", action="daily_login", xp_amount=20
  Then um documento e criado em users/{userId}/xp_events com source, action, xp_amount, timestamp
  And campo xp em users/{userId} e atualizado para 100

Scenario: Rank up automatico ao atingir threshold
  Given um trader com 95 XP e rank "Trader" (threshold Analista = 100)
  When award_xp e chamado com xp_amount=10
  Then xp total atualiza para 105
  And rank atualiza para "Analista"
  And resposta inclui rank_up=true e new_rank="Analista"

Scenario: XP concedido sem mudanca de rank
  Given um trader com 50 XP e rank "Trader"
  When award_xp e chamado com xp_amount=10
  Then xp total atualiza para 60
  And rank permanece "Trader"
  And resposta inclui rank_up=false

Scenario: Perfil gamificado retorna progressao
  Given um trader com 150 XP e rank "Analista" (threshold Estrategista = 500)
  When GET /api/v1/gamification/me
  Then resposta contem xp=150, rank="Analista", next_rank_threshold=500, xp_to_next_rank=350, rank_progress_pct=30.0

Scenario: Admin atualiza thresholds de rank
  Given um admin autenticado
  When PUT /api/v1/admin/gamification/rank-config com novos thresholds
  Then documento gamification_config/ranks e atualizado
  And novos thresholds sao usados nos proximos calculos de rank
```

## Tasks / Subtasks

- [x] Task 1: Criar `gamification_service.py` (AC: 1, 2)
  - [x] 1.1 Definir classe `GamificationService` com injecao de Firestore client
  - [x] 1.2 Implementar `award_xp(*, user_id, source, action, xp_amount)` — valida inputs, cria doc em `xp_events`, atualiza `xp` total no user doc via `increment`, calcula rank up
  - [x] 1.3 Implementar `_resolve_rank(xp_total, rank_config)` — retorna rank correto dado XP total
  - [x] 1.4 Implementar `_load_rank_config()` — le `gamification_config/ranks` do Firestore, com fallback para defaults hardcoded
  - [x] 1.5 Implementar `get_profile(*, user_id)` — retorna xp, rank, next_rank_threshold, xp_to_next_rank, rank_progress_pct
  - [x] 1.6 Implementar `list_xp_events(*, user_id, page_size, start_after)` — paginacao cursor-based

- [x] Task 2: Criar schemas Pydantic (AC: 3, 4, 5)
  - [x] 2.1 Criar `backend/app/schemas/gamification.py` com: `XpEventResponse`, `GamificationProfileResponse`, `RankConfigResponse`, `RankConfigUpdatePayload`, `AwardXpPayload`

- [x] Task 3: Criar `gamification_router.py` (AC: 3, 4)
  - [x] 3.1 `GET /api/v1/gamification/me` — perfil gamificado do trader
  - [x] 3.2 `GET /api/v1/gamification/me/xp-events` — historico paginado
  - [x] 3.3 Registrar router no `main.py`

- [x] Task 4: Criar endpoints admin de rank config (AC: 5)
  - [x] 4.1 `GET /api/v1/admin/gamification/rank-config` — le config atual
  - [x] 4.2 `PUT /api/v1/admin/gamification/rank-config` — atualiza thresholds
  - [x] 4.3 Adicionar ao router admin existente ou criar `admin_gamification_router.py`

- [x] Task 5: Testes unitarios (AC: 6)
  - [x] 5.1 Criar `tests/services/test_gamification_service.py`
  - [x] 5.2 Testar award_xp: cria evento, atualiza XP total
  - [x] 5.3 Testar rank up automatico (inclui rank up multiplo e threshold exato)
  - [x] 5.4 Testar get_profile com dados e sem dados previos
  - [x] 5.5 Testar list_xp_events com paginacao
  - [x] 5.6 Testar validacao de inputs (xp_amount <= 0, source vazio)
  - [x] 5.7 Criar `tests/api/test_gamification_router.py` para endpoints

## Dev Notes

### Decisoes de Arquitetura

- **Engine generica e event-driven**: `award_xp` aceita qualquer `source`/`action`. Os modulos que geram XP (education, agents, login) chamarao `award_xp` de forma sincrona no MVP. Nao criar acoplamento — o service nao sabe quais acoes existem.
- **Chamada sincrona no MVP**: Sem message broker. O service que gerou a acao chama `gamification_service.award_xp()` diretamente. Futuramente pode virar evento assincrono.
- **Rank config no Firestore**: Thresholds de rank ficam em `gamification_config/ranks` para serem configuráveis pelo admin. Fallback hardcoded para o caso de doc nao existir.
- **Incremento atomico**: Usar `firestore.Increment(xp_amount)` para atualizar `xp` no user doc — evita race conditions.
- **Evento de teste**: Para testes isolados desta story, usar `source="platform"`, `action="daily_login"` como evento generico de XP.

### Firestore Collections

```
gamification_config/ranks
  - thresholds: { "Trader": 0, "Analista": 100, "Estrategista": 500, "Mestre": 2000 }
  - updated_at, updated_by

users/{userId}
  - xp: number (total acumulado)
  - rank: string ("Trader" | "Analista" | "Estrategista" | "Mestre")

users/{userId}/xp_events/{eventId}
  - source: string (ex: "platform", "education", "agent")
  - action: string (ex: "daily_login", "video_watched", "registry_explored")
  - xp_amount: number
  - timestamp: SERVER_TIMESTAMP
```

### Padrao de Nomes de Eventos

Seguir convencao do architecture.md: `{domain}.{action}` em snake_case.
Exemplos futuros: `education.video_watched`, `education.class_attended`, `agent.registry_explored`, `platform.daily_login`.

### Convencoes de Codigo

**Backend (Python):**
- Service: `backend/app/services/gamification_service.py` — classe `GamificationService`
- Router: `backend/app/api/v1/gamification_router.py` — `APIRouter(prefix="/api/v1/gamification", tags=["gamification"])`
- Admin router: `backend/app/api/v1/admin_gamification_router.py` — `APIRouter(prefix="/api/v1/admin/gamification", tags=["admin-gamification"])`
- Schemas: `backend/app/schemas/gamification.py`
- Testes: `backend/tests/services/test_gamification_service.py` e `backend/tests/api/test_gamification_router.py`
- Usar `structlog` para logging
- Usar `keyword-only arguments` nos metodos publicos do service
- Usar `AppException` para erros de negocio
- Usar `success_response()` wrapper em todos os endpoints
- Usar `ConfigDict(alias_generator=to_camel, populate_by_name=True)` nos schemas Pydantic

**Rank Defaults (fallback se doc nao existir):**
```python
DEFAULT_RANK_THRESHOLDS = {
    "Trader": 0,
    "Analista": 100,
    "Estrategista": 500,
    "Mestre": 2000,
}
```

### Project Structure Notes

- Nao existe `backend/app/models/` — Firestore e acessado diretamente nos services via Admin SDK
- Nao existe `gamification_service.py` ainda — criar do zero
- O `main.py` registra routers via `app.include_router()` — adicionar os novos routers
- Frontend NAO faz parte desta story (sera Story 4.5)
- O campo `rank` ja e previsto no user doc (referenciado em `profile.ts` frontend como `traderLevel`)

### Alinhamento com Profile Existente

O frontend ja tem `getTraderLevelConfig()` em `frontend/src/lib/profile.ts` que mapeia niveis para cores/labels. O campo `traderLevel` no perfil do usuario corresponde ao `rank` no Firestore. Garantir que os valores de rank usados aqui (`Trader`, `Analista`, `Estrategista`, `Mestre`) sao compativeis com o que o frontend espera. Verificar mapeamento em `profile.ts`.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 4 - Story 4.1]
- [Source: _bmad-output/planning-artifacts/architecture.md#Gamification Data Schema (lines 213-225)]
- [Source: _bmad-output/planning-artifacts/architecture.md#Event System (lines 648-659)]
- [Source: _bmad-output/planning-artifacts/architecture.md#Backend Structure (lines 378-436)]
- [Source: _bmad-output/planning-artifacts/architecture.md#API Boundary (line 807)]
- [Source: _bmad-output/planning-artifacts/prd.md#FR32-FR38 Gamificacao (lines 319-328)]
- [Source: backend/app/services/flow_result_service.py — service pattern reference]
- [Source: backend/app/schemas/agent.py — Pydantic schema pattern reference]
- [Source: backend/app/api/v1/flow_results_router.py — router pattern reference]
- [Source: frontend/src/lib/profile.ts — getTraderLevelConfig, TraderLevel type]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- GamificationService implementado com award_xp generico e event-driven, rank up automatico, get_profile com progressao, list_xp_events paginado
- Schemas Pydantic com CamelCase alias: AwardXpPayload, GamificationProfileResponse, RankConfigResponse, RankConfigUpdatePayload, XpEventResponse
- gamification_router com GET /me e GET /me/xp-events (RBAC: trader/admin)
- admin_gamification_router com GET/PUT /rank-config (RBAC: admin)
- 22 testes unitarios do service + 7 testes de router = 29 testes gamification
- 254 testes totais passando, zero regressoes
- Rank thresholds configuraveis pelo admin via Firestore, com defaults hardcoded como fallback

### File List

- backend/app/services/gamification_service.py (new)
- backend/app/schemas/gamification.py (new)
- backend/app/api/v1/gamification_router.py (new)
- backend/app/api/v1/admin_gamification_router.py (new)
- backend/app/main.py (modified — registered 2 new routers)
- backend/tests/services/test_gamification_service.py (new)
- backend/tests/api/test_gamification_router.py (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- _bmad-output/implementation-artifacts/4-1-engine-de-xp-e-sistema-de-ranks.md (modified)
