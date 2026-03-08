# Story 3.2: Videos Gravados via Panda Video

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader,
I want assistir videos educacionais gravados organizados por assunto e categoria,
so that eu aprenda no meu ritmo com conteudo sob demanda.

## Acceptance Criteria

1. **Given** um trader autenticado
   **When** o trader acessa `/education/videos`
   **Then** lista de videos gravados e exibida, organizados por categorias e assuntos
   **And** videos filtrados pelo nivel do trader
   **And** cada card de video exibe: titulo, descricao, categoria, thumbnail
   **And** ao clicar, player Panda Video e exibido via embed (iframe/SDK)
   **And** backend consulta Panda Video API para listagem de videos
   **And** colecao `education_videos` no Firestore armazena metadados (`pandaVideoId`, categoria, nivel)
2. **Given** Panda Video API indisponivel
   **When** o trader acessa a pagina de videos
   **Then** mensagem de fallback `Videos temporariamente indisponiveis` e exibida
   **And** resto da plataforma continua funcional (degradacao graciosa)

## Tasks / Subtasks

- [x] Implementar backend para videos gravados com integracao Panda Video (AC: 1, 2)
  - [x] Estender `backend/app/core/config.py` com variaveis de ambiente Panda (`PANDA_VIDEO_API_BASE_URL`, `PANDA_VIDEO_API_KEY`)
  - [x] Atualizar `backend/.env.example` com novas variaveis
  - [x] Criar cliente HTTP resiliente no dominio de educacao (reuso de `httpx`, timeout e retry)
  - [x] Implementar metodo `list_recorded_videos` em `backend/app/services/education_service.py` com filtro por nivel do trader
  - [x] Definir estrategia de fonte de dados: metadados locais em `education_videos` + enriquecimento/opcional de disponibilidade na Panda API
  - [x] Garantir degradacao graciosa quando Panda API falhar (erro controlado, sem quebrar endpoint)
- [x] Expor endpoint de videos no backend (AC: 1, 2)
  - [x] Adicionar `GET /api/v1/education/videos` em `backend/app/api/v1/education_router.py`
  - [x] Reaplicar `require_role("trader")`
  - [x] Manter wrapper padrao `{data, meta}` via `success_response`
  - [x] Garantir shape de resposta consistente para frontend (sem acoplamento a payload bruto da Panda API)
- [x] Persistencia e modelo de metadados em Firestore (AC: 1)
  - [x] Validar estrutura da colecao `education_videos` (campos minimos: `title`, `description`, `category`, `subject`, `thumbnail_url`, `panda_video_id`, `trader_level`, `is_active`)
  - [x] Definir fallback para casos sem thumbnail/descricao
  - [x] Ordenar por categoria + prioridade/data para UX previsivel
- [x] Implementar tela de videos gravados no frontend (AC: 1, 2)
  - [x] Criar rota `frontend/src/app/(auth)/education/videos/page.tsx`
  - [x] Manter pagina `education/live` focada em aulas ao vivo e ajustar tabs/links para navegar corretamente para `videos`
  - [x] Criar componentes para listagem e player (`RecordedVideoCard`, `RecordedVideosGrid`, `PandaVideoEmbed`)
  - [x] Consumir `GET /api/v1/education/videos` via `apiRequest`
  - [x] Renderizar cards com titulo, descricao, categoria e thumbnail
  - [x] Abrir player Panda Video por embed com fallback de erro amigavel
- [x] Implementar filtro por nivel e estados de interface (AC: 1, 2)
  - [x] Exibir apenas videos permitidos ao nivel do trader (nivel atual e inferiores)
  - [x] Implementar `skeleton` durante carregamento
  - [x] Implementar estado vazio quando nao houver videos para o nivel
  - [x] Implementar fallback literal: `Videos temporariamente indisponiveis`
- [x] Testes automatizados e verificacoes de regressao (AC: 1, 2)
  - [x] Backend: testes de RBAC, contrato de resposta, filtro por nivel, indisponibilidade Panda API
  - [x] Frontend: testes de renderizacao dos cards, abertura de embed e fallback
  - [x] Garantir que `/education/live` continua funcional apos ajuste de navegacao
  - [x] Rodar `pytest -q backend/tests/services/test_education_service.py backend/tests/api/test_education_live.py` + novos testes de videos
  - [x] Rodar `npm test` com testes de educacao

## Dev Notes

### Story Foundation

- Epic: **Epic 3 - Educacao Integrada**.
- Objetivo desta story: introduzir trilha de **videos sob demanda** mantendo separacao de responsabilidades:
  - `live`: Zoom/aulas ao vivo
  - `videos`: Panda Video (gravados)
- Valor de negocio direto: desbloquear FR26 e preparar base para administracao de conteudo em 3.4.

### Story-Specific Requirements

- URL obrigatoria: `/education/videos`.
- A lista precisa vir organizada por categoria/assunto para reduzir friccao de descoberta.
- O filtro por nivel do trader segue regra ja aplicada em `education/live`: usuario ve conteudo do proprio nivel e inferior.
- A indisponibilidade do provedor externo (Panda) nao pode derrubar a pagina inteira.

### Technical Requirements

- Backend deve continuar centralizando regras de acesso e integracao externa.
- Evitar chamada direta da Panda API no frontend; manter segredo no backend.
- Contrato sugerido para `GET /api/v1/education/videos` (campo `data`):
  - `videos`: lista de itens com:
    - `id`, `title`, `description`, `category`, `subject`, `thumbnail_url`, `panda_video_id`, `embed_url`, `duration_seconds`, `trader_level`, `is_available`
  - `source_status`: `ok | partial | unavailable`
  - `updated_at`
- Em caso de falha externa total, endpoint deve retornar sucesso com `videos: []` e `source_status: "unavailable"` para permitir fallback de UX sem quebrar o app shell.

### Architecture Compliance

- Seguir fronteiras definidas na arquitetura:
  - Integracao Panda API apenas via `education_service`.
  - Rotas em `backend/app/api/v1/education_router.py`.
  - Frontend consome backend via `apiRequest`.
  - Wrapper de resposta padronizado em todas as respostas.
- Regras obrigatorias:
  - Frontend **nunca** escreve diretamente no Firestore.
  - Campos backend/Firestore em `snake_case`.
  - RBAC via `require_role` em endpoint trader.
  - Degradacao graciosa obrigatoria para dependencia externa.

### Library / Framework Requirements

- Manter stack existente do projeto (sem novas libs se nao houver necessidade real):
  - Frontend: `next@16.0.10`, `react@19.2.0`, `firebase@12.10.0`, `vitest@4.x`
  - Backend: `fastapi==0.135.0`, `httpx==0.28.1`, `firebase-admin==7.1.0`, `pytest==8.4.1`
- Integracao com Panda Video via `httpx` no backend.
- Timeouts e retries devem ser configuraveis para proteger latencia e evitar bloqueio de request.

### File Structure Requirements

- Backend (novos/alterados):
  - `backend/app/core/config.py` (novas env vars Panda)
  - `backend/.env.example` (novas env vars)
  - `backend/app/api/v1/education_router.py` (novo endpoint `/videos`)
  - `backend/app/services/education_service.py` (metodo listagem videos + resiliencia)
  - `backend/tests/api/test_education_videos.py` (novo)
  - `backend/tests/services/test_education_videos_service.py` (novo)
- Frontend (novos/alterados):
  - `frontend/src/app/(auth)/education/videos/page.tsx` (novo)
  - `frontend/src/app/(auth)/education/live/page.tsx` (ajuste de navegacao/tabs)
  - `frontend/src/components/education/RecordedVideoCard.tsx` (novo)
  - `frontend/src/components/education/RecordedVideosGrid.tsx` (novo)
  - `frontend/src/components/education/PandaVideoEmbed.tsx` (novo)
  - `frontend/src/components/education/*.test.tsx` (novos testes)
  - `frontend/src/components/app-header.tsx` (validar navegacao principal caso necessario)

### Testing Requirements

- Backend:
  - Valida role trader obrigatoria para `/education/videos`.
  - Filtra por nivel do usuario corretamente.
  - Garante resposta estavel quando Panda indisponivel (`source_status: unavailable`).
  - Nao vaza segredo/token da Panda em logs ou payload.
- Frontend:
  - Renderiza grade/lista de videos com campos esperados.
  - Exibe player embed ao selecionar video.
  - Exibe fallback literal em indisponibilidade.
  - Mantem funcionamento de `/education/live` sem regressao.
- Qualidade:
  - Rodar lint e type-check em frontend.
  - Executar conjunto minimo de testes backend/frontend da area de educacao.

### Security / Compliance Notes

- `PANDA_VIDEO_API_KEY` deve ficar somente em backend/env/secret manager.
- Evitar injetar HTML dinamico nao confiavel no embed.
- Validar e sanitizar URLs antes de renderizar iframe.
- Seguir politica de CORS e headers existentes no backend.

### Previous Story Intelligence (from 3.1)

- 3.1 estabeleceu `education_router.py` e `education_service.py` com:
  - filtro por nivel do trader
  - RBAC trader
  - wrapper padrao
  - testes backend e frontend dedicados
- Padrao de implementacao a preservar:
  - pagina em App Router dentro de `(auth)`
  - componentes de educacao separados
  - uso de `apiRequest` para chamadas autenticadas
- Ajuste recomendado para 3.2:
  - remover/mock opcional de dados na experiencia de gravacoes para evitar confusao em ambiente real
  - manter dados reais como fonte principal e fallback explicito apenas para indisponibilidade externa

### Git Intelligence Summary

- Commits recentes mostram foco em UX/dashboard e entrega da story 3.1 (`feat(education): implement live classes page...`).
- Implicacoes para 3.2:
  - preservar linguagem visual ja aplicada em educacao
  - reutilizar organizacao de testes adotada em 3.1
  - evitar refatoracoes amplas fora do dominio educacao para reduzir risco de regressao

### Latest Tech Information

- Atualizacoes recentes relevantes (fontes oficiais):
  - Next.js 16 teve advisory de seguranca para middleware em Abril/2025; patch recomendado em `>=14.2.25`, `>=15.2.3`, `>=13.5.9` (CVE-2025-29927). Como o projeto ja usa `16.0.10`, manter atualizacao em dia e seguir patches de seguranca.
  - FastAPI segue releases frequentes; manter compatibilidade com `pydantic v2` e validar changelog antes de upgrade.
  - `firebase-admin-python` tambem recebe releases frequentes; evitar APIs deprecated e revisar notas de versao em upgrades.
- Para esta story, **nao** atualizar dependencias automaticamente; implementar com versoes pinadas do repositorio e abrir tarefa separada para upgrade quando necessario.

### Project Context Reference

- `project-context.md` nao encontrado no repositorio.
- Fontes usadas para esta story:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 3, Story 3.2)
  - `_bmad-output/planning-artifacts/architecture.md` (integracao Panda, boundaries, RBAC, degradacao)
  - `_bmad-output/planning-artifacts/ux-design-specification.md` (padrao de EducationSection e videos gravados)
  - `_bmad-output/implementation-artifacts/3-1-grade-semanal-e-aulas-ao-vivo-via-zoom.md` (aprendizados tecnicos e padroes)
  - `backend/app/services/education_service.py` e `backend/app/api/v1/education_router.py` (baseline atual)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-3.2-Videos-Gravados-via-Panda-Video]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Process-Patterns]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#EducationSection]
- [Source: _bmad-output/implementation-artifacts/3-1-grade-semanal-e-aulas-ao-vivo-via-zoom.md]
- [Source: backend/app/services/education_service.py]
- [Source: https://nextjs.org/blog/cve-2025-29927]
- [Source: https://github.com/fastapi/fastapi/releases]
- [Source: https://github.com/firebase/firebase-admin-python/releases]

## Project Structure Notes

- Alinhamento com estrutura atual:
  - dominio educacao ativo em backend e frontend
  - header principal ja expoe entrada para Capital School
- Variancia intencional para 3.2:
  - separar claramente pagina de gravacoes (`/education/videos`) da pagina de aulas ao vivo (`/education/live`)
  - evitar misturar responsabilidades no mesmo componente/pagina

## Dev Agent Record

### Agent Model Used

GPT-5 Codex (bmad-agent-bmm-dev)

### Debug Log References

- Workflow executado: `dev-story` para `3-2-videos-gravados-via-panda-video`.
- RED backend: `.venv/bin/pytest -q backend/tests/services/test_education_videos_service.py backend/tests/api/test_education_videos.py` (5 falhas iniciais esperadas).
- GREEN backend: `.venv/bin/pytest -q backend/tests/services/test_education_videos_service.py backend/tests/api/test_education_videos.py` (5 pass).
- Regressao backend: `.venv/bin/pytest -q backend/tests` (60 pass).
- Lint backend: `.venv/bin/ruff check backend` (pass).
- Testes frontend (targeted): `npm test -- src/components/education/RecordedVideoCard.test.tsx src/components/education/PandaVideoEmbed.test.tsx src/components/education/RecordedVideosGrid.test.tsx src/components/education/LiveClassCard.test.tsx src/components/education/WeeklySchedule.test.tsx` (9 pass).
- Regressao frontend: `npm test` (46 pass).
- Qualidade frontend: `npm run lint` e `npm run type-check` (pass).

### Completion Notes List

- Endpoint `GET /api/v1/education/videos` implementado com RBAC trader e wrapper padrao `{data, meta}`.
- `EducationService.list_recorded_videos` implementado com:
  - filtro por nivel do trader;
  - leitura da colecao `education_videos`;
  - ordenacao por categoria/titulo;
  - consulta da Panda Video API para index de disponibilidade;
  - degradacao graciosa com `source_status: unavailable` e lista vazia em falha externa.
- Configuracao Panda adicionada em `Settings` e `backend/.env.example`.
- Nova pagina `/education/videos` implementada com listagem de cards, player embed e fallback literal `Videos temporariamente indisponiveis`.
- Navegacao de `education/live` ajustada para separar aulas ao vivo e gravacoes.
- Testes backend/frontend adicionados e suites de regressao executadas sem falhas.

### File List

- backend/.env.example
- backend/app/api/v1/education_router.py
- backend/app/core/config.py
- backend/app/services/education_service.py
- backend/tests/api/test_education_videos.py
- backend/tests/services/test_education_videos_service.py
- frontend/src/app/(auth)/education/live/page.tsx
- frontend/src/app/(auth)/education/videos/page.tsx
- frontend/src/components/education/PandaVideoEmbed.test.tsx
- frontend/src/components/education/PandaVideoEmbed.tsx
- frontend/src/components/education/RecordedVideoCard.test.tsx
- frontend/src/components/education/RecordedVideoCard.tsx
- frontend/src/components/education/RecordedVideosGrid.test.tsx
- frontend/src/components/education/RecordedVideosGrid.tsx
- _bmad-output/implementation-artifacts/3-2-videos-gravados-via-panda-video.md
- _bmad-output/implementation-artifacts/sprint-status.yaml

## Change Log

- 2026-03-07: Story criada com status `ready-for-dev` e contexto tecnico abrangente para implementacao.
- 2026-03-07: Implementacao concluida (backend + frontend + testes), story movida para `review`.
