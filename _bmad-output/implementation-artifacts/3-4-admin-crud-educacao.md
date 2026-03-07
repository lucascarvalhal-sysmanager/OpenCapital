# Story 3.4: Admin CRUD Educacao

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a admin,
I want cadastrar, editar e remover aulas ao vivo, videos e materiais da biblioteca,
so that eu gerencie todo o conteudo educacional da plataforma.

## Acceptance Criteria

1. **Given** um admin autenticado em `/admin/education`
   **When** o admin gerencia aulas ao vivo
   **Then** CRUD completo de aulas: titulo, professor, categoria, link Zoom, horario, duracao, nivel do trader
   **And** dados salvos na colecao `education_live_classes`
2. **Given** um admin gerenciando videos
   **When** o admin cadastra ou edita video
   **Then** formulario aceita: titulo, descricao, categoria, assunto, nivel, pandaVideoId
   **And** backend valida existencia do video na Panda Video API
   **And** metadados salvos na colecao `education_videos`
3. **Given** um admin gerenciando biblioteca
   **When** o admin faz upload de material
   **Then** arquivo (PDF ou planilha) e enviado ao Firebase Storage via backend (`file_service`)
   **And** metadados salvos na colecao `education_materials` com fileUrl, fileType, fileSize
   **And** admin pode editar metadados e remover materiais
4. **Given** um admin configurando conteudo por nivel
   **When** o admin define nivel para qualquer conteudo educacional
   **Then** campo `traderLevel` e salvo no documento
   **And** traders so veem conteudo do seu nivel ou inferior

## Tasks / Subtasks

- [ ] Estruturar backend admin de educacao com RBAC e contratos consistentes (AC: 1, 2, 3, 4)
- [ ] Criar router admin dedicado (ex.: `backend/app/api/v1/admin_education_router.py`) com `require_role("admin")`
- [ ] Registrar router no `backend/app/main.py`
- [ ] Definir endpoints REST minimos:
- [ ] `GET /api/v1/admin/education/live`, `POST /api/v1/admin/education/live`, `PUT /api/v1/admin/education/live/{id}`, `DELETE /api/v1/admin/education/live/{id}`
- [ ] `GET /api/v1/admin/education/videos`, `POST /api/v1/admin/education/videos`, `PUT /api/v1/admin/education/videos/{id}`, `DELETE /api/v1/admin/education/videos/{id}`
- [ ] `GET /api/v1/admin/education/materials`, `POST /api/v1/admin/education/materials`, `PUT /api/v1/admin/education/materials/{id}`, `DELETE /api/v1/admin/education/materials/{id}`
- [ ] Manter wrapper padrao `{data, meta}` e erros padronizados via `AppException`
- [ ] Expandir service de educacao para operacoes admin e reuso de regras (AC: 1, 2, 3, 4)
- [ ] Extrair/centralizar validacoes de nivel (`iniciante`, `intermediario`, `avancado`) e normalizacao de payload
- [ ] Implementar CRUD de `education_live_classes` com validacao de horario ISO, `duration_minutes > 0`, `zoom_link` obrigatorio
- [ ] Implementar CRUD de `education_videos` com validacao de campos obrigatorios e `panda_video_id`
- [ ] Implementar validacao de existencia do video na Panda Video API antes de persistir `education_videos`
- [ ] Implementar CRUD de `education_materials` com upload via backend para Firebase Storage e persistencia de metadados
- [ ] Proibir persistencia de path/bucket inseguros vindos do frontend; path final deve ser construida no backend
- [ ] Integrar upload de materiais com `FileService` (AC: 3)
- [ ] Adicionar metodo em `file_service.py` para upload seguro (content-type whitelist, max size, path naming por dominio)
- [ ] Salvar metadados de retorno (`file_url`, `file_type`, `file_size`, `storage_path`) em `education_materials`
- [ ] Para update de material, suportar edicao sem reupload e reupload opcional
- [ ] Para delete de material, remover metadado no Firestore e apagar arquivo no Storage quando houver `storage_path`
- [ ] Construir UI admin de educacao no frontend (AC: 1, 2, 3, 4)
- [ ] Criar rota protegida `frontend/src/app/(admin)/admin/education/page.tsx`
- [ ] Criar composicao de UI com tabs/secoes para `Aulas ao vivo`, `Videos`, `Biblioteca`
- [ ] Implementar formularios CRUD com React Hook Form + Zod para cada tipo de conteudo
- [ ] Implementar fluxo de upload de arquivo para materiais (PDF/XLSX/CSV), progresso e tratamento de erro amigavel
- [ ] Exibir listagens com filtros basicos (categoria, nivel, status) e acoes `Editar`/`Excluir`
- [ ] Preservar consistencia visual com paginas ja existentes de educacao (`live`, `videos`, `library`)
- [ ] Testes automatizados e regressao (AC: 1, 2, 3, 4)
- [ ] Backend: testes de autorizacao admin e bloqueio para roles nao-admin
- [ ] Backend: testes CRUD para live/videos/materials e validacoes de schema
- [ ] Backend: testes de validacao Panda Video (sucesso, parcial, indisponivel) para criacao/edicao de videos
- [ ] Backend: testes de upload/remocao de materiais no `file_service`
- [ ] Frontend: testes dos formularios, validacao, feedback de erro e fluxo de upload
- [ ] Executar regressao em `/education/live`, `/education/videos`, `/education/library` para garantir que filtros por nivel continuam corretos

## Dev Notes

### Story Foundation

- Epic: **Epic 3 - Educacao Integrada**.
- Objetivo central: abrir trilha admin completa para gerenciar os tres blocos de conteudo da educacao (aulas ao vivo, videos gravados e biblioteca), fechando FR29/FR30/FR31.
- Dependencias ja prontas:
- Story 3.1: leitura trader de aulas ao vivo e estrutura de `education_router`/`EducationService`.
- Story 3.2: leitura trader de videos e padrao de fallback da Panda Video API.
- Story 3.3: leitura trader da biblioteca, signed URL e `FileService`.

### Technical Requirements

- **Backend**
- Toda escrita de conteudo educacional deve ocorrer via backend (Admin SDK), nunca via frontend direto no Firestore.
- Endpoints admin devem usar `require_role("admin")`.
- Payloads e respostas em `snake_case` no backend/API.
- Persistencia em colecoes:
- `education_live_classes`
- `education_videos`
- `education_materials`
- Campos minimos esperados por dominio:
- Live: `title`, `professor`, `category`, `zoom_link`, `scheduled_at`, `duration_minutes`, `trader_level`, `is_active`, `updated_at`
- Videos: `title`, `description`, `category`, `subject`, `panda_video_id`, `embed_url` (opcional), `duration_seconds` (opcional), `trader_level`, `is_active`, `updated_at`
- Materials: `title`, `description`, `category`, `trader_level`, `file_url`, `file_type`, `file_size`, `storage_path`, `is_active`, `updated_at`
- Na validacao Panda Video, falhas de indisponibilidade externa devem retornar erro claro e rastreavel sem vazar segredo.
- Upload de materiais deve permitir apenas tipos aprovados (PDF, XLSX, CSV) com limite de tamanho definido em configuracao.

### Architecture Compliance

- Seguir boundaries definidos na arquitetura:
- Router em `backend/app/api/v1/*`
- Regras de negocio em `backend/app/services/*`
- Integracao externa concentrada em service (`file_service`, `education_service`)
- Frontend em `frontend/src/app/(admin)/admin/education/*` com componentes dedicados
- Manter padrao de erro e sucesso existente (`success_response` / `AppException`).
- Manter compatibilidade com RBAC existente (roles: trader, operador, admin, suporte).
- Nao quebrar endpoints trader atuais de educacao.

### Library / Framework Requirements

- Backend:
- `fastapi==0.135.0`
- `firebase-admin==7.1.0`
- `httpx==0.28.1`
- Frontend:
- `next@16.0.10`
- `react@19.2.0`
- `react-hook-form@7.x`
- `zod@4.x`
- Nao introduzir novas dependencias sem necessidade clara.
- Reusar componentes UI existentes (`Card`, `Tabs`, `Dialog`, `Button`, `Input`, `Select`).

### File Structure Requirements

- Backend (novos/alterados esperados):
- `backend/app/api/v1/admin_education_router.py` (novo)
- `backend/app/services/education_service.py` (expansao CRUD admin)
- `backend/app/services/file_service.py` (upload/delete para materiais)
- `backend/app/main.py` (registro do novo router)
- `backend/tests/api/test_admin_education_router.py` (novo)
- `backend/tests/services/test_admin_education_service.py` (novo)
- `backend/tests/services/test_file_service.py` (ajustes para upload/delete)
- Frontend (novos/alterados esperados):
- `frontend/src/app/(admin)/admin/education/page.tsx` (novo)
- `frontend/src/components/admin/education/*` (novos componentes de lista/form/dialog por dominio)
- `frontend/src/lib/api-client.ts` (reuso, sem quebra de contrato)
- `frontend/src/components/app-header.tsx` (apenas se precisar expor navegação admin education)
- testes em `frontend/src/components/admin/education/*.test.tsx`

### Testing Requirements

- Backend:
- Deve negar acesso para token sem role admin.
- CRUD de live/videos/materials deve cobrir create/read/update/delete + validacao de campos obrigatorios.
- Deve validar `panda_video_id` na criacao/edicao de videos.
- Deve validar tipos de arquivo e limites de upload para materiais.
- Deve manter resposta no wrapper padrao.
- Frontend:
- Formularios devem validar inputs obrigatorios e impedir submit invalido.
- Fluxo de upload deve exibir estado de loading e erro amigavel.
- Acoes de exclusao devem pedir confirmacao.
- Integracao:
- Regressao nas rotas trader de educacao para garantir nao regressao funcional.

### Previous Story Intelligence

- Da story 3.3:
- `EducationService` ja contem normalizacao de nivel e padrao de listagem por colecao; expandir ao inves de criar service paralelo.
- `FileService` ja gera signed URLs; estender para upload/delete mantendo a mesma abordagem de seguranca.
- Padrão de UX existente privilegia estados de loading/erro com componentes dedicados; manter comportamento equivalente no admin.
- Da story 3.2:
- Fallback de integracao externa (Panda API) ja existe; reaproveitar a estrategia para validar `panda_video_id` sem bloquear todo o modulo quando a API estiver indisponivel.

### Git Intelligence Summary

- Commits recentes relevantes:
- `f07b0c3` feat(education): implement materials library with signed download URLs
- `166c0ea` chore(ci): wire Panda Video base URL into backend deploy env
- `e7cf9bd` feat(education): add recorded videos flow with Panda API fallback
- `dda399a` feat(education): implement live classes page and add Capital School nav link
- `1ffb123` feat(ui): fix primary button contrast and add light/dark theme toggle
- Insights acionaveis:
- Dominio de educacao ja esta consolidado em `education_service.py` e `education_router.py`; manter coesao.
- Integracao Panda ja usa envs no deploy; nao hardcodar URLs/chaves.
- UI recente prioriza feedback visual limpo e consistencia de tokens; seguir padrao para a pagina admin.

### Latest Tech Information

Pesquisa em fontes oficiais em **2026-03-07**:
- Next.js 16:
- Guia de upgrade oficial confirma foco no App Router e ajustes de runtime/build para projetos em v16.
- Implicacao: manter implementacao em App Router e evitar caminhos legados.
- FastAPI:
- Pagina oficial de releases indica evolucao continua da linha 0.12x+.
- Implicacao: manter pin atual do projeto (`0.135.0`) nesta story para evitar drift.
- Firebase Admin Python:
- Releases oficiais indicam linha major 7 consolidada.
- Implicacao: manter `7.1.0` e evitar upgrade de SDK dentro desta entrega.
- Panda Video API:
- Referencias oficiais da API confirmam endpoint de videos e fluxo de embed/player.
- Implicacao: manter validacao de video via backend e nao depender de validacoes client-side.

### Security / Compliance Notes

- RBAC admin obrigatorio em todos endpoints de escrita de educacao.
- Nao expor chaves Panda/Firebase em payload/log.
- Validar mimetype e extensao no upload de materiais.
- Sanitizar nomes de arquivo e impedir path traversal.
- Manter trilha de auditoria minima (`created_at`, `updated_at`, `created_by`, `updated_by`) nos documentos de conteudo.

### Project Structure Notes

- Alinhado com arquitetura alvo:
- backend em `app/api/v1` + `app/services`
- frontend admin em `app/(admin)/admin/*`
- colecoes Firestore por dominio de educacao
- Variancia detectada:
- hoje existe apenas rota admin placeholder (`/admin`) sem CRUD real de educacao.
- esta story deve introduzir o primeiro modulo admin funcional de conteudo.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-3.4-Admin-CRUD-Educacao]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/architecture.md#Data-Architecture]
- [Source: _bmad-output/planning-artifacts/architecture.md#API--Communication-Patterns]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#AdminPanel]
- [Source: _bmad-output/implementation-artifacts/3-3-biblioteca-de-materiais.md]
- [Source: _bmad-output/implementation-artifacts/3-2-videos-gravados-via-panda-video.md]
- [Source: https://nextjs.org/docs/app/guides/upgrading/version-16]
- [Source: https://github.com/fastapi/fastapi/releases]
- [Source: https://github.com/firebase/firebase-admin-python/releases]
- [Source: https://docs.pandavideo.com/]
- [Source: https://pandavideo.readme.io/]

## Story Completion Status

- Story status definido para `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

## Dev Agent Record

### Agent Model Used

GPT-5 Codex (bmad-agent-bmm-create-story)

### Debug Log References

- Workflow executado: `create-story` para `3-4-admin-crud-educacao`.
- Artefatos analisados: epics, architecture, prd, ux, story 3.3, historico git recente.
- Pesquisa tecnica validada em fontes oficiais para Next.js, FastAPI, Firebase Admin SDK e Panda Video.

### Completion Notes List

- Story gerada com contexto completo para implementacao sem depender de artefatos externos.
- Guardrails de arquitetura, seguranca, estrutura de arquivos e testes documentados.
- Status no sprint atualizado para `ready-for-dev`.

### File List

- _bmad-output/implementation-artifacts/3-4-admin-crud-educacao.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
