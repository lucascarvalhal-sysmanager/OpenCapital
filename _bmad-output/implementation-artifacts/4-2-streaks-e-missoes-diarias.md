# Story 4.2: Streaks e Missoes Diarias

Status: review

## Story

As a trader,
I want manter meu streak de dias consecutivos e completar missoes diarias,
So that eu mantenha o habito de acessar a plataforma e ganhe recompensas.

## Acceptance Criteria

1. **AC1 — streak tracking**: Ao acessar a plataforma em um novo dia, `gamification_service.check_streak(user_id)` incrementa o campo `streak` em `users/{userId}` se o ultimo acesso foi no dia anterior. Se houve gap de 1+ dia, reseta para 1. Se ja acessou hoje, nao altera.
2. **AC2 — streak metadata**: O documento `users/{userId}` armazena `streak` (int), `streak_last_date` (string YYYY-MM-DD) para tracking preciso de dias consecutivos.
3. **AC3 — missoes diarias carregadas**: `GET /api/v1/gamification/missions?type=daily` retorna missoes ativas do dia carregadas da colecao `gamification_missions` com `type="daily"` e `isActive=true`.
4. **AC4 — progresso de missao registrado**: `POST /api/v1/gamification/missions/{missionId}/progress` registra progresso do trader em `users/{userId}/gamification_progress`. Ao completar criterio da missao, marca `completed=true`, `completedAt=timestamp`, e concede XP via `award_xp`.
5. **AC5 — endpoint admin CRUD de missoes**: Admin pode criar, listar, atualizar e desativar missoes em `gamification_missions` via `POST/GET/PATCH/DELETE /api/v1/admin/gamification/missions`.
6. **AC6 — testes unitarios**: Cobertura completa de streak (incremento, reset, mesmo dia), CRUD de missoes, progresso e concessao de XP ao completar.

## BDD Scenarios

```gherkin
Scenario: Streak incrementado em dia consecutivo
  Given um trader com streak=5 e streak_last_date="2026-03-09"
  When check_streak e chamado em "2026-03-10"
  Then streak atualiza para 6
  And streak_last_date atualiza para "2026-03-10"

Scenario: Streak resetado apos gap
  Given um trader com streak=5 e streak_last_date="2026-03-07"
  When check_streak e chamado em "2026-03-10"
  Then streak reseta para 1
  And streak_last_date atualiza para "2026-03-10"

Scenario: Streak nao altera se ja acessou hoje
  Given um trader com streak=5 e streak_last_date="2026-03-10"
  When check_streak e chamado em "2026-03-10"
  Then streak permanece 5
  And nenhuma atualizacao e feita

Scenario: Novo usuario recebe streak inicial
  Given um trader sem campos streak/streak_last_date
  When check_streak e chamado
  Then streak e definido como 1
  And streak_last_date e definido como hoje

Scenario: Missoes diarias listadas
  Given missoes ativas com type="daily"
  When GET /api/v1/gamification/missions?type=daily
  Then resposta contem lista de missoes com titulo, descricao, xp_reward, status de progresso do trader

Scenario: Missao completada concede XP
  Given um trader com progresso parcial na missao "daily-login"
  When POST /api/v1/gamification/missions/{missionId}/progress com completed=true
  Then progresso e salvo em users/{userId}/gamification_progress
  And XP da missao e concedido via award_xp(source="gamification", action="mission_completed")
  And progresso marcado como completed com timestamp

Scenario: Admin cria missao diaria
  Given um admin autenticado
  When POST /api/v1/admin/gamification/missions com type="daily"
  Then missao e criada em gamification_missions com isActive=true
```

## Tasks / Subtasks

- [x] Task 1: Implementar streak tracking no gamification_service (AC: 1, 2)
  - [x] 1.1 Adicionar metodo `check_streak(*, user_id)` ao `GamificationService`
  - [x] 1.2 Logica: comparar `streak_last_date` com data atual (UTC). Se ontem → incrementa. Se gap → reset 1. Se hoje → no-op.
  - [x] 1.3 Retornar `{ streak, streak_updated, streak_last_date }`

- [x] Task 2: Implementar CRUD de missoes no gamification_service (AC: 3, 5)
  - [x] 2.1 Adicionar metodo `list_missions(*, mission_type, user_id)` — lista missoes ativas com status de progresso do trader
  - [x] 2.2 Adicionar metodo `create_mission(*, payload, user_uid)` — cria doc em `gamification_missions`
  - [x] 2.3 Adicionar metodo `update_mission(*, mission_id, payload, user_uid)` — atualiza missao
  - [x] 2.4 Adicionar metodo `delete_mission(*, mission_id)` — remove missao

- [x] Task 3: Implementar progresso de missao (AC: 4)
  - [x] 3.1 Adicionar metodo `complete_mission(*, user_id, mission_id)` ao service
  - [x] 3.2 Validar que missao existe e esta ativa
  - [x] 3.3 Verificar se trader ja completou (evitar XP duplicado)
  - [x] 3.4 Registrar progresso em `users/{userId}/gamification_progress/{missionId}`
  - [x] 3.5 Conceder XP via `self.award_xp(source="gamification", action="mission_completed", xp_amount=mission.xp_reward)`

- [x] Task 4: Adicionar schemas Pydantic para missoes (AC: 3, 4, 5)
  - [x] 4.1 Adicionar ao `schemas/gamification.py`: `MissionCreatePayload`, `MissionUpdatePayload`, `StreakResponse`

- [x] Task 5: Adicionar endpoints trader para missoes e streak (AC: 1, 3, 4)
  - [x] 5.1 `POST /api/v1/gamification/check-streak` — chama check_streak, retorna streak atualizado
  - [x] 5.2 `GET /api/v1/gamification/missions` — lista missoes com progresso (query param `type`)
  - [x] 5.3 `POST /api/v1/gamification/missions/{missionId}/complete` — marca missao completada

- [x] Task 6: Adicionar endpoints admin CRUD de missoes (AC: 5)
  - [x] 6.1 `GET /api/v1/admin/gamification/missions` — lista todas (incluindo inativas)
  - [x] 6.2 `POST /api/v1/admin/gamification/missions` — cria missao
  - [x] 6.3 `PATCH /api/v1/admin/gamification/missions/{missionId}` — atualiza missao
  - [x] 6.4 `DELETE /api/v1/admin/gamification/missions/{missionId}` — remove missao

- [x] Task 7: Testes unitarios (AC: 6)
  - [x] 7.1 Testes de streak: incremento, reset, mesmo dia, novo usuario
  - [x] 7.2 Testes de CRUD missoes: create, list, update, delete
  - [x] 7.3 Testes de progresso: completar missao, XP concedido, duplicata rejeitada
  - [x] 7.4 Testes de router: auth, RBAC, endpoints trader e admin

## Dev Notes

### Decisoes de Arquitetura

- **Estender GamificationService**: Adicionar metodos ao service existente (`gamification_service.py`) em vez de criar novo service. Manter coesao do dominio gamification.
- **Streak baseado em data UTC**: Usar `datetime.now(UTC).date().isoformat()` para `streak_last_date`. Comparar datas como strings YYYY-MM-DD.
- **Missoes como documentos Firestore**: Colecao `gamification_missions` com docs individuais. Admin faz CRUD, trader le apenas ativas.
- **Progresso por usuario**: Subcollection `users/{userId}/gamification_progress/{missionId}` — um doc por missao. Campo `completed` (bool), `completedAt` (timestamp), `xpEarned` (int).
- **Concessao de XP via award_xp**: Ao completar missao, usar `self.award_xp()` com `source="gamification"`, `action="mission_completed"`. Reusar engine existente.
- **Idempotencia**: `complete_mission` verifica se ja completou antes de conceder XP. Retorna status existente se duplicata.

### Firestore Collections (novas)

```
gamification_missions/{missionId}
  - title: string
  - description: string
  - xp_reward: int
  - type: "daily" | "weekly"
  - criteria: {} (flexivel para futuro)
  - is_active: bool
  - created_by: string (admin uid)
  - created_at: SERVER_TIMESTAMP
  - updated_at: SERVER_TIMESTAMP

users/{userId}/gamification_progress/{missionId}
  - mission_id: string
  - completed: bool
  - completed_at: SERVER_TIMESTAMP | null
  - xp_earned: int
```

### Campos adicionados ao user doc

```
users/{userId}
  - streak: int (dias consecutivos)
  - streak_last_date: string (YYYY-MM-DD, ultima data de acesso)
```

### Previous Story Intelligence (4.1)

- `GamificationService` ja existe em `backend/app/services/gamification_service.py`
- `gamification_router.py` ja existe com prefix `/api/v1/gamification`
- `admin_gamification_router.py` ja existe com prefix `/api/v1/admin/gamification`
- Schemas em `backend/app/schemas/gamification.py` — adicionar novos schemas ao mesmo arquivo
- Ambos routers ja registrados em `main.py`
- Fake DB helpers ja existem em `tests/services/test_gamification_service.py` — reutilizar pattern
- `award_xp` aceita qualquer source/action — usar `source="gamification"`, `action="mission_completed"`
- Testes usam FakeDB/FakeCollection/FakeDocRef pattern — seguir mesmo estilo

### Convencoes (herdadas de 4.1)

- Keyword-only arguments nos metodos publicos
- structlog para logging
- AppException para erros de negocio
- success_response() wrapper
- ConfigDict com to_camel nos schemas Pydantic

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 4 - Story 4.2]
- [Source: _bmad-output/planning-artifacts/architecture.md#Gamification Data Schema (lines 213-225)]
- [Source: _bmad-output/planning-artifacts/prd.md#FR34 streak, FR35 missoes diarias]
- [Source: backend/app/services/gamification_service.py — extend this service]
- [Source: backend/app/api/v1/gamification_router.py — add trader endpoints]
- [Source: backend/app/api/v1/admin_gamification_router.py — add admin CRUD endpoints]
- [Source: backend/app/schemas/gamification.py — add new schemas]
- [Source: _bmad-output/implementation-artifacts/4-1-engine-de-xp-e-sistema-de-ranks.md — previous story learnings]

## Dev Agent Record

### Agent Model Used
Claude Opus 4.6

### Debug Log References
N/A — no blocking issues during implementation.

### Completion Notes List
- Extended `GamificationService` with `check_streak`, `list_missions`, `list_all_missions`, `create_mission`, `update_mission`, `delete_mission`, `complete_mission` methods
- Streak logic: date-based (UTC YYYY-MM-DD), increment on consecutive day, reset on gap, no-op same day, new user starts at 1
- Mission completion is idempotent — checks `gamification_progress` subcollection before awarding XP
- Added `StreakResponse`, `MissionCreatePayload`, `MissionUpdatePayload` Pydantic schemas with camelCase alias
- 3 trader endpoints (check-streak, list missions, complete mission) and 4 admin CRUD endpoints
- 16 new service tests (streak: 4, CRUD: 8, completion: 4) + 7 new router tests = 23 new tests
- Full regression: 277 passed, 0 failed

### File List
- `backend/app/services/gamification_service.py` (modified — added streak + missions methods)
- `backend/app/schemas/gamification.py` (modified — added StreakResponse, MissionCreatePayload, MissionUpdatePayload)
- `backend/app/api/v1/gamification_router.py` (modified — added 3 trader endpoints)
- `backend/app/api/v1/admin_gamification_router.py` (modified — added 4 admin CRUD endpoints)
- `backend/tests/services/test_gamification_service.py` (modified — added 16 tests)
- `backend/tests/api/test_gamification_router.py` (modified — added 7 tests)
