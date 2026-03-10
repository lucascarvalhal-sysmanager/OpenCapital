# Story 4.3: Desafios Semanais e Leaderboard

Status: review

## Story

As a trader,
I want completar desafios semanais e ver minha posicao no ranking,
So that eu compita com outros traders e ganhe recompensas maiores.

## Acceptance Criteria

1. **AC1 — desafios semanais listados**: `GET /api/v1/gamification/missions?type=weekly` retorna desafios semanais ativos com progresso do trader. Ja funciona via implementacao da Story 4.2 — validar que nao ha lacunas.
2. **AC2 — leaderboard semanal**: `GET /api/v1/gamification/leaderboard?period=weekly` retorna ranking dos Top 50 traders com: posicao, display_name, xp_semanal, rank. A posicao do trader autenticado e destacada na resposta mesmo que nao esteja no Top 50.
3. **AC3 — colecao leaderboard**: Dados do leaderboard armazenados em `leaderboard/{period}` (ex: `leaderboard/weekly-2026-W11`) com campo `rankings` (array de objetos) e `updated_at`.
4. **AC4 — recalculo do leaderboard**: `gamification_service.recalculate_leaderboard(*, period_type)` percorre todos os usuarios, soma XP da semana atual (eventos de `xp_events` com timestamp na semana corrente), ordena por XP desc, e salva Top 50 na colecao `leaderboard/{period}`.
5. **AC5 — endpoint admin para recalculo**: `POST /api/v1/admin/gamification/leaderboard/recalculate` permite ao admin disparar manualmente o recalculo. No MVP, nao ha recalculo automatico (sem Cloud Functions).
6. **AC6 — testes unitarios**: Cobertura completa de leaderboard: recalculo, leitura, posicao do trader, Top 50 limite, periodo vazio.

## BDD Scenarios

```gherkin
Scenario: Leaderboard semanal retorna Top 50
  Given um leaderboard calculado para a semana "weekly-2026-W11" com 100 traders
  When GET /api/v1/gamification/leaderboard?period=weekly
  Then resposta contem 50 entradas ordenadas por xp desc
  And cada entrada tem: position, user_id, display_name, xp, rank
  And campo "updated_at" presente na resposta

Scenario: Posicao do trader incluida mesmo fora do Top 50
  Given trader autenticado na posicao 75 do ranking
  When GET /api/v1/gamification/leaderboard?period=weekly
  Then resposta contem Top 50 + campo "my_position" com posicao 75 e dados do trader

Scenario: Recalculo do leaderboard
  Given 3 traders com XP events na semana corrente: A=200xp, B=150xp, C=50xp
  When admin dispara POST /api/v1/admin/gamification/leaderboard/recalculate
  Then documento leaderboard/weekly-2026-W11 e criado/atualizado
  And rankings contem [A(pos=1,xp=200), B(pos=2,xp=150), C(pos=3,xp=50)]
  And updated_at e preenchido com SERVER_TIMESTAMP

Scenario: Leaderboard vazio quando nao ha dados
  Given nenhum leaderboard calculado para a semana corrente
  When GET /api/v1/gamification/leaderboard?period=weekly
  Then resposta contem rankings=[] e my_position=null

Scenario: Desafios semanais listados com progresso
  Given desafios semanais ativos no sistema
  When GET /api/v1/gamification/missions?type=weekly
  Then resposta contem lista de desafios com titulo, descricao, xp_reward e progresso do trader
```

## Tasks / Subtasks

- [x] Task 1: Implementar recalculo de leaderboard no gamification_service (AC: 3, 4)
  - [x] 1.1 Adicionar metodo `recalculate_leaderboard(*, period_type="weekly")` ao `GamificationService`
  - [x] 1.2 Calcular periodo corrente: `weekly-{ano}-W{semana}` via `date.today().isocalendar()`
  - [x] 1.3 Buscar TODOS os usuarios com campo `xp > 0` da colecao `users`
  - [x] 1.4 Para cada usuario, somar XP dos eventos em `users/{userId}/xp_events` com timestamp na semana corrente
  - [x] 1.5 Ordenar por XP desc, limitar a Top 50, atribuir posicoes 1-50
  - [x] 1.6 Salvar em `leaderboard/{period}` com campos: `rankings` (array), `updated_at` (SERVER_TIMESTAMP), `period` (string)

- [x] Task 2: Implementar leitura de leaderboard no gamification_service (AC: 2)
  - [x] 2.1 Adicionar metodo `get_leaderboard(*, period_type="weekly", user_id=None)` ao service
  - [x] 2.2 Carregar documento `leaderboard/weekly-{ano}-W{semana}` do Firestore
  - [x] 2.3 Se `user_id` fornecido, buscar posicao do trader no array `rankings` ou calcular posicao se nao estiver no Top 50
  - [x] 2.4 Retornar `{ rankings, updated_at, period, my_position }` — `my_position` inclui position, xp, rank do trader

- [x] Task 3: Adicionar schemas Pydantic para leaderboard (AC: 2, 5)
  - [x] 3.1 Adicionar ao `schemas/gamification.py`: `LeaderboardEntryResponse`, `LeaderboardResponse`

- [x] Task 4: Adicionar endpoint trader para leaderboard (AC: 2)
  - [x] 4.1 `GET /api/v1/gamification/leaderboard` — query param `period` (default "weekly"), retorna leaderboard com posicao do trader

- [x] Task 5: Adicionar endpoint admin para recalculo (AC: 5)
  - [x] 5.1 `POST /api/v1/admin/gamification/leaderboard/recalculate` — dispara recalculo, retorna resultado

- [x] Task 6: Testes unitarios (AC: 6)
  - [x] 6.1 Testes de recalculo: Top 50, ordenacao, periodos, usuarios sem XP
  - [x] 6.2 Testes de leitura: leaderboard existente, vazio, posicao do trader (dentro e fora do Top 50)
  - [x] 6.3 Testes de router: auth, RBAC, endpoints trader e admin
  - [x] 6.4 Validar que desafios semanais (type=weekly) continuam funcionando via endpoints existentes

## Dev Notes

### Decisoes de Arquitetura

- **Estender GamificationService**: Adicionar metodos `recalculate_leaderboard` e `get_leaderboard` ao service existente em `gamification_service.py`. Manter coesao do dominio gamification.
- **Leaderboard como documento Firestore**: Colecao `leaderboard/{period}` com array `rankings` contendo Top 50. Um documento por periodo. Nao usar subcollection — o array e suficiente para 50 entries.
- **Periodo semanal ISO**: Usar `date.today().isocalendar()` para gerar key `weekly-{ano}-W{semana}` (ex: `weekly-2026-W11`). Formato ISO 8601 para semanas.
- **Recalculo manual no MVP**: Admin dispara recalculo via endpoint. Sem Cloud Functions ou cron job — complexidade desnecessaria no MVP. Pode evoluir para recalculo automatico futuramente.
- **Desafios semanais ja implementados**: O sistema de missoes (Story 4.2) ja suporta `type="weekly"` no CRUD, listing e completion. Nao e necessario reimplementar — apenas validar que tudo funciona.
- **XP semanal via query**: Para o leaderboard, somar XP dos `xp_events` com timestamp na semana corrente. Isso e diferente do `xp` total do user doc (que e acumulado de todos os tempos).
- **my_position para trader fora do Top 50**: Se o trader nao esta no Top 50 salvo, calcular posicao on-the-fly a partir do XP semanal dele vs. os rankings salvos. Simplicidade: retornar posicao estimada baseada em quantos do Top 50 tem mais XP que ele + 1.

### Firestore Collections (novas)

```
leaderboard/{period}
  - period: string (ex: "weekly-2026-W11")
  - rankings: array de objetos:
    - user_id: string
    - display_name: string
    - xp: int (XP da semana)
    - rank: string (rank atual do trader)
    - position: int (1-50)
  - updated_at: SERVER_TIMESTAMP
```

### Previous Story Intelligence (4.1 + 4.2)

- `GamificationService` ja existe em `backend/app/services/gamification_service.py` com metodos: `award_xp`, `get_profile`, `list_xp_events`, `check_streak`, `list_missions`, `list_all_missions`, `create_mission`, `update_mission`, `delete_mission`, `complete_mission`
- `gamification_router.py` ja existe com prefix `/api/v1/gamification` — adicionar GET /leaderboard
- `admin_gamification_router.py` ja existe com prefix `/api/v1/admin/gamification` — adicionar POST /leaderboard/recalculate
- Schemas em `backend/app/schemas/gamification.py` — adicionar novos schemas ao mesmo arquivo
- Ambos routers ja registrados em `main.py`
- FakeDB/FakeCollection/FakeDocRef/FakeDocSnapshot/FakeQuery helpers ja existem em `tests/services/test_gamification_service.py` — reutilizar e estender
- Testes de router em `tests/api/test_gamification_router.py` — seguir mesmo pattern com monkeypatch e DummyService
- 277 testes passando atualmente — nao introduzir regressoes

### Convencoes (herdadas de 4.1/4.2)

- Keyword-only arguments nos metodos publicos do service
- structlog para logging
- AppException para erros de negocio
- success_response() wrapper em todos os endpoints
- ConfigDict com to_camel nos schemas Pydantic
- Testes usam FakeDB/FakeCollection/FakeDocRef pattern
- pytest em `backend/.venv/bin/pytest`

### Complexidade do Recalculo

O recalculo de leaderboard precisa iterar usuarios e seus xp_events. No MVP com poucos usuarios, isso e aceitavel de forma sincrona. Consideracoes:
- Buscar usuarios com `xp > 0` para filtrar inativos
- Para cada usuario, query em `xp_events` filtrada por timestamp >= inicio_da_semana
- Em escala futura, considerar campo `weekly_xp` no user doc atualizado atomicamente no `award_xp`, evitando N queries
- Para MVP: query completa e aceitavel (< 1000 usuarios estimados)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 4 - Story 4.3]
- [Source: _bmad-output/planning-artifacts/architecture.md#Gamification Data Schema (lines 213-225)]
- [Source: _bmad-output/planning-artifacts/architecture.md#Event System (lines 648-659)]
- [Source: _bmad-output/planning-artifacts/architecture.md#Future Considerations - Cloud Functions leaderboard (line 986)]
- [Source: _bmad-output/planning-artifacts/prd.md#FR36 desafios semanais, FR37 leaderboard]
- [Source: backend/app/services/gamification_service.py — extend this service]
- [Source: backend/app/api/v1/gamification_router.py — add trader leaderboard endpoint]
- [Source: backend/app/api/v1/admin_gamification_router.py — add admin recalculate endpoint]
- [Source: backend/app/schemas/gamification.py — add leaderboard schemas]
- [Source: _bmad-output/implementation-artifacts/4-2-streaks-e-missoes-diarias.md — previous story learnings]
- [Source: _bmad-output/implementation-artifacts/4-1-engine-de-xp-e-sistema-de-ranks.md — previous story learnings]

## Dev Agent Record

### Agent Model Used
Claude Opus 4.6

### Debug Log References
N/A — no blocking issues during implementation.

### Completion Notes List
- Added `recalculate_leaderboard(*, period_type)` — iterates users with XP, sums weekly XP events, sorts desc, saves Top 50 to `leaderboard/{period}`
- Added `get_leaderboard(*, period_type, user_id)` — reads leaderboard doc, includes `my_position` for authenticated trader (in top 50 or estimated)
- Added helper methods `_get_user_weekly_xp` and `_get_user_rank` for leaderboard position estimation
- Added module-level `_ts_in_week` helper for timestamp filtering fallback
- Added `LeaderboardEntryResponse` and `LeaderboardResponse` Pydantic schemas with camelCase alias
- Added `GET /api/v1/gamification/leaderboard` trader endpoint with `period` query param
- Added `POST /api/v1/admin/gamification/leaderboard/recalculate` admin endpoint
- Added `where()` method to FakeQuery and FakeCollection test helpers for Firestore query support
- 9 new service tests (recalculate: 5, get_leaderboard: 4) + 4 new router tests = 13 new tests
- Full regression: 290 passed, 0 failed
- Weekly challenges (type=weekly) confirmed working via existing mission endpoints — no changes needed

### File List
- `backend/app/services/gamification_service.py` (modified — added leaderboard methods + _ts_in_week helper)
- `backend/app/schemas/gamification.py` (modified — added LeaderboardEntryResponse, LeaderboardResponse)
- `backend/app/api/v1/gamification_router.py` (modified — added GET /leaderboard endpoint)
- `backend/app/api/v1/admin_gamification_router.py` (modified — added POST /leaderboard/recalculate endpoint)
- `backend/tests/services/test_gamification_service.py` (modified — added 9 leaderboard tests + where() on fakes)
- `backend/tests/api/test_gamification_router.py` (modified — added 4 leaderboard router tests)
