# Story 5.7: Catalogo de Modulos Suportados pelo Codigo

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a plataforma,
I want manter um catalogo versionado dos agentes suportados pelo codigo,
so that frontend, backend e admin compartilhem os mesmos `slug`, pagina e chave de endpoint.

## Acceptance Criteria

1. **Given** a aplicacao carregando o catalogo de agentes suportados
   **When** um modulo e registrado
   **Then** ele declara ao menos: `slug`, `title`, `description`, `route`, `configKey` e `backendFlow`

2. **Given** um `slug` nao suportado
   **When** usuario tenta acessar `/agents/{slug}`
   **Then** a aplicacao retorna 404 ou estado equivalente de agente inexistente

3. **Given** um agente suportado sem chave configurada no admin
   **When** a aplicacao tenta exibi-lo
   **Then** o sistema mostra agente indisponivel
   **And** nao tenta executar o fluxo remoto sem configuracao

## Tasks / Subtasks

- [x] Criar catalogo compartilhado de agentes suportados (AC: 1, 2, 3)
  - [x] Definir estrutura minima do modulo no frontend
  - [x] Definir estrutura minima do modulo no backend
  - [x] Garantir que `slug`, `configKey` e `backendFlow` sejam coerentes entre camadas

- [x] Implementar fonte de verdade no frontend (AC: 1, 2, 3)
  - [x] Criar `frontend/src/lib/agent-catalog.ts`
  - [x] Expor metadados suficientes para `/agents` e `/agents/{slug}`
  - [x] Tratar indisponibilidade quando a chave nao estiver configurada

- [x] Implementar fonte de verdade no backend (AC: 1, 2, 3)
  - [x] Criar `backend/app/services/agent_catalog.py` ou equivalente
  - [x] Resolver `slug -> configKey -> flow`
  - [x] Bloquear execucao de slugs nao suportados

- [x] Testes automatizados (AC: 1, 2, 3)
  - [x] consistencia do catalogo
  - [x] slug inexistente
  - [x] chave ausente => indisponivel
  - [x] slug suportado + chave presente => modulo habilitado

## Dev Notes

### Story Foundation

- Esta story e o guardrail estrutural do novo modelo.
- Sem um catalogo versionado de modulos, frontend, backend e admin vao divergir rapidamente.
- O catalogo substitui a ideia anterior de `registry livre` vindo do admin.

### Technical Requirements

- O catalogo deve ser definido em codigo.
- O admin apenas fornece o valor operacional da chave.
- A existencia do modulo e da rota depende do codigo, nao do admin.
- A disponibilidade operacional depende da existencia da chave configurada.

### Architecture Compliance

- Mesmo `slug` em frontend e backend.
- Mesmo `configKey` usado pelo admin e pelo backend.
- `backendFlow` deve apontar para um handler existente.
- `slug` nao suportado nunca pode tentar resolver endpoint remoto.

### Library / Framework Requirements

- Sem dependencia nova.
- Implementacao simples, versionada no repositorio.
- Preferir estruturas tipadas e imutaveis.

### File Structure Requirements

- Frontend:
  - `frontend/src/lib/agent-catalog.ts`
  - `frontend/src/app/(auth)/agents/page.tsx`
  - `frontend/src/app/(auth)/agents/[slug]/page.tsx`
- Backend:
  - `backend/app/services/agent_catalog.py`
  - `backend/app/services/agent_service.py`
  - `backend/app/api/v1/agents_router.py`

### Testing Requirements

- Cobrir alinhamento catalogo x pagina x flow
- Cobrir comportamento de indisponibilidade
- Cobrir slug inexistente

### Previous Story Intelligence

- A antiga `5.7` de renderer registry nao faz mais sentido no novo modelo.
- O catalogo em codigo e o mecanismo que impede o admin de criar paginas arbitrarias so por configuracao.

### Git Intelligence Summary

Commits recentes relevantes:
- `5a28ac5` feat(agents): rewrite agent provider to ADK protocol and add runtime metadata
- `b6b1a18` feat(admin): add runtime metadata fields to agent registry CRUD

Insight acionavel:
- A simplificacao do admin precisa ser compensada por uma fonte de verdade forte no codigo.

### Project Context Reference

- Arquivo `project-context.md` nao encontrado no workspace durante esta execucao.
- Contexto derivado de `epics.md`, `architecture.md`, `ux-design-specification.md` e da decisao de produto desta conversa.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-5.7-Catalogo-de-Modulos-Suportados-pelo-Codigo]
- [Source: _bmad-output/planning-artifacts/architecture.md#Service-Boundaries-Backend]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Agentes-de-IA]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Story criada para manter alinhamento estrutural do novo modelo de agentes por pagina.

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Story nova criada apos substituir o conceito de registry dinamico por catalogo suportado em codigo.
- Implementacao seguiu red-green-refactor: testes escritos primeiro, implementacao minima, regressao validada.

### Completion Notes List

- Catalogo definido como tupla imutavel (frozen dataclass no backend, readonly array no frontend).
- 4 modulos iniciais: trade-analyzer, news-digest, portfolio-advisor, market-pulse.
- Mesmos slugs, configKeys e backendFlows em ambas camadas.
- Frontend: `AgentModule` type + helpers (getBySlug, isSupported, isAvailable).
- Backend: `AgentModule` dataclass + helpers (get_by_slug, resolve_flow, require_supported_slug, is_available).
- `isModuleAvailable` / `is_module_available` verifica se configKey tem valor configurado.
- `require_supported_slug` levanta ValueError para slugs nao suportados (guarda para uso nos flows).
- 22 testes backend + 16 testes frontend cobrindo: consistencia, unicidade, imutabilidade, slug inexistente, chave ausente, chave presente, coerencia cross-layer.
- Zero regressoes: 190 backend + 90 frontend passando.

### File List

- frontend/src/lib/agent-catalog.ts
- frontend/src/lib/agent-catalog.test.ts
- backend/app/services/agent_catalog.py
- backend/tests/services/test_agent_catalog.py
- _bmad-output/implementation-artifacts/5-7-catalogo-de-modulos-suportados-pelo-codigo.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
