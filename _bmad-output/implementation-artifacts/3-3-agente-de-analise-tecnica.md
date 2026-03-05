# Story 3.3: Agente de Analise Tecnica (Conversacional)

Status: review

## Story

As a trader,
I want conversar com um agente de recomendacao usando sessao persistente,
so that eu recebo respostas contextualizadas com memoria e estado do meu perfil.

## Acceptance Criteria (BDD)

1. **Given** um trader autenticado **When** acessa a area de agentes **Then** consegue abrir a tela de chat do agente ativo.
2. **Given** a conversa inicia **When** a sessao e criada **Then** a API retorna `sessionId` e o frontend persiste para os proximos turnos.
3. **Given** uma mensagem do trader **When** enviada ao backend **Then** o invoke usa o mesmo `sessionId` para manter contexto conversacional.
4. **Given** indisponibilidade do agente **When** ocorre falha externa **Then** o usuario recebe resposta degradada amigavel sem quebra da UI.

## Tasks / Subtasks

- [x] Task 1: API de sessao conversacional (AC: 2, 3)
  - [x] 1.1 Adicionar modelo e migration de sessoes locais (`agent_sessions`).
  - [x] 1.2 Expor `POST /api/v1/agents/sessions`.
  - [x] 1.3 Incluir `sessionId` no `POST /api/v1/agents/invoke` e retorno.
  - [x] 1.4 Enviar `state` do usuario (nome, perfil, modo, experiencia, risco, conhecimento) na sessao/invoke.

- [x] Task 2: UI de chat no frontend (AC: 1, 2, 3, 4)
  - [x] 2.1 Criar pagina `/trader/agents/chat`.
  - [x] 2.2 Criar componente de chat com selecao de agente ativo.
  - [x] 2.3 Iniciar sessao automaticamente e enviar mensagens com `sessionId`.
  - [x] 2.4 Exibir feedback de degradacao/falha de forma amigavel.

- [x] Task 3: Navegacao e integracao (AC: 1)
  - [x] 3.1 Ajustar card de agente ativo para navegar para chat.
  - [x] 3.2 Pre-selecionar agente por querystring `?agent=...`.

- [x] Task 4: Testes focados da story (AC: 1-4)
  - [x] 4.1 Atualizar teste do registry para o novo link.
  - [x] 4.2 Adicionar teste de chat cobrindo criacao de sessao + envio de mensagem.
  - [x] 4.3 Validar testes backend de invoke/sessao.

## Dev Notes

- O frontend usa `POST /api/v1/agents/sessions` para abrir contexto conversacional.
- O backend persiste `sessionId` remoto em `agent_sessions` por usuario+agente.
- O invoke suporta `sessionId` opcional; sem ele, a sessao e criada automaticamente.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- `cd backend && . venv/bin/activate && DATABASE_URL=sqlite:///./test.db pytest -q tests/test_agent_engine_invoke.py tests/test_agents_registry.py` (6 passed)
- `cd frontend && npm run test -- src/__tests__/agent-registry.test.tsx src/__tests__/agent-chat.test.tsx` (2 passed)

### Completion Notes List

- Implementada API de sessao conversacional no backend e persistencia local de sessao.
- Implementada tela de chat conversacional no frontend com `sessionId` por conversa.
- Registry de agentes atualizado para direcionar para pagina de chat.

### File List

- _bmad-output/implementation-artifacts/3-3-agente-de-analise-tecnica.md (new)
- backend/alembic/versions/20260304_203000_create_agent_sessions.py (new)
- backend/app/models/agent_session.py (new)
- backend/app/models/__init__.py (modified)
- backend/app/services/agent_sessions_service.py (new)
- backend/app/services/agent_engine_service.py (modified)
- backend/app/api/v1/auth_router.py (modified)
- backend/tests/test_agent_engine_invoke.py (modified)
- frontend/src/lib/agents.ts (modified)
- frontend/src/components/agent-registry.tsx (modified)
- frontend/src/components/agent-chat.tsx (new)
- frontend/src/app/trader/agents/chat/page.tsx (new)
- frontend/src/__tests__/agent-registry.test.tsx (modified)
- frontend/src/__tests__/agent-chat.test.tsx (new)

## Change Log

- 2026-03-04: Story 3.3 implementada com fluxo conversacional (session + state) e UI de chat.
