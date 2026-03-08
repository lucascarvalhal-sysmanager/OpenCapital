# Story 3.3: Biblioteca de Materiais

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want fazer download de materiais educacionais (PDFs, planilhas),
so that eu tenha acesso a conteudo complementar para estudo offline.

## Acceptance Criteria

1. **Given** um trader autenticado
   **When** o trader acessa `/education/library`
   **Then** lista de materiais e exibida com: titulo, descricao, categoria, tipo de arquivo, tamanho
   **And** materiais filtrados pelo nivel do trader
   **And** botao de download gera signed URL do Firebase Storage
   **And** PDFs podem ser visualizados inline (preview) antes de download
   **And** colecao `education_materials` no Firestore armazena metadados (`fileUrl`, `fileType`, `fileSize`)
2. **Given** um material indisponivel no Storage
   **When** o trader tenta download
   **Then** mensagem de erro amigavel e exibida

## Tasks / Subtasks

- [x] Implementar backend da biblioteca com filtro por nivel (AC: 1, 2)
  - [x] Adicionar metodos em `backend/app/services/education_service.py` para listar materiais por nivel e buscar material por id
  - [x] Filtrar por `trader_level` (nivel do trader e inferiores)
  - [x] Mapear campos minimos: `id`, `title`, `description`, `category`, `file_type`, `file_size`, `file_path`, `trader_level`
  - [x] Validar consistencia de metadados (fallback para campos ausentes sem quebrar contrato)
- [x] Expor endpoints REST para biblioteca (AC: 1, 2)
  - [x] Criar `GET /api/v1/education/library` em `backend/app/api/v1/education_router.py`
  - [x] Criar `POST /api/v1/education/library/{material_id}/download-url` para gerar signed URL por tempo limitado
  - [x] Aplicar RBAC `require_role("trader")`
  - [x] Manter wrapper padrao `{data, meta}` via `success_response`
- [x] Integrar Firebase Storage para signed URLs seguras (AC: 1, 2)
  - [x] Implementar/estender utilitario de storage (ex.: `backend/app/services/file_service.py`) para gerar signed URL
  - [x] Definir TTL da URL (ex.: 5-15 minutos) e retorno de expiracao no payload
  - [x] Tratar material inexistente/no bucket com erro controlado (sem stack trace ao cliente)
- [x] Implementar preview inline de PDF no frontend (AC: 1)
  - [x] Criar rota `frontend/src/app/(auth)/education/library/page.tsx`
  - [x] Criar componentes `MaterialLibrary`, `MaterialCard`, `MaterialPreviewDialog`
  - [x] Para `file_type=pdf`, abrir preview inline (Dialog/Sheet com iframe seguro)
  - [x] Para planilhas, exibir CTA de download direto (sem preview inline)
- [x] Implementar fluxo de download com UX resiliente (AC: 1, 2)
  - [x] Ao clicar em download, chamar endpoint de signed URL e redirecionar para URL temporaria
  - [x] Exibir loading por item durante geracao da URL
  - [x] Exibir mensagem amigavel quando arquivo estiver indisponivel no Storage
  - [x] Evitar quebra da pagina quando um item falhar
- [x] Testes automatizados e regressao (AC: 1, 2)
  - [x] Backend: testes de RBAC, filtro por nivel, contrato de resposta e falha de Storage
  - [x] Backend: testes de geracao de signed URL com TTL e expiracao
  - [x] Frontend: testes de renderizacao da lista, preview PDF, download e erro amigavel
  - [x] Regressao em `education/live` e `education/videos` para manter navegacao coesa

## Dev Notes

### Story Foundation

- Epic: **Epic 3 - Educacao Integrada**.
- Esta story conclui o trilho principal do trader em educacao com **biblioteca de materiais** (FR28) e prepara o terreno para o CRUD admin de educacao (3.4).
- Dependencias funcionais ja prontas para reuso:
  - Story 3.1: base de `education_router.py` e `education_service.py`, RBAC trader, padrao de resposta.
  - Story 3.2: padrao de resiliencia para dependencia externa e organizacao da navegacao `live`/`videos`.

### Story-Specific Requirements

- URL obrigatoria: `/education/library`.
- Fonte de verdade dos metadados: colecao Firestore `education_materials`.
- Download deve ser feito com signed URL temporaria (nao expor caminho publico fixo).
- Preview inline apenas para PDF; planilhas (xlsx/csv) seguem download direto.
- Conteudo deve respeitar nivel do trader (nivel atual + inferiores).

### Technical Requirements

- Contrato sugerido para `GET /api/v1/education/library` (`data`):
  - `materials`: lista de itens com:
    - `id`, `title`, `description`, `category`, `file_type`, `file_size`, `trader_level`, `is_available`
  - `updated_at`
- Contrato sugerido para `POST /api/v1/education/library/{material_id}/download-url` (`data`):
  - `material_id`, `download_url`, `expires_at`, `file_type`
- Se arquivo nao existir no Storage, retornar erro controlado com mensagem amigavel no frontend.
- Nao retornar `file_path` interno do bucket para o frontend quando nao necessario.

### Architecture Compliance

- Seguir fronteiras da arquitetura:
  - Integracoes de infraestrutura no backend (FastAPI + Firebase Admin SDK).
  - Frontend consome apenas API REST via `apiRequest`.
  - Wrapper padrao de API em todas as respostas.
- Regras obrigatorias:
  - Frontend **nunca** escreve direto no Firestore.
  - Verificacao de role trader em todos endpoints de biblioteca do trader.
  - Campos internos/backend em `snake_case`.
  - Logs estruturados sem vazar segredo/chave.

### Library / Framework Requirements

- Stack atual do repo (manter pinned):
  - Frontend: `next@16.0.10`, `react@19.2.0`, `firebase@12.10.0`, `vitest@4.x`
  - Backend: `fastapi==0.135.0`, `firebase-admin==7.1.0`, `httpx==0.28.1`, `pytest==8.4.1`
- Evitar novas dependencias sem necessidade clara.
- Para preview PDF, preferir primitives existentes de UI (`Dialog`) e `iframe` com origem confiavel.

### File Structure Requirements

- Backend (novos/alterados):
  - `backend/app/api/v1/education_router.py` (novas rotas `library` e `download-url`)
  - `backend/app/services/education_service.py` (listagem materiais e regra por nivel)
  - `backend/app/services/file_service.py` (geracao de signed URL; criar se inexistente)
  - `backend/tests/api/test_education_library.py` (novo)
  - `backend/tests/services/test_education_library_service.py` (novo)
  - `backend/tests/services/test_file_service.py` (novo/ajuste)
- Frontend (novos/alterados):
  - `frontend/src/app/(auth)/education/library/page.tsx` (novo)
  - `frontend/src/components/education/MaterialLibrary.tsx` (novo)
  - `frontend/src/components/education/MaterialCard.tsx` (novo)
  - `frontend/src/components/education/MaterialPreviewDialog.tsx` (novo)
  - `frontend/src/components/education/*.test.tsx` (novos testes)
  - `frontend/src/app/(auth)/education/live/page.tsx` e/ou componentes de nav (ajustes de navegacao para incluir biblioteca)

### Testing Requirements

- Backend:
  - Deve retornar somente materiais permitidos por nivel.
  - Deve exigir role trader para endpoints de biblioteca.
  - Deve gerar signed URL com expiracao definida e formato esperado.
  - Deve retornar erro tratavel para material inexistente/indisponivel.
- Frontend:
  - Renderiza lista com titulo, descricao, categoria, tipo e tamanho.
  - Exibe preview inline para PDF.
  - Dispara download com signed URL para tipos suportados.
  - Exibe mensagem amigavel em indisponibilidade.
- Qualidade:
  - Executar testes backend da area de educacao e storage.
  - Executar testes frontend da area de educacao.
  - Executar lint/type-check sem regressao.

### Previous Story Intelligence (from 3.2)

- Padrao atual do dominio educacao:
  - Endpoints trader sob `/api/v1/education/*` com wrapper padrao e RBAC.
  - Service centralizado em `EducationService`.
  - Frontend em App Router `(auth)` com componentes dedicados de educacao.
- Reuso recomendado:
  - Reaplicar padrao de degradacao graciosa utilizado em `videos`.
  - Reaplicar padrao de estado vazio/loading/erro dos componentes de educacao.
  - Preservar consistencia de navegacao entre `live`, `videos` e nova `library`.

### Git Intelligence Summary

Commits mais recentes relevantes:
- `166c0ea` chore(ci): wire Panda Video base URL into backend deploy env
- `e7cf9bd` feat(education): add recorded videos flow with Panda API fallback
- `dda399a` feat(education): implement live classes page and add Capital School nav link

Insights acionaveis para 3.3:
- Dominio de educacao esta ativo em backend e frontend; manter mudancas concentradas nele.
- Existe padrao de resiliencia e fallback no frontend de educacao que deve ser reaproveitado.
- Evitar refatoracoes transversais fora de educacao para reduzir risco de regressao.

### Latest Tech Information

Pesquisa em fontes oficiais (captura em **7 de marco de 2026**):
- Next.js 16:
  - Guia oficial de upgrade atualizado em **11 de fevereiro de 2026**, com mudancas relevantes de runtime/minimos e comportamento de build.
  - Para esta story, implicacao pratica: manter compatibilidade com App Router e evitar abordagens legadas de middleware/proxy sem necessidade.
- FastAPI:
  - Pagina oficial de releases no GitHub mostra evolucao continua da serie `0.12x+` em 2025.
  - Para esta story, manter `fastapi==0.135.0` do repositorio e evitar drift de versao no mesmo PR.
- Firebase Admin Python SDK:
  - Releases oficiais indicam `v7.1.0` (31 jul 2025) como referencia com breaking changes recentes no major 7.
  - Para esta story, manter API atual do SDK ja usada no repo e isolar qualquer upgrade para tarefa dedicada.
- Panda Video:
  - Developer Hub e reference oficial confirmam endpoints de video/listagem em `api-v2` e suporte de embed/player.
  - Para esta story, backend deve continuar como unico integrador e emissor de URL temporaria para download.

### Security / Compliance Notes

- Signed URL com TTL curto (ex.: 10 min) para reduzir risco de compartilhamento indevido.
- Nao expor API keys, bucket internals ou detalhes sensiveis em logs/respostas.
- Validar `material_id` e permissao do usuario antes de gerar URL.
- Em preview PDF, restringir origem e evitar injecao de URL nao confiavel.
- Manter LGPD: acesso apenas ao conteudo permitido pelo perfil/autorizacao.

### Project Context Reference

- `project-context.md` nao encontrado no repositorio.
- Fontes utilizadas:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 3, Story 3.3)
  - `_bmad-output/planning-artifacts/architecture.md` (boundaries, RBAC, API patterns, Firestore/Firebase Storage)
  - `_bmad-output/planning-artifacts/prd.md` (FR28/FR31 e requisitos de educacao)
  - `_bmad-output/planning-artifacts/ux-design-specification.md` (EducationSection e padroes de UX/responsividade)
  - `_bmad-output/implementation-artifacts/3-2-videos-gravados-via-panda-video.md`
  - `_bmad-output/implementation-artifacts/3-1-grade-semanal-e-aulas-ao-vivo-via-zoom.md`
  - `backend/app/services/education_service.py`
  - `backend/app/api/v1/education_router.py`

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-3.3-Biblioteca-de-Materiais]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#EducationSection]
- [Source: _bmad-output/implementation-artifacts/3-2-videos-gravados-via-panda-video.md]
- [Source: _bmad-output/implementation-artifacts/3-1-grade-semanal-e-aulas-ao-vivo-via-zoom.md]
- [Source: https://nextjs.org/docs/app/guides/upgrading/version-16]
- [Source: https://nextjs.org/docs/app/getting-started/upgrading]
- [Source: https://github.com/fastapi/fastapi/releases]
- [Source: https://github.com/firebase/firebase-admin-python/releases]
- [Source: https://docs.pandavideo.com/]
- [Source: https://pandavideo.readme.io/]

## Project Structure Notes

- Alinhamento com estrutura atual:
  - Dominio educacao consolidado em backend (`education_router`, `education_service`) e frontend (`/education/live` e `/education/videos`).
- Variancia intencional nesta story:
  - Introduzir `/education/library` como terceira entrada principal de educacao.
  - Introduzir fluxo de signed URL para downloads (em vez de links estaticos diretos).

## Dev Agent Record

### Agent Model Used

GPT-5 Codex (bmad-agent-bmm-dev)

### Debug Log References

- Workflow executado: `dev-story` para `3-3-biblioteca-de-materiais`.
- RED backend: `cd backend && ../.venv/bin/pytest -q tests/services/test_education_library_service.py tests/services/test_file_service.py tests/api/test_education_library.py` (falha inicial esperada por modulo/rotas ausentes).
- RED frontend: `cd frontend && npm test -- src/components/education/MaterialLibrary.test.tsx src/components/education/MaterialPreviewDialog.test.tsx` (falha inicial esperada por componentes ausentes).
- GREEN backend: `cd backend && ../.venv/bin/pytest -q tests/services/test_education_library_service.py tests/services/test_file_service.py tests/api/test_education_library.py` (11 pass).
- GREEN frontend: `cd frontend && npm test -- src/components/education/MaterialLibrary.test.tsx src/components/education/MaterialPreviewDialog.test.tsx` (4 pass).
- Regressao backend: `cd backend && ../.venv/bin/pytest -q tests` (71 pass).
- Regressao frontend: `cd frontend && npm test` (50 pass).
- Qualidade frontend: `cd frontend && npm run lint` e `cd frontend && npm run type-check` (pass).

### Completion Notes List

- Endpoints `GET /api/v1/education/library` e `POST /api/v1/education/library/{material_id}/download-url` implementados com RBAC trader e wrapper padrao.
- `EducationService` estendido com listagem de materiais por nivel, fallback de metadados e busca por `material_id`.
- `FileService` criado para gerar signed URL com TTL (10 min), incluindo tratamento para caminho invalido e material inexistente.
- Frontend implementado em `/education/library` com listagem de materiais, preview inline para PDF e download seguro por signed URL.
- Navegacao da secao de educacao atualizada para incluir biblioteca nas paginas de aulas ao vivo e gravacoes.
- Testes de servico/API/backend e componentes/frontend adicionados, com regressao completa validada.

### File List

- _bmad-output/implementation-artifacts/3-3-biblioteca-de-materiais.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/app/api/v1/education_router.py
- backend/app/services/education_service.py
- backend/app/services/file_service.py
- backend/tests/api/test_education_library.py
- backend/tests/services/test_education_library_service.py
- backend/tests/services/test_file_service.py
- frontend/src/app/(auth)/education/library/page.tsx
- frontend/src/app/(auth)/education/live/page.tsx
- frontend/src/app/(auth)/education/videos/page.tsx
- frontend/src/components/education/MaterialCard.tsx
- frontend/src/components/education/MaterialLibrary.tsx
- frontend/src/components/education/MaterialLibrary.test.tsx
- frontend/src/components/education/MaterialPreviewDialog.tsx
- frontend/src/components/education/MaterialPreviewDialog.test.tsx

## Change Log

- 2026-03-07: Story criada com status `ready-for-dev` e contexto abrangente para implementacao.
- 2026-03-07: Implementacao concluida (backend + frontend + testes), status atualizado para `review`.
