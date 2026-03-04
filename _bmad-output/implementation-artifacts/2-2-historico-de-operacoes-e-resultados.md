# Story 2.2: Historico de Operacoes e Resultados

Status: review

## Story

As a trader,
I want consultar o historico completo das minhas operacoes com filtros,
so that eu possa analisar meus resultados e entender minha evolucao.

## Acceptance Criteria (BDD)

1. **Given** o trader esta logado e acessa a secao de historico **When** a pagina de historico e carregada **Then** uma tabela lista todas as operacoes do trader (data, ativo, mercado, tipo, entrada, saida, resultado, agente responsavel).
2. **And** filtros estao disponiveis: por data (range), por ativo, por mercado (B3, indice, cripto), por resultado (lucro/prejuizo).
3. **And** ordenacao por coluna esta disponivel.
4. **And** paginacao e implementada para grandes volumes de dados.
5. **And** cada operacao exibe a recomendacao do agente associada (se houver).
6. **And** exportacao dos dados filtrados e possivel (CSV).
7. **And** tabela usa headers acessiveis e navegacao por teclado.
8. **And** dados financeiros individuais sao isolados - trader ve apenas seus proprios dados.

## Tasks / Subtasks

- [x] Task 1: Modelo/contrato de operacoes (AC: 1, 5, 8)
  - [x] 1.1 Definir estrutura de operacao com campos obrigatorios do AC.
  - [x] 1.2 Expor endpoint `GET /api/v1/trader/operations` com isolamento por usuario.
  - [x] 1.3 Incluir recomendacao associada no payload quando existir.

- [x] Task 2: Filtros, ordenacao e paginacao (AC: 2, 3, 4)
  - [x] 2.1 Suportar filtros por range de data, ativo, mercado e resultado.
  - [x] 2.2 Implementar ordenacao por colunas chave.
  - [x] 2.3 Implementar paginacao (`page`, `pageSize`, `total`, `totalPages`).

- [x] Task 3: Exportacao CSV (AC: 6)
  - [x] 3.1 Criar endpoint de exportacao com os filtros aplicados.
  - [x] 3.2 Garantir formato CSV consistente e seguro.

- [x] Task 4: Frontend historico (AC: 1, 2, 3, 4, 5, 7)
  - [x] 4.1 Criar pagina/componente de historico com tabela acessivel.
  - [x] 4.2 Implementar UI de filtros, ordenacao e paginacao.
  - [x] 4.3 Implementar acao de exportacao CSV.

- [x] Task 5: Testes (AC: 1-8)
  - [x] 5.1 Backend: contrato, filtros, ordenacao, paginacao e isolamento por usuario.
  - [x] 5.2 Frontend: render, interacao de filtros/ordenacao/paginacao e acessibilidade basica.
  - [x] 5.3 Contrato: manter wrapper `{data,error,meta}` nas rotas novas.

## Dev Notes

- Reusar padroes de auth/guards e contrato API ja aplicados nas stories 1.x e 2.1.
- Manter estrutura de resposta camelCase no frontend com transformacao via `api-client`.
- Priorizar isolamento por `user_id` em todas as consultas de historico.

## References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 2.2: Historico de Operacoes e Resultados]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/implementation-artifacts/2-1-dashboard-principal-carteira-vs-cdi-e-metricas.md]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Completion Notes List

- Implementado modelo `Operation` com isolamento por `user_id`, recomendacao opcional e constraints de mercado/tipo.
- Implementado `GET /api/v1/trader/operations` com filtros (`startDate`, `endDate`, `asset`, `market`, `result`), ordenacao e paginacao.
- Implementado `GET /api/v1/trader/operations/export` com CSV filtrado e sanitizacao de celulas para evitar formula injection.
- Criado frontend de historico em `/trader/history` com tabela acessivel, headers navegaveis por teclado, filtros, ordenacao, paginacao e exportacao CSV.
- Adicionada cobertura backend e frontend para AC 1-8 e contrato `{data,error,meta}`.
- Validacoes executadas com sucesso:
  - `backend: .venv/bin/pytest -q` (74 passed)
  - `frontend: npm test` (36 passed)
  - `frontend: npm run lint` (0 errors, 2 warnings pre-existentes em `schema-validation.test.ts`)

### File List

- backend/app/models/operation.py (new)
- backend/app/models/__init__.py (modified)
- backend/app/services/operations_service.py (new)
- backend/app/api/v1/auth_router.py (modified)
- backend/tests/test_operations.py (new)
- frontend/src/lib/operations.ts (new)
- frontend/src/components/operations-history.tsx (new)
- frontend/src/app/trader/history/page.tsx (new)
- frontend/src/app/page.tsx (modified)
- frontend/src/__tests__/operations-history.test.tsx (new)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- _bmad-output/implementation-artifacts/2-2-historico-de-operacoes-e-resultados.md (modified)

## Change Log

- 2026-03-04: Implementacao completa da story 2.2 (backend + frontend + testes) e status alterado para `review`.
