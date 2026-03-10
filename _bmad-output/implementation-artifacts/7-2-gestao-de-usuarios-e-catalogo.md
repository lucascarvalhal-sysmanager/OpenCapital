# Story 7.2: Gestao de Usuarios e Catalogo

Status: review

## Story

As a admin,
I want gerenciar usuarios da plataforma e o catalogo de cursos/produtos,
so that eu tenha controle completo sobre a base de usuarios e ofertas.

## Acceptance Criteria

1. **Given** um admin em `/admin/users` **When** o admin acessa a gestao de usuarios **Then** lista paginada de usuarios com: nome, email, role, nivel, status da subscription, data de cadastro **And** busca por nome ou email **And** filtros por role, nivel e status **And** admin pode visualizar detalhes completos do usuario **And** admin pode alterar role do usuario (via Firebase Auth custom claims pelo backend) **And** admin pode desativar/reativar usuario

2. **Given** um admin em `/admin/education` (secao catalogo) **When** o admin gerencia cursos e produtos **Then** CRUD de cursos/produtos com: titulo, descricao, categoria, nivel, status (ativo/inativo) **And** associacao de conteudo educacional (videos, aulas, materiais) a cursos

## Tasks / Subtasks

- [x] Task 1: Backend - Criar admin_users_service.py (AC: #1)
  - [x] 1.1 Criar service que lista usuarios do Firestore com paginacao in-memory (seguir padrao de admin_audit_logs_service.py)
  - [x] 1.2 Suportar filtros: role, trader_level, subscription_status, busca por nome/email
  - [x] 1.3 Metodo get_user(uid) retornando perfil completo do Firestore + Firebase Auth claims
  - [x] 1.4 Metodo update_user_role(uid, new_role) — atualiza custom claims no Firebase Auth via auth_service pattern
  - [x] 1.5 Metodo toggle_user_status(uid, is_active) — desativa/reativa usuario (campo `is_active` no Firestore + revoga claims se desativado)
  - [x] 1.6 Retornar response com pagination structure: `{users: [...], pagination: {page, page_size, total, total_pages, has_next}}`

- [x] Task 2: Backend - Criar admin_users_router.py (AC: #1)
  - [x] 2.1 GET /api/v1/admin/users com query params: page, page_size, role, level, status, search
  - [x] 2.2 GET /api/v1/admin/users/{uid} para detalhes do usuario
  - [x] 2.3 PATCH /api/v1/admin/users/{uid}/role com body {role: string} — ALLOWED_ROLES = {"trader", "operador", "admin", "suporte"}
  - [x] 2.4 PATCH /api/v1/admin/users/{uid}/status com body {is_active: boolean}
  - [x] 2.5 Proteger todos com require_role("admin")
  - [x] 2.6 Criar schemas Pydantic em backend/app/schemas/admin_users.py
  - [x] 2.7 Registrar router em main.py

- [x] Task 3: Frontend - Criar pagina /admin/users (AC: #1)
  - [x] 3.1 Criar page.tsx em frontend/src/app/(admin)/admin/users/page.tsx usando AdminPageShell
  - [x] 3.2 Tabela paginada de usuarios com colunas: nome, email, role (badge), nivel, subscription (badge), data cadastro
  - [x] 3.3 Barra de busca por nome/email + filtros por role, nivel, status (selects)
  - [x] 3.4 Dialog/drawer de detalhes do usuario ao clicar em uma linha
  - [x] 3.5 Acoes no dialog: alterar role (select com ALLOWED_ROLES), toggle ativo/inativo
  - [x] 3.6 Paginacao Previous/Next com "Pagina X de Y"
  - [x] 3.7 Skeleton loading durante carregamento

- [x] Task 4: Frontend - Atualizar navegacao admin (AC: #1)
  - [x] 4.1 Adicionar modulo "Usuarios" na constante MODULES do /admin/page.tsx com icon Users, accent from-rose-500/20, tag "Usuarios"
  - [x] 4.2 Adicionar link na nav do app-header.tsx se necessario

- [x] Task 5: AC #2 - Catalogo de cursos (SCOPED DOWN)
  - [x] 5.1 NAO implementar nesta story — o CRUD de educacao ja existe em /admin/education
  - [x] 5.2 Se necessario, apenas adicionar campo "curso" como agrupador nos forms existentes de aulas/videos/materiais
  - [x] 5.3 Decisao: AC #2 ja esta parcialmente coberta pelo admin de educacao existente (Epic 3, Story 3-4). Verificar se precisa de algo adicional ou se ja esta completo.

- [x] Task 6: Testes (AC: #1)
  - [x] 6.1 Testes unitarios do admin_users_service (mock Firestore + Firebase Auth)
  - [x] 6.2 Testes do router (autorizacao admin, listagem, filtros, mudanca de role)

## Dev Notes

### Firestore User Document Structure

Collection `users` (doc ID = user UID). Campos relevantes:
- `email`: string
- `name` / `user_name` / `display_name`: string (verificar qual campo o frontend usa)
- `subscription_status`: "active" | "cancelled"
- `trader_level`: "iniciante" | "intermediario" | "avancado"
- `created_at`: ISO timestamp
- `updated_at`: ISO timestamp
- `assessment_completed`: boolean
- `terms_accepted`: boolean
- `xp`: integer (gamificacao)
- `rank`: string (ex: "Trader", "Analista")

### Firebase Auth Custom Claims

Claims definidos em `auth_service.py`:
- `role`: "trader" | "operador" | "admin" | "suporte" (ALLOWED_ROLES em security.py)
- `subscription`: "active" | "cancelled"
- `must_change_password`: boolean

**IMPORTANTE**: Ao mudar role, atualizar AMBOS:
1. Firebase Auth custom claims via `auth.set_custom_user_claims(uid, claims)`
2. Documento Firestore `users/{uid}` se houver campo role duplicado

Usar pattern de `auth_service.py` para preservar claims existentes:
```python
claims = dict(getattr(user, "custom_claims", {}) or {})
claims["role"] = new_role
auth.set_custom_user_claims(uid, claims)
```

### Patterns do Projeto a Seguir

**Backend:**
- Router: seguir `admin_agents_router.py` — CRUD com `require_role("admin")`, `success_response(data, request_id=request_id)`
- Service: seguir `admin_audit_logs_service.py` para paginacao in-memory com filtros
- `__init__` do service: `self.db = db_client or firestore.client(app=get_firebase_app())`
- Firebase Auth: importar de `firebase_admin import auth` para `get_user()` e `set_custom_user_claims()`
- Schemas: criar em `backend/app/schemas/admin_users.py`
- Registrar em `main.py`: `from app.api.v1 import admin_users_router` + `app.include_router(admin_users_router.router)`

**Frontend:**
- Usar `AdminPageShell` de `@/components/admin/admin-page-shell` com overline="Gestao", title="Base de", titleAccent="Usuarios", icon=Users
- API calls: `apiRequest<T>()` de `@/lib/api-client.ts`
- Paginacao: seguir padrao de audit-logs (useState page/totalPages, URLSearchParams)
- Componentes: reusar Card, Badge, Button, Input de `@/components/ui/*`
- Tabela: pode criar componente em `frontend/src/components/admin/users/` seguindo padrao de `agents/AgentRegistryTable.tsx`
- Estilo cards/items: `border-border/40 bg-card/60 backdrop-blur-sm` (OpenCapital design system)

### Decisao sobre AC #2 (Catalogo)

O CRUD de educacao ja existe completo em `/admin/education` (Story 3-4, Epic 3). O AC #2 pede "CRUD de cursos/produtos" e "associacao de conteudo educacional". Opcoes:
1. **Minimalista**: Considerar AC #2 ja coberta pelo admin de educacao existente. Nao fazer nada novo.
2. **Incremental**: Adicionar conceito de "curso" como agrupador que associa aulas + videos + materiais.

**Recomendacao**: Opcao 1 (minimalista). O admin de educacao ja tem CRUD de aulas, videos e materiais com categorias e niveis. Adicionar "cursos" como entidade separada seria over-engineering neste momento. Se o PO quiser no futuro, criar story dedicada.

### Seguranca

- Admin nao pode alterar o proprio role (prevenir lock-out)
- Validar que `new_role` esta em ALLOWED_ROLES antes de aplicar
- Log da alteracao com `updated_by` e `updated_at` no Firestore doc

### Project Structure Notes

- Backend router: `backend/app/api/v1/admin_users_router.py`
- Backend service: `backend/app/services/admin_users_service.py`
- Backend schemas: `backend/app/schemas/admin_users.py`
- Frontend page: `frontend/src/app/(admin)/admin/users/page.tsx`
- Frontend components: `frontend/src/components/admin/users/` (UserTable, UserDetailDialog)
- Nenhum conflito com estrutura existente — path `/admin/users` e novo

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 7 - Story 7.2]
- [Source: _bmad-output/planning-artifacts/prd.md#FR46 - Gestao de usuarios]
- [Source: backend/app/services/auth_service.py - Firebase Auth custom claims pattern]
- [Source: backend/app/services/admin_audit_logs_service.py - Pagination pattern]
- [Source: backend/app/api/v1/admin_agents_router.py - Admin CRUD router pattern]
- [Source: backend/app/core/security.py - ALLOWED_ROLES, UserContext, require_role]
- [Source: backend/app/api/deps.py - require_role dependency]
- [Source: frontend/src/components/admin/admin-page-shell.tsx - AdminPageShell]
- [Source: frontend/src/app/(admin)/admin/audit-logs/page.tsx - Pagination frontend pattern]
- [Source: frontend/src/components/admin/agents/AgentRegistryTable.tsx - Table component pattern]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Backend: AdminUsersService com list_users (paginacao + filtros), get_user (enrich com Auth claims), update_user_role (custom claims + Firestore), toggle_user_status (desativa subscription se inativo)
- Backend: AdminUsersRouter com 4 endpoints protegidos por require_role("admin")
- Backend: Schemas Pydantic UpdateRolePayload e UpdateStatusPayload
- Backend: Router registrado em main.py
- Frontend: Pagina /admin/users com tabela paginada, busca, filtros, dialog de detalhes com acoes de role e status
- Frontend: Modulo "Usuarios" adicionado ao Centro de Controle admin
- AC #2 (Catalogo): Coberta pelo admin de educacao existente (Epic 3). Nao implementada como entidade separada.
- Seguranca: Admin nao pode alterar proprio role nem desativar a si mesmo
- 18 testes unitarios do service + 8 testes do router = 26 testes novos, 330 total passando

### File List

- backend/app/services/admin_users_service.py (new)
- backend/app/api/v1/admin_users_router.py (new)
- backend/app/schemas/admin_users.py (new)
- backend/app/main.py (modified - added admin_users_router)
- backend/tests/services/test_admin_users_service.py (new)
- backend/tests/api/test_admin_users_router.py (new)
- frontend/src/app/(admin)/admin/users/page.tsx (new)
- frontend/src/app/(admin)/admin/page.tsx (modified - added Usuarios module)
