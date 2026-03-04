# Story 2.4: Dados em Tempo Real via WebSocket

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want receber atualizacoes em tempo real nas paginas de interacao com agentes,
so that eu veja recomendacoes e dados atualizados sem precisar recarregar a pagina.

## Acceptance Criteria (BDD)

1. **Given** o trader esta logado e acessa uma pagina de interacao com agentes **When** a conexao WebSocket e estabelecida **Then** o frontend conecta ao backend com autenticacao JWT.
2. **And** dados de agentes (recomendacoes, status, resultados) sao recebidos em tempo real.
3. **And** indicador visual mostra o status da conexao (conectado/reconectando/offline).
4. **And** reconexao automatica e implementada em caso de desconexao.
5. **And** a conexao WebSocket e encerrada ao sair da pagina de agentes (nao mantida globalmente).
6. **And** atualizacoes em tempo real usam `aria-live="polite"` para acessibilidade.

## Tasks / Subtasks

- [x] Task 1: Backend de stream em tempo real (AC: 1, 2)
  - [x] 1.1 Criar rota WebSocket `/api/v1/ws/agents`.
  - [x] 1.2 Validar JWT no handshake e restringir acesso a role `trader`.
  - [x] 1.3 Enviar payload periodico de atualizacao com tipo, timestamp, status, recomendacao e resultado.

- [x] Task 2: Cliente realtime no frontend (AC: 1, 2, 4, 5)
  - [x] 2.1 Criar client de conexao WebSocket com token JWT da sessao.
  - [x] 2.2 Implementar reconexao automatica com backoff simples.
  - [x] 2.3 Garantir teardown da conexao no unmount da pagina/componente.

- [x] Task 3: UI de feed em tempo real (AC: 2, 3, 6)
  - [x] 3.1 Criar componente `RealtimeAgentFeed` com badge/indicador de status da conexao.
  - [x] 3.2 Exibir mensagens recebidas em feed com `role="log"` e `aria-live="polite"`.
  - [x] 3.3 Criar pagina trader para interacao realtime e link de acesso no dashboard.

- [x] Task 4: Testes focados da story (AC: 1-6)
  - [x] 4.1 Backend: testes de autorizacao WebSocket e recebimento de evento.
  - [x] 4.2 Frontend: teste de render do indicador de status e feed ao receber evento.

## Dev Notes

- Implementacao foi mantida enxuta sem acoplamento com engine completa de agentes.
- Fluxo de autenticacao reaproveita JWT ja emitido no login.
- Feed em tempo real foi adicionado em rota dedicada (`/trader/agents/live`) para evitar conexao global.
- Regra operacional aplicada: testes focados da historia; sem dependencia de suite completa por story.

## References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 2.4: Dados em Tempo Real via WebSocket]
- [Source: _bmad-output/planning-artifacts/architecture.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- `cd frontend && npm run lint` (ok, 2 warnings preexistentes)
- `cd frontend && npm test -- --run src/__tests__/realtime-agent-feed.test.tsx src/__tests__/home.test.tsx`
- `cd backend && . venv/bin/activate && pytest -q tests/test_realtime.py`

### Completion Notes List

- Rota WebSocket autenticada criada em `backend/app/api/v1/realtime_router.py`.
- Backend integrado em `main.py` para exposicao do stream realtime.
- Cliente realtime criado em `frontend/src/lib/realtime.ts` com reconexao automatica e teardown.
- Componente `RealtimeAgentFeed` implementado com status e feed acessivel (`aria-live`).
- Pagina realtime criada em `/trader/agents/live` e link adiciondo no dashboard.
- Testes dedicados backend/frontend adicionados para validar autorizacao, stream e render de eventos.

### File List

- _bmad-output/implementation-artifacts/2-4-dados-em-tempo-real-via-websocket.md (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/main.py (modified)
- backend/app/api/v1/realtime_router.py (new)
- backend/tests/test_realtime.py (new)
- frontend/src/app/page.tsx (modified)
- frontend/src/app/trader/agents/live/page.tsx (new)
- frontend/src/components/realtime-agent-feed.tsx (new)
- frontend/src/lib/realtime.ts (new)
- frontend/src/__tests__/realtime-agent-feed.test.tsx (new)

## Change Log

- 2026-03-04: Implementacao completa da story 2.4 (backend + frontend + testes focados) e status alterado para `review`.
