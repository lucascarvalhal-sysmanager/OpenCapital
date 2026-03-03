# Story 1.1: Setup do Monorepo e Infraestrutura Base

Status: review

## Story

As a equipe de desenvolvimento,
I want o monorepo configurado com os 3 workspaces (frontend Next.js 16, backend FastAPI, agents ADK) e infraestrutura base,
So that tenhamos a fundação técnica para construir todas as features do produto.

## Acceptance Criteria (BDD)

1. **Given** o repositório está vazio **When** o setup é executado **Then** o monorepo contém 3 workspaces: `frontend/` (Next.js 16 + TypeScript + Tailwind 4 + shadcn/ui), `backend/` (FastAPI + SQLModel + Alembic), `agents/` (ADK scaffold)
2. **And** o frontend roda em `localhost:3000` com dark theme default, header fixo e layout base conforme UX spec
3. **And** o backend roda em `localhost:8000` com endpoint `/api/v1/health` retornando status de DB, Redis e Agent Engine
4. **And** CORS está configurado para aceitar requests do frontend
5. **And** logging estruturado (structlog JSON) está configurado no backend
6. **And** API responses seguem o wrapper padronizado `{data, error, meta}`
7. **And** interceptor snake_case ↔ camelCase está configurado na fronteira frontend/backend
8. **And** Zod (frontend) e Pydantic (backend) estão configurados para validação
9. **And** GitHub Actions CI/CD possui 2 pipelines (frontend + backend) com build e testes
10. **And** Docker/Cloud Run configs existem para deploy DEV

## Tasks / Subtasks

- [x] Task 1: Inicializar monorepo root (AC: #1)
  - [x] 1.1 Criar estrutura de diretórios root: `frontend/`, `backend/`, `agents/`, `infra/`, `.github/workflows/`
  - [x] 1.2 Criar README.md root com instruções de setup
  - [x] 1.3 Criar `.gitignore` global (node_modules, __pycache__, .env, .next, etc.)

- [x] Task 2: Setup do Frontend Next.js 16 (AC: #1, #2, #7, #8)
  - [x] 2.1 Inicializar com `create-next-app` (Next.js 16, TypeScript, Tailwind CSS 4, App Router, Turbopack)
  - [x] 2.2 Instalar e configurar shadcn/ui (dark theme default)
  - [x] 2.3 Configurar design tokens (cores, tipografia, espaçamento) conforme UX spec
  - [x] 2.4 Criar layout base: header fixo com logo, dark mode toggle e avatar menu
  - [x] 2.5 Configurar TanStack Query 5.x com interceptor snake_case ↔ camelCase
  - [x] 2.6 Configurar Zustand 5.x para client state
  - [x] 2.7 Configurar Zod para validação
  - [x] 2.8 Criar estrutura de pastas: `app/`, `components/ui/`, `hooks/`, `lib/`, `stores/`, `types/`
  - [x] 2.9 Configurar Jest/Vitest + React Testing Library em `__tests__/`
  - [x] 2.10 Criar página inicial placeholder com layout base

- [x] Task 3: Setup do Backend FastAPI (AC: #1, #3, #4, #5, #6, #8)
  - [x] 3.1 Criar scaffold FastAPI com Python 3.12+
  - [x] 3.2 Criar `requirements.txt` com dependências: fastapi[standard], uvicorn, sqlmodel, alembic, pydantic-settings, structlog, python-jose, tenacity, httpx, pytest
  - [x] 3.3 Implementar `main.py` com app FastAPI + CORS middleware (origins = frontend URL)
  - [x] 3.4 Implementar `core/config.py` com pydantic-settings
  - [x] 3.5 Implementar `core/database.py` com SQLModel engine (SQLite para dev local, Cloud SQL para prod)
  - [x] 3.6 Implementar `core/redis.py` com client Redis (mock/fakeredis para dev local)
  - [x] 3.7 Implementar `core/response.py` com wrapper padronizado `{data, error, meta}` (ApiResponse, PaginatedResponse)
  - [x] 3.8 Implementar `core/middleware.py` com error handling e request_id
  - [x] 3.9 Configurar structlog JSON para logging estruturado
  - [x] 3.10 Implementar `/api/v1/health` endpoint (check DB, Redis, Agent Engine status)
  - [x] 3.11 Criar estrutura de pastas: `api/v1/`, `models/`, `schemas/`, `services/`, `core/`, `utils/`
  - [x] 3.12 Configurar Alembic para migrations
  - [x] 3.13 Configurar pytest + httpx em `tests/` com conftest.py

- [x] Task 4: Setup do Agents ADK scaffold (AC: #1)
  - [x] 4.1 Instalar google-adk
  - [x] 4.2 Criar estrutura: `shared/`, e placeholder para os 5 agentes
  - [x] 4.3 Criar `shared/` com stubs: `market_data.py`, `user_profile.py`, `audit.py`
  - [x] 4.4 Criar um agente placeholder com `agent.py`, `tools.py`, `config.yaml`

- [x] Task 5: CI/CD GitHub Actions (AC: #9)
  - [x] 5.1 Criar `.github/workflows/frontend-ci-cd.yml` (build, test, lint)
  - [x] 5.2 Criar `.github/workflows/backend-ci-cd.yml` (lint, test, build)
  - [x] 5.3 Configurar triggers para push em main e PRs

- [x] Task 6: Docker e deploy configs (AC: #10)
  - [x] 6.1 Criar `frontend/Dockerfile` (multi-stage build Next.js)
  - [x] 6.2 Criar `backend/Dockerfile` (Python + uvicorn)
  - [x] 6.3 Criar `docker-compose.yml` root para dev local (frontend, backend, postgres, redis)
  - [x] 6.4 Criar `infra/scripts/deploy-frontend.sh` e `deploy-backend.sh`

- [x] Task 7: Interceptor snake_case ↔ camelCase (AC: #7)
  - [x] 7.1 Configurar TanStack Query com axios/fetch interceptor para converter camelCase → snake_case nos requests
  - [x] 7.2 Configurar interceptor para converter snake_case → camelCase nas responses
  - [x] 7.3 Criar teste unitário validando conversão bidirecional

## Dev Notes

### Stack Exata com Versões

| Componente | Versão | Notas |
|-----------|--------|-------|
| Next.js | 16.1.x | App Router, Turbopack default, React 19.2, React Compiler stable |
| TypeScript | 5.x | Strict mode |
| Tailwind CSS | 4.2.x | CSS-first config (sem tailwind.config.js), Oxide engine |
| shadcn/ui | latest | Copy-paste components, Radix UI primitives, dark theme |
| TanStack Query | 5.x | Server state management |
| Zustand | 5.x | Client state management |
| Zod | latest | Frontend validation |
| Lucide React | latest | Icon library |
| Python | 3.12+ | Backend runtime |
| FastAPI | 0.135.x | Requer Starlette >=0.46.0, Pydantic v2 obrigatório |
| Uvicorn | latest | ASGI server |
| SQLModel | latest | ORM + Pydantic v2 integration |
| Pydantic | v2 | v1 deprecated, não usar |
| Alembic | latest | Database migrations |
| structlog | latest | JSON structured logging |
| python-jose | latest | JWT handling backend |
| tenacity | latest | Retry + circuit breaker |
| pydantic-settings | latest | Configuration management |
| pytest | latest | Backend testing |
| httpx | latest | Async test client |
| google-adk | 1.19.x | Agent Development Kit, Python >=3.10 |
| PostgreSQL | latest | Cloud SQL managed (SQLite dev local) |
| Redis | 7.2 | Cloud Memorystore |

### Padrão de Resposta API (OBRIGATÓRIO)

Todas as respostas DEVEM seguir este wrapper:

```python
# schemas/common.py
from pydantic import BaseModel
from typing import Any, Optional, List
from datetime import datetime
import uuid

class Meta(BaseModel):
    timestamp: datetime
    request_id: str

class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int

class ErrorDetail(BaseModel):
    code: str
    detail: str
    field: Optional[str] = None
    fields: Optional[List[dict]] = None

class ApiResponse(BaseModel):
    data: Optional[Any] = None
    error: Optional[ErrorDetail] = None
    meta: Meta
```

Sucesso:
```json
{"data": {...}, "meta": {"timestamp": "2026-03-03T10:30:00Z", "request_id": "uuid"}}
```

Erro:
```json
{"error": {"code": "NOT_FOUND", "detail": "..."}, "meta": {"timestamp": "...", "request_id": "uuid"}}
```

### Health Check Endpoint

```python
# api/v1/health_router.py
@router.get("/health")
async def health_check():
    # Verificar: DB connection, Redis ping, Agent Engine reachability
    return ApiResponse(data={
        "status": "healthy",
        "db": "connected",      # ou "disconnected"
        "redis": "connected",   # ou "disconnected"
        "agent_engine": "reachable"  # ou "unreachable"
    })
```

### Interceptor snake_case ↔ camelCase

```typescript
// lib/api-client.ts
// TanStack Query com interceptor automático
// Request: camelCase (frontend) → snake_case (backend)
// Response: snake_case (backend) → camelCase (frontend)
// Usar biblioteca como 'change-case' ou implementação custom recursiva
```

### Tailwind CSS 4 — CSS-first Config

Tailwind CSS 4 NÃO usa `tailwind.config.js`. Configuração via CSS:
```css
/* app/globals.css */
@import "tailwindcss";
/* Design tokens via CSS custom properties */
```

### Estrutura de Pastas Frontend

```
frontend/src/
├── app/                      # Next.js App Router
│   ├── (auth)/              # Rotas protegidas trader
│   ├── (admin)/             # Rotas admin
│   ├── (operator)/          # Rotas operador
│   ├── login/               # Página de login
│   └── onboarding/          # Assessment, termos
├── components/
│   ├── ui/                  # shadcn/ui primitives
│   ├── agent/               # Componentes de agentes
│   ├── dashboard/           # Componentes do dashboard
│   ├── gamification/        # Componentes gamificação
│   ├── education/           # Componentes educação
│   ├── operator/            # Componentes operador
│   └── admin/               # Componentes admin
├── hooks/                   # Custom React hooks
├── lib/                     # Utilitários e helpers
├── stores/                  # Zustand state stores
└── types/                   # TypeScript type definitions
```

### Estrutura de Pastas Backend

```
backend/app/
├── main.py                  # FastAPI application
├── api/v1/
│   ├── deps.py              # Dependencies injection
│   └── health_router.py     # Health check (único router nesta story)
├── models/                  # SQLModel ORM models (vazio por ora)
├── schemas/
│   └── common.py            # ApiResponse, Meta, ErrorDetail
├── services/                # Business logic (vazio por ora)
├── core/
│   ├── config.py            # pydantic-settings
│   ├── security.py          # JWT helpers (stub)
│   ├── redis.py             # Redis client
│   ├── database.py          # SQLModel engine + session
│   ├── exceptions.py        # Custom exceptions
│   ├── middleware.py         # Error handling, request_id
│   └── response.py          # Response wrapper helpers
└── utils/
    └── helpers.py
```

### Estrutura de Pastas Agents

```
agents/
├── shared/
│   ├── market_data.py       # Stub
│   ├── user_profile.py      # Stub
│   └── audit.py             # Stub
├── agent-analise-tecnica/   # Placeholder
│   ├── agent.py
│   ├── tools.py
│   ├── config.yaml
│   └── tests/
└── requirements.txt
```

### UX Requirements para Layout Base

- **Dark theme default** com design system completo
- **Header fixo:** logo à esquerda, dark mode toggle, avatar/menu do usuário à direita
- **Sem sidebar de navegação** — navegação via tabs contextuais
- **Skeleton loading** para todos os componentes
- **Error boundaries** por seção
- **Responsive:** mobile-first com Tailwind breakpoints (sm/md/lg/xl)
- **ARIA roles** em componentes (role="article", "log", "status", "alert")
- **Lighthouse Accessibility score alvo ≥ 90**

### Convenções de Nomenclatura

- **API endpoints:** plural, kebab-case (`/api/v1/users`, `/api/v1/agent-configs`)
- **Tabelas DB:** snake_case plural (`users`, `audit_logs`)
- **Colunas DB:** snake_case (`user_id`, `created_at`)
- **Foreign keys:** `{table_singular}_id`
- **Índices:** `ix_{table}_{columns}`
- **Frontend components:** PascalCase (`AgentCard.tsx`)
- **Frontend hooks:** camelCase (`useAgentData.ts`)
- **Frontend stores:** camelCase (`agentStore.ts`)
- **Backend modules:** snake_case (`auth_service.py`)

### HTTP Status Codes Padrão

- `200` Success (GET, PUT, PATCH)
- `201` Created (POST)
- `204` No content (DELETE)
- `400` Validation error
- `401` Unauthenticated
- `403` Unauthorized (RBAC)
- `404` Not found
- `422` Processing error
- `429` Rate limit exceeded
- `500` Internal server error
- `503` Service unavailable

### Project Structure Notes

- Monorepo com 3 workspaces independentes (sem Lerna/Turborepo)
- Cada workspace com package management independente (npm para frontend, pip para backend/agents)
- Deploy independente para cada serviço
- Docker Compose para desenvolvimento local integrado

### References

- [Source: _bmad-output/planning-artifacts/epics.md — Epic 1, Story 1.1]
- [Source: _bmad-output/planning-artifacts/architecture.md — Seções: Technical Stack, Folder Organization, API Patterns, Database Schemas, Security, Testing, Deployment]
- [Source: _bmad-output/planning-artifacts/prd.md — NFRs: Performance, Security, Scalability, Reliability]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md — Design System, Layout, Accessibility]
- [Source: Next.js 16.1 docs — Turbopack, React 19.2, Cache Components]
- [Source: Tailwind CSS 4.2 docs — CSS-first config, Oxide engine]
- [Source: FastAPI 0.135.1 docs — Pydantic v2 obrigatório, Starlette >=0.46.0]
- [Source: Google ADK 1.19 docs — Code-first, Agent Engine deploy]

## Change Log

- 2026-03-03: Story implementation complete — all 7 tasks and 40 subtasks implemented with full test coverage
- 2026-03-03: 4 rounds of code review fixes — security, observability, contract validation, test coverage improvements

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- Fixed FastAPI deprecation: migrated `on_event("startup")` to `lifespan` context manager
- All 25 tests pass (14 frontend + 11 backend), zero warnings
- Code review rounds: 4 iterations addressing security (JWT key), observability (health status), contract validation (Zod parse), Docker build, fakeredis fallback

### Completion Notes List

- **Task 1:** Monorepo root initialized with `frontend/`, `backend/`, `agents/`, `infra/`, `.github/workflows/`, README.md, and comprehensive .gitignore
- **Task 2:** Frontend scaffolded with Next.js 16.1.6, React 19.2.3, Tailwind CSS 4, shadcn/ui (dark theme default), TanStack Query 5, Zustand 5, Zod, Vitest + RTL. Layout base with sticky header, dark mode toggle, avatar dropdown, and skeleton placeholder cards
- **Task 3:** Backend scaffolded with FastAPI 0.135.1, SQLModel, Alembic, structlog (JSON), pydantic-settings, custom middleware (request_id + error handler), CORS, ApiResponse wrapper, /api/v1/health endpoint checking DB, Redis and Agent Engine
- **Task 4:** Agents ADK scaffold with shared stubs (market_data, user_profile, audit) and 5 agent placeholders (analise-tecnica, fluxo-ordens, padroes-historicos, execucao-inteligente, gestao-risco)
- **Task 5:** GitHub Actions CI/CD with 2 pipelines — frontend: lint/test/build, backend: ruff lint/pytest/Docker build — triggered on push to main and PRs
- **Task 6:** Docker configs (multi-stage frontend with standalone output, Python backend), docker-compose.yml (frontend, backend, postgres, redis), deploy scripts
- **Task 7:** snake_case ↔ camelCase interceptor using `change-case` library with recursive key transformation, Zod schema validation at API boundary, bidirectional test coverage (14 frontend tests total incl. schema validation)

### File List

- README.md (new)
- .gitignore (modified)
- frontend/package.json (new)
- frontend/vitest.config.ts (new)
- frontend/components.json (new)
- frontend/Dockerfile (new)
- frontend/src/app/globals.css (new)
- frontend/src/app/layout.tsx (new)
- frontend/src/app/page.tsx (new)
- frontend/src/components/providers.tsx (new)
- frontend/src/components/header.tsx (new)
- frontend/src/components/ui/button.tsx (new)
- frontend/src/components/ui/dropdown-menu.tsx (new)
- frontend/src/components/ui/skeleton.tsx (new)
- frontend/src/lib/utils.ts (new)
- frontend/src/lib/api-client.ts (new)
- frontend/src/lib/query-client.ts (new)
- frontend/src/stores/theme-store.ts (new)
- frontend/src/types/api.ts (new)
- frontend/src/__tests__/setup.ts (new)
- frontend/src/__tests__/api-client.test.ts (new)
- frontend/src/__tests__/home.test.tsx (new)
- backend/requirements.txt (new)
- backend/Dockerfile (new)
- backend/alembic.ini (new)
- backend/alembic/env.py (new)
- backend/app/__init__.py (new)
- backend/app/main.py (new)
- backend/app/api/__init__.py (new)
- backend/app/api/v1/__init__.py (new)
- backend/app/api/v1/deps.py (new)
- backend/app/api/v1/health_router.py (new)
- backend/app/models/__init__.py (new)
- backend/app/schemas/__init__.py (new)
- backend/app/schemas/common.py (new)
- backend/app/services/__init__.py (new)
- backend/app/core/__init__.py (new)
- backend/app/core/config.py (new)
- backend/app/core/database.py (new)
- backend/app/core/redis.py (new)
- backend/app/core/response.py (new)
- backend/app/core/exceptions.py (new)
- backend/app/core/middleware.py (new)
- backend/app/core/security.py (new)
- backend/app/utils/__init__.py (new)
- backend/app/utils/helpers.py (new)
- backend/tests/__init__.py (new)
- backend/tests/conftest.py (new)
- backend/tests/test_health.py (new)
- backend/tests/test_response.py (new)
- agents/requirements.txt (new)
- agents/shared/__init__.py (new)
- agents/shared/market_data.py (new)
- agents/shared/user_profile.py (new)
- agents/shared/audit.py (new)
- agents/agent-analise-tecnica/{agent.py,tools.py,config.yaml,tests/__init__.py} (new)
- agents/agent-fluxo-ordens/{agent.py,tools.py,config.yaml,tests/__init__.py} (new)
- agents/agent-padroes-historicos/{agent.py,tools.py,config.yaml,tests/__init__.py} (new)
- agents/agent-execucao-inteligente/{agent.py,tools.py,config.yaml,tests/__init__.py} (new)
- agents/agent-gestao-risco/{agent.py,tools.py,config.yaml,tests/__init__.py} (new)
- frontend/src/lib/schemas.ts (new)
- frontend/src/hooks/use-health.ts (new)
- frontend/src/components/health-status.tsx (new)
- frontend/src/__tests__/schema-validation.test.ts (new)
- frontend/next.config.ts (modified — standalone output)
- backend/.env.example (new)
- .github/workflows/frontend-ci-cd.yml (new)
- .github/workflows/backend-ci-cd.yml (new)
- docker-compose.yml (new)
- infra/scripts/deploy-frontend.sh (new)
- infra/scripts/deploy-backend.sh (new)
