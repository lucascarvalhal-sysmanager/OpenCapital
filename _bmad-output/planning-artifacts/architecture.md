---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
lastStep: 8
status: 'complete'
completedAt: '2026-03-03'
inputDocuments: [product-brief-ai-finance-app-2026-03-02.md, prd.md, ux-design-specification.md]
workflowType: 'architecture'
project_name: 'ai-finance-app'
user_name: 'Alex'
date: '2026-03-03'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Requisitos Funcionais:**
59 FRs organizados em 9 domínios funcionais. O core arquitetural gira em torno do ecossistema de agentes de IA (FR7-FR15) com dois modos de operação (FR16-FR19) e aprendizado individual adaptativo (FR20-FR23). Suportado por infraestrutura de autenticação delegada ao Hotmart (FR1-FR6), dashboard de performance com real-time (FR24-FR28), educação integrada com streaming ao vivo (FR29-FR35), gamificação transversal (FR36-FR42), input operacional batch (FR43-FR46) e painel administrativo com CRUD de agentes (FR47-FR59).

Implicações arquiteturais:
- Agentes de IA são o coração do sistema — extensibilidade e resiliência são críticos
- Admin cadastra agentes dinamicamente — arquitetura de plugins/registry necessária
- Dois modos de operação (autônomo/guiado) exigem pipelines de dados distintos
- Dados fluem de múltiplas fontes (agentes, operador, Hotmart) para múltiplos consumidores (dashboards, aprendizado, gamificação)

**Requisitos Não-Funcionais:**
- **Performance:** FCP < 2s, TTI < 4s, dashboard < 3s, WebSocket < 500ms, API < 1s
- **Segurança:** TLS 1.3, AES-256, JWT + refresh, RBAC 4 roles, validação webhooks Hotmart, rate limiting, CSRF/XSS/SQLi prevention
- **Escalabilidade:** 10.000 usuários simultâneos, suporte a 10x sem redesign, milhares de WebSockets
- **Confiabilidade:** 99.9% uptime, zero data loss, failover automático, degradação graciosa por agente
- **Compliance:** LGPD completo, CNPI/CVM (auditoria), logs imutáveis, disclaimer obrigatório
- **Acessibilidade:** WCAG 2.1 nível A

**Escala & Complexidade:**

- Domínio primário: Full-stack (SPA + API + AI Agents + Real-time + Batch processing)
- Nível de complexidade: Alto
- Componentes arquiteturais estimados: ~12-15 (auth, API gateway, agent orchestrator, agent registry, WebSocket server, user service, gamification engine, education CMS, operator panel, admin panel, audit logger, notification service, analytics/learning pipeline, file storage)

### Technical Constraints & Dependencies

- **Google Agent Engine:** Agentes ADK deployados externamente — comunicação via API, necessita circuit breaker e timeout handling
- **Hotmart:** Billing 100% externo — plataforma depende de webhooks para provisionamento. Sem Hotmart, sem acesso
- **Nelogica:** Input manual via operador no MVP — sem API direta. Dados são batch, não real-time
- **Aulas ao vivo:** Plataforma externa via iFrame — dependência de terceiro para streaming
- **Chat de suporte:** Widget de terceiro embeddado — dependência externa
- **Horários de operação:** B3 (10h-17h) + cripto 24/7 — sistema precisa operar em dois regimes

### Cross-Cutting Concerns Identified

1. **Auditoria & Compliance:** Logs imutáveis de todas as recomendações dos agentes (timestamp, input, decisão, justificativa, resultado). Permeia agentes, modos de operação e aprendizado
2. **RBAC:** 4 roles com permissões segregadas cruzam toda a aplicação — cada endpoint, cada tela, cada ação
3. **LGPD:** Consentimento, retenção, exclusão e portabilidade afetam todos os módulos que armazenam dados do trader
4. **Gamificação:** Eventos de XP são gerados por agentes, educação, acesso diário — engine transversal que escuta ações de múltiplos módulos
5. **Aprendizado Individual:** Pipeline de dados que consome informações de operações, recomendações, erros e comportamento do trader de todos os módulos
6. **Degradação Graciosa:** Falha em um agente não pode afetar os demais. Falha na educação não pode afetar dashboard. Isolamento é arquitetural
7. **Real-time vs Batch:** WebSocket para páginas de agentes, polling/refresh para dados do operador — dois padrões de atualização coexistentes

## Starter Template Evaluation

### Primary Technology Domain

Full-stack split (Next.js frontend + FastAPI backend + ADK agents) baseado nos requisitos do projeto: SPA com real-time, API Python para integração nativa com ADK, PostgreSQL para dados financeiros e compliance.

### Technical Preferences

- **Backend:** Python (FastAPI) — escolha natural pela integração nativa com ADK
- **Database:** PostgreSQL (Cloud SQL no GCP)
- **Experiência do time:** Alta
- **Deploy:** GitHub Actions CI/CD → Google Cloud Run
- **Cloud:** GCP (Cloud Run + Cloud SQL + Agent Engine)

### Starter Options Considered

| Starter | Prós | Contras | Decisão |
|---------|------|---------|---------|
| Full Stack FastAPI Template (oficial) | Backend production-ready, SQLModel, JWT, pytest, GitHub Actions | Frontend é React puro (não Next.js), Docker Compose (não Cloud Run) | Inspiração para backend |
| create-next-app + shadcn init | Setup oficial, Next.js 16, TypeScript, Tailwind 4, shadcn/ui | Sem backend — apenas frontend | Adotado para frontend |
| adk create | Setup oficial ADK, estrutura padrão para Agent Engine | Scaffold mínimo | Adotado para agentes |
| ChadNext | Next.js 15 + shadcn + Prisma + LuciaAuth | Versão antiga do Next.js, auth não compatível (usamos Hotmart/JWT) | Descartado |

### Selected Starter: Abordagem Monorepo com 3 Starters

**Rationale:**
A natureza do projeto exige três domínios tecnológicos distintos (frontend SPA, API Python, agentes IA) com ciclos de deploy independentes. Cada camada usa o starter oficial da sua tecnologia, garantindo manutenibilidade e compatibilidade. Cloud Run suporta deploy independente de cada serviço.

**Initialization Commands:**

```bash
# Frontend (Next.js 16 + shadcn/ui)
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir
cd frontend && npx shadcn@latest init

# Backend (FastAPI + SQLModel)
mkdir -p backend/app
# Estrutura inspirada no full-stack-fastapi-template:
# app/main.py, app/api/, app/models/, app/core/, app/services/
# Dependências: fastapi, sqlmodel, alembic, pyjwt, pytest, uvicorn

# Agentes (ADK Python)
cd agents && adk create agent-analise-tecnica
adk create agent-fluxo-volume
adk create agent-estatistica
adk create agent-execucao
adk create agent-gestao-risco
```

**Architectural Decisions Provided by Starters:**

**Language & Runtime:**
- Frontend: TypeScript 5 + React 19 + Next.js 16 (App Router)
- Backend: Python 3.12+ + FastAPI 0.135+ + Uvicorn
- Agentes: Python 3.12+ + Google ADK

**Styling Solution:**
- Tailwind CSS 4 + shadcn/ui (dark theme default, customizável)

**Build Tooling:**
- Frontend: Turbopack (Next.js 16 built-in)
- Backend: Docker + uvicorn
- CI/CD: GitHub Actions → Cloud Run deploy

**Testing Framework:**
- Frontend: Jest/Vitest + React Testing Library
- Backend: pytest + httpx (async test client)
- Agentes: pytest + ADK testing utilities

**Code Organization:**
- Monorepo com 3 workspaces independentes
- Frontend: App Router (app/), components/, lib/, hooks/
- Backend: app/api/ (routes), app/models/ (SQLModel), app/core/ (config, security), app/services/ (business logic)
- Agentes: um diretório por agente com agent.py + tools + configs

**Development Experience:**
- Frontend: Hot reload via Turbopack, TypeScript strict mode
- Backend: Hot reload via uvicorn --reload, type hints
- Agentes: `adk web` para teste local com UI

**Note:** Inicialização do projeto usando estes comandos será a primeira story de implementação.

## Core Architectural Decisions

### Decision Priority Analysis

**Critical Decisions (Block Implementation):**
- Data architecture: PostgreSQL (Cloud SQL) + SQLModel + Alembic + Redis (Memorystore)
- Auth: Hotmart webhooks → JWT + refresh tokens
- API: REST (FastAPI nativo) + WebSocket nativo FastAPI
- Frontend: Next.js 16 + TanStack Query + Zustand
- Deploy: GitHub Actions → Cloud Run (DEV + PROD)

**Important Decisions (Shape Architecture):**
- Audit logs em tabela dedicada PostgreSQL (compliance/queryable)
- File storage via GCS
- Backend ↔ Agent Engine via SDK Python
- Secrets via Google Secret Manager

**Deferred Decisions (Post-MVP):**
- CDN para assets estáticos (avaliar após métricas de performance)
- Redis Cluster (escalar se necessário, Memorystore padrão suficiente para MVP)
- Observability avançada (APM, distributed tracing)

### Data Architecture

| Decisão | Escolha | Versão | Rationale |
|---------|---------|--------|-----------|
| Database | PostgreSQL | Cloud SQL (latest) | Dados financeiros estruturados, compliance LGPD, transações ACID |
| ORM | SQLModel | latest | Integração nativa FastAPI + Pydantic, type-safe |
| Migrations | Alembic | latest | Padrão para SQLModel/SQLAlchemy, versionamento de schema |
| Caching | Redis | Memorystore (Redis 7.2) | Sessões, cache de dados de mercado, rate limiting |
| Audit logs | Tabela dedicada PostgreSQL | — | Logs imutáveis e queryáveis (compliance CNPI/CVM), INSERT-only, sem UPDATE/DELETE |
| File storage | Google Cloud Storage (GCS) | — | PDFs, planilhas da biblioteca educacional, escalável, integração nativa GCP |

**Modelo de dados — implicações:**
- Tabelas por domínio: users, subscriptions, assessments, agent_configs, recommendations, operations, gamification, education
- Tabela de audit_logs: append-only, particionada por data, índices em user_id + agent_id + timestamp
- Isolamento de dados financeiros por usuário (row-level security ou filtro via aplicação)

### Authentication & Security

| Decisão | Escolha | Rationale |
|---------|---------|-----------|
| Auth source | Hotmart webhooks (compra/cancelamento/vencimento) | Billing delegado, sem registro próprio |
| Token strategy | JWT (access token 15min) + Refresh token (7 dias, httpOnly cookie) | Segurança + UX sem re-login constante |
| Webhook validation | Assinatura HMAC do Hotmart | Prevenir falsificação de webhooks |
| Encryption at rest | AES-256 (Cloud SQL encryption) | Dados financeiros sensíveis |
| Encryption in transit | TLS 1.3 | Padrão de segurança |
| RBAC | 4 roles: trader, operador, admin, suporte | Decorator/middleware no FastAPI, verificação por endpoint |
| Rate limiting | Redis-based (Memorystore) | Proteção contra abuso, por IP + por usuário |
| LGPD | Consentimento explícito, soft-delete com retenção, endpoint de exclusão/portabilidade | Compliance obrigatório |

### API & Communication Patterns

| Decisão | Escolha | Rationale |
|---------|---------|-----------|
| API style | REST | FastAPI nativo, OpenAPI docs automático, padrão do time |
| WebSocket | FastAPI nativo (Starlette WebSockets) | Páginas de agentes — real-time sem lib externa |
| Backend ↔ Agent Engine | SDK Python do Agent Engine | Comunicação direta, type-safe, circuit breaker via tenacity |
| API docs | Swagger/OpenAPI (FastAPI auto-generated) | Zero esforço, sempre atualizado |
| Error handling | Respostas padronizadas JSON: `{detail, code, status}` | Consistência, facilidade de parsing no frontend |
| Serialization | Pydantic v2 (via FastAPI/SQLModel) | Validação + serialização unificada |

### Frontend Architecture

| Decisão | Escolha | Versão | Rationale |
|---------|---------|--------|-----------|
| Framework | Next.js (App Router) | 16.1 | SSR/SSG para performance, SPA-like com App Router |
| Server state | TanStack Query | 5.x | Cache, invalidação, background refetch para dados da API REST |
| Client state | Zustand | 5.x | Estado local leve (tema, UI state, preferências), minimal boilerplate |
| Styling | Tailwind CSS + shadcn/ui | Tailwind 4, shadcn latest | Design system consistente, dark theme, componentes acessíveis |
| Forms | React Hook Form + Zod | latest | Validação type-safe, performance, integração com shadcn/ui |
| Real-time | WebSocket nativo (useEffect + useRef) | — | Páginas de agentes apenas, sem lib pesada |
| Icons | Lucide React | latest | Padrão do shadcn/ui |

### Infrastructure & Deployment

| Decisão | Escolha | Rationale |
|---------|---------|-----------|
| Cloud | GCP | Agent Engine nativo, Cloud Run, Cloud SQL, Memorystore, GCS |
| Compute | Cloud Run (2 serviços: frontend + backend) | Serverless, auto-scaling, pay-per-use |
| Database | Cloud SQL (PostgreSQL) | Managed, backup automático, alta disponibilidade |
| Cache | Cloud Memorystore (Redis 7.2) | Managed, baixa latência, mesmo VPC |
| File storage | Google Cloud Storage | PDFs, planilhas, escalável |
| Secrets | Google Secret Manager | Chaves API, JWT secret, Hotmart webhook secret |
| CI/CD | GitHub Actions | 2 pipelines: frontend + backend, deploy automático |
| Environments | DEV + PROD | Mínimo viável, DEV para testes, PROD para produção |
| Monitoring | Cloud Monitoring + Cloud Logging | Nativo GCP, sem custo adicional de ferramentas |
| DNS/SSL | Cloud Run managed HTTPS | TLS automático |

### Decision Impact Analysis

**Implementation Sequence:**
1. Infra base (Cloud SQL, Memorystore, GCS, Secret Manager)
2. Backend FastAPI (auth, models, API REST, WebSocket)
3. Frontend Next.js (setup, shadcn, auth flow, routing)
4. Agentes ADK (scaffold, deploy Agent Engine)
5. Integração frontend ↔ backend ↔ agentes
6. CI/CD GitHub Actions

**Cross-Component Dependencies:**
- Auth permeia tudo: Hotmart → backend (JWT) → frontend (token) → RBAC em cada endpoint
- Redis é usado por: auth (sessions), rate limiting, cache de dados de mercado
- Audit logs são escritos por: agentes (recomendações), backend (ações admin), operator panel (input dados)
- Gamificação escuta eventos de: agentes, educação, login diário — precisa de event bus interno (ou service layer)
- TanStack Query no frontend depende de API REST padronizada no backend

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

**22 áreas de conflito potencial identificadas** onde agentes de IA poderiam fazer escolhas diferentes. Padrões definidos abaixo garantem consistência.

### Naming Patterns

**Database Naming Conventions:**
- Tabelas: `snake_case` plural → `users`, `audit_logs`, `agent_configs`, `daily_missions`
- Colunas: `snake_case` → `user_id`, `created_at`, `is_active`
- Foreign keys: `{tabela_singular}_id` → `user_id`, `agent_config_id`
- Índices: `ix_{tabela}_{colunas}` → `ix_users_email`, `ix_audit_logs_user_id_created_at`
- Constraints: `uq_{tabela}_{coluna}` (unique), `ck_{tabela}_{regra}` (check)

**API Naming Conventions:**
- Base path: `/api/v1/`
- Endpoints: plural, kebab-case → `/api/v1/users`, `/api/v1/agent-configs`, `/api/v1/audit-logs`
- Route params: `{id}` → `/api/v1/users/{id}`
- Query params: `snake_case` → `?page_size=20&sort_by=created_at`
- Headers custom: `X-Request-Id`, `X-User-Role`
- JSON fields: `snake_case` em toda a API → `user_id`, `created_at`, `is_active`

**Backend Code Naming (Python):**
- Funções/variáveis: `snake_case` → `get_user_by_id`, `validate_webhook`
- Classes: `PascalCase` → `UserService`, `AgentConfig`, `AuditLogRepository`
- Constantes: `UPPER_SNAKE_CASE` → `MAX_RETRY_COUNT`, `JWT_EXPIRATION_MINUTES`
- Arquivos/módulos: `snake_case` → `user_service.py`, `agent_config.py`
- Routers FastAPI: `{dominio}_router.py` → `users_router.py`, `agents_router.py`

**Frontend Code Naming (TypeScript):**
- Componentes: `PascalCase` → `AgentCard.tsx`, `PerformanceDashboard.tsx`
- Hooks: `camelCase` com prefix `use` → `useAgentData.ts`, `useWebSocket.ts`
- Utilitários: `camelCase` → `formatCurrency.ts`, `parseApiResponse.ts`
- Variáveis/funções: `camelCase` → `getUserData`, `isLoading`
- Pastas: `kebab-case` → `agent-cards/`, `performance-dashboard/`
- Types/Interfaces: `PascalCase` → `User`, `AgentConfig`, `ApiResponse<T>`
- Constantes: `UPPER_SNAKE_CASE` → `API_BASE_URL`, `WS_RECONNECT_INTERVAL`

**Conversão snake_case ↔ camelCase:**
- Interceptor no frontend (TanStack Query) converte automaticamente `snake_case` (API) → `camelCase` (JS) nas responses
- Interceptor converte `camelCase` (JS) → `snake_case` (API) nos requests
- Nenhuma conversão manual nos componentes

### Structure Patterns

**Backend (Python):**
```
backend/
├── app/
│   ├── main.py                 # FastAPI app, middleware, startup
│   ├── api/
│   │   ├── v1/
│   │   │   ├── users_router.py
│   │   │   ├── agents_router.py
│   │   │   ├── education_router.py
│   │   │   ├── gamification_router.py
│   │   │   ├── operator_router.py
│   │   │   ├── admin_router.py
│   │   │   └── webhooks_router.py
│   │   └── deps.py             # Dependencies (auth, db session)
│   ├── models/                 # SQLModel models
│   │   ├── user.py
│   │   ├── agent_config.py
│   │   ├── recommendation.py
│   │   ├── audit_log.py
│   │   └── ...
│   ├── schemas/                # Pydantic request/response schemas
│   │   ├── user.py
│   │   └── ...
│   ├── services/               # Business logic
│   │   ├── user_service.py
│   │   ├── agent_service.py
│   │   ├── gamification_service.py
│   │   └── ...
│   ├── core/
│   │   ├── config.py           # Settings via pydantic-settings
│   │   ├── security.py         # JWT, hashing, RBAC
│   │   ├── redis.py            # Redis client
│   │   └── exceptions.py       # Custom exceptions
│   └── utils/                  # Helpers puros
├── tests/
│   ├── api/
│   ├── services/
│   └── conftest.py
├── alembic/                    # Migrations
├── requirements.txt
└── Dockerfile
```

**Frontend (TypeScript):**
```
frontend/
├── src/
│   ├── app/                    # Next.js App Router
│   │   ├── (auth)/             # Route group: pages autenticadas
│   │   │   ├── dashboard/
│   │   │   ├── agents/[id]/
│   │   │   ├── education/
│   │   │   └── layout.tsx
│   │   ├── (admin)/            # Route group: admin panel
│   │   ├── (operator)/         # Route group: operator panel
│   │   ├── login/
│   │   └── layout.tsx
│   ├── components/
│   │   ├── ui/                 # shadcn/ui components
│   │   ├── agent-card/
│   │   ├── performance-dashboard/
│   │   ├── narrative-summary/
│   │   └── ...
│   ├── hooks/
│   │   ├── use-agent-data.ts
│   │   ├── use-websocket.ts
│   │   └── use-auth.ts
│   ├── lib/
│   │   ├── api-client.ts       # Fetch wrapper + snake↔camel
│   │   ├── utils.ts
│   │   └── constants.ts
│   ├── stores/                 # Zustand stores
│   │   ├── auth-store.ts
│   │   └── ui-store.ts
│   └── types/
│       ├── api.ts              # API response types
│       ├── user.ts
│       └── agent.ts
├── __tests__/
│   ├── components/
│   ├── hooks/
│   └── lib/
├── public/
└── Dockerfile
```

### Format Patterns

**API Response Wrapper (padrão obrigatório):**

```json
// Sucesso
{
    "data": { ... },
    "meta": {
        "timestamp": "2026-03-03T10:30:00Z",
        "request_id": "uuid"
    }
}

// Sucesso com lista + paginação
{
    "data": [ ... ],
    "meta": {
        "timestamp": "2026-03-03T10:30:00Z",
        "request_id": "uuid",
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total": 150,
            "total_pages": 8
        }
    }
}

// Erro
{
    "error": {
        "code": "NOT_FOUND",
        "detail": "User not found",
        "field": null
    },
    "meta": {
        "timestamp": "2026-03-03T10:30:00Z",
        "request_id": "uuid"
    }
}

// Erro de validação
{
    "error": {
        "code": "VALIDATION_ERROR",
        "detail": "Invalid input",
        "fields": [
            {"field": "email", "message": "Invalid email format"}
        ]
    },
    "meta": {
        "timestamp": "2026-03-03T10:30:00Z",
        "request_id": "uuid"
    }
}
```

**HTTP Status Codes (padrão):**
- `200` — Sucesso (GET, PUT, PATCH)
- `201` — Criado (POST)
- `204` — Sem conteúdo (DELETE)
- `400` — Erro de validação
- `401` — Não autenticado
- `403` — Não autorizado (RBAC)
- `404` — Não encontrado
- `409` — Conflito
- `422` — Erro de processamento
- `429` — Rate limit excedido
- `500` — Erro interno
- `503` — Serviço indisponível (agente fora)

**Data Formats:**
- Datas: ISO 8601 com timezone → `2026-03-03T10:30:00Z`
- Moeda: Centavos (int) internamente, formatação no frontend → `3820` = R$ 38,20
- Percentuais: Decimal → `0.73` = 73%
- IDs: UUID v4 para entidades públicas, auto-increment para internas
- Booleans: `true`/`false` (nunca `1`/`0`)
- Nulls: Campos ausentes = não incluir no JSON (nunca `"field": null` a menos que semântico)

### Communication Patterns

**Event System (interno — gamificação, aprendizado):**
- Naming: `snake_case` com `{domínio}.{ação}` → `agent.recommendation_created`, `education.class_attended`, `gamification.xp_earned`
- Payload padrão:
```json
{
    "event": "agent.recommendation_created",
    "user_id": "uuid",
    "timestamp": "2026-03-03T10:30:00Z",
    "data": { ... }
}
```
- Implementação: Service layer síncrono no MVP (sem message broker). Serviço de gamificação chamado após ações relevantes

**WebSocket Messages (agentes):**
- Formato: JSON com `type` + `payload`
```json
{"type": "agent_thinking", "payload": {"agent_id": "uuid", "status": "processing"}}
{"type": "agent_response", "payload": {"agent_id": "uuid", "content": "...", "confidence": 0.73}}
{"type": "agent_error", "payload": {"agent_id": "uuid", "code": "TIMEOUT", "detail": "..."}}
```

**State Management (Zustand):**
- Um store por domínio: `auth-store.ts`, `ui-store.ts`
- Pattern: actions dentro do store, nunca mutação direta
- TanStack Query para todo server state — Zustand apenas para client state (tema, sidebar, modais)

### Process Patterns

**Error Handling:**
- Backend: Custom exceptions (`AppException`, `NotFoundError`, `ForbiddenError`) → middleware converte para wrapper padrão
- Frontend: Error boundaries por seção (dashboard, agents, education) — falha isolada
- Agentes indisponíveis: retorno `503` com fallback UI ("Agente temporariamente indisponível")
- Nunca expor stack traces ao usuário

**Loading States:**
- TanStack Query gerencia loading/error/success automaticamente
- Skeleton loading (shadcn `Skeleton`) para componentes
- Progress indicator para interações com agentes (latência variável)
- Nunca tela em branco — sempre skeleton ou spinner

**Retry Patterns:**
- Backend → Agent Engine: 3 retries com backoff exponencial (tenacity)
- Frontend → Backend: TanStack Query retry (3x, backoff)
- Hotmart webhooks: Hotmart faz retry próprio; backend idempotente via `request_id`

**Authentication Flow:**
- Access token expirado → refresh automático (interceptor)
- Refresh token expirado → redirect para login
- Webhook Hotmart invalida subscription → próximo request retorna `403`

### Enforcement Guidelines

**Todos os agentes de IA DEVEM:**
1. Seguir naming conventions por camada (Python snake_case, TypeScript camelCase)
2. Usar o wrapper padronizado em TODAS as respostas da API
3. Colocar testes na pasta `tests/` (backend) ou `__tests__/` (frontend), nunca co-located
4. Usar SQLModel para models, Pydantic para schemas, nunca dicts raw
5. Usar TanStack Query para server state, Zustand apenas para client state
6. Implementar error boundaries por seção no frontend
7. Logar todas as ações dos agentes na tabela `audit_logs`
8. Verificar RBAC em todo endpoint via dependency injection

**Anti-Patterns (PROIBIDOS):**
- `any` no TypeScript (usar types explícitos)
- SQL raw sem parameterização (sempre SQLModel/SQLAlchemy)
- `console.log` em produção (usar logger estruturado)
- State global mutável (usar Zustand ou TanStack Query)
- Retornar resposta sem wrapper na API
- Armazenar secrets em código ou .env commitado

## Project Structure & Boundaries

### Complete Project Directory Structure

```
ai-finance-app/
├── README.md
├── .gitignore
├── .github/
│   └── workflows/
│       ├── frontend-ci-cd.yml       # Build, test, deploy frontend
│       └── backend-ci-cd.yml        # Build, test, deploy backend
│
├── frontend/
│   ├── package.json
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── components.json              # shadcn/ui config
│   ├── .env.example
│   ├── .env.local                   # (gitignored)
│   ├── Dockerfile
│   ├── src/
│   │   ├── app/
│   │   │   ├── globals.css
│   │   │   ├── layout.tsx           # Root layout (providers, theme)
│   │   │   ├── login/
│   │   │   │   └── page.tsx         # Login page
│   │   │   ├── onboarding/
│   │   │   │   ├── terms/
│   │   │   │   │   └── page.tsx     # Termos de uso + disclaimer
│   │   │   │   ├── password/
│   │   │   │   │   └── page.tsx     # Troca de senha
│   │   │   │   └── assessment/
│   │   │   │       └── page.tsx     # Assessment de nível
│   │   │   ├── (auth)/
│   │   │   │   ├── layout.tsx       # Auth layout (header, nav tabs)
│   │   │   │   ├── dashboard/
│   │   │   │   │   └── page.tsx     # Dashboard principal
│   │   │   │   ├── agents/
│   │   │   │   │   ├── page.tsx     # Lista de agentes
│   │   │   │   │   └── [id]/
│   │   │   │   │       └── page.tsx # Página dedicada do agente
│   │   │   │   ├── education/
│   │   │   │   │   ├── page.tsx     # Capital School
│   │   │   │   │   ├── live/
│   │   │   │   │   │   └── page.tsx # Aula ao vivo (iFrame)
│   │   │   │   │   ├── recordings/
│   │   │   │   │   │   └── page.tsx # Gravações
│   │   │   │   │   └── library/
│   │   │   │   │       └── page.tsx # Biblioteca (PDFs, planilhas)
│   │   │   │   ├── profile/
│   │   │   │   │   └── page.tsx     # Perfil + LGPD (exclusão, portabilidade)
│   │   │   │   └── support/
│   │   │   │       └── page.tsx     # Chat de suporte
│   │   │   ├── (operator)/
│   │   │   │   ├── layout.tsx       # Operator layout
│   │   │   │   └── panel/
│   │   │   │       └── page.tsx     # Input dados Nelogica
│   │   │   └── (admin)/
│   │   │       ├── layout.tsx       # Admin layout
│   │   │       ├── dashboard/
│   │   │       │   └── page.tsx     # Métricas (MRR, churn, etc.)
│   │   │       ├── agents/
│   │   │       │   └── page.tsx     # CRUD agentes de IA
│   │   │       ├── education/
│   │   │       │   └── page.tsx     # CRUD aulas, biblioteca
│   │   │       ├── gamification/
│   │   │       │   └── page.tsx     # Config missões, desafios, XP
│   │   │       └── users/
│   │   │           └── page.tsx     # Gestão de usuários
│   │   ├── components/
│   │   │   ├── ui/                  # shadcn/ui (auto-generated)
│   │   │   │   ├── button.tsx
│   │   │   │   ├── card.tsx
│   │   │   │   ├── dialog.tsx
│   │   │   │   ├── skeleton.tsx
│   │   │   │   ├── toast.tsx
│   │   │   │   └── ...
│   │   │   ├── layout/
│   │   │   │   ├── Header.tsx
│   │   │   │   ├── NavTabs.tsx
│   │   │   │   └── ErrorBoundary.tsx
│   │   │   ├── agent/
│   │   │   │   ├── AgentCard.tsx
│   │   │   │   ├── AgentPage.tsx
│   │   │   │   ├── AgentChat.tsx
│   │   │   │   └── AgentStatus.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── NarrativeSummary.tsx
│   │   │   │   ├── PerformanceDashboard.tsx
│   │   │   │   └── TradeRecommendation.tsx
│   │   │   ├── gamification/
│   │   │   │   ├── GamificationSidebar.tsx
│   │   │   │   ├── XpBar.tsx
│   │   │   │   ├── StreakTracker.tsx
│   │   │   │   ├── DailyMissions.tsx
│   │   │   │   ├── WeeklyChallenges.tsx
│   │   │   │   └── Leaderboard.tsx
│   │   │   ├── education/
│   │   │   │   ├── CapitalSchoolSection.tsx
│   │   │   │   ├── LiveClassCard.tsx
│   │   │   │   ├── WeeklySchedule.tsx
│   │   │   │   └── MaterialLibrary.tsx
│   │   │   ├── operator/
│   │   │   │   └── OperatorPanel.tsx
│   │   │   └── admin/
│   │   │       ├── AdminPanel.tsx
│   │   │       ├── AgentCrud.tsx
│   │   │       └── MetricsDashboard.tsx
│   │   ├── hooks/
│   │   │   ├── use-auth.ts
│   │   │   ├── use-agent-data.ts
│   │   │   ├── use-websocket.ts
│   │   │   ├── use-gamification.ts
│   │   │   └── use-dashboard.ts
│   │   ├── lib/
│   │   │   ├── api-client.ts       # Fetch wrapper + snake↔camel interceptor
│   │   │   ├── websocket-client.ts  # WebSocket manager
│   │   │   ├── auth.ts             # JWT helpers, token storage
│   │   │   ├── utils.ts            # formatCurrency, formatDate, etc.
│   │   │   └── constants.ts
│   │   ├── stores/
│   │   │   ├── auth-store.ts       # Zustand: user, tokens
│   │   │   └── ui-store.ts         # Zustand: theme, sidebar, modais
│   │   └── types/
│   │       ├── api.ts              # ApiResponse<T>, PaginatedResponse<T>
│   │       ├── user.ts
│   │       ├── agent.ts
│   │       ├── education.ts
│   │       └── gamification.ts
│   ├── __tests__/
│   │   ├── components/
│   │   │   ├── agent/
│   │   │   ├── dashboard/
│   │   │   └── gamification/
│   │   ├── hooks/
│   │   └── lib/
│   └── public/
│       └── assets/
│
├── backend/
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .env.example
│   ├── .env                         # (gitignored)
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS, middleware
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── users_router.py        # FR1-FR6: auth, profile, LGPD
│   │   │   │   ├── agents_router.py       # FR7-FR15: agent interaction
│   │   │   │   ├── operations_router.py   # FR16-FR19: modos autônomo/guiado
│   │   │   │   ├── learning_router.py     # FR20-FR23: aprendizado adaptativo
│   │   │   │   ├── dashboard_router.py    # FR24-FR28: performance, histórico
│   │   │   │   ├── education_router.py    # FR29-FR35: aulas, biblioteca
│   │   │   │   ├── gamification_router.py # FR36-FR42: XP, missões, ranking
│   │   │   │   ├── operator_router.py     # FR43-FR46: input Nelogica
│   │   │   │   ├── admin_router.py        # FR47-FR51: CRUD, métricas
│   │   │   │   ├── support_router.py      # FR52-FR54: suporte
│   │   │   │   └── webhooks_router.py     # Hotmart webhooks
│   │   │   ├── deps.py                    # get_db, get_current_user, require_role
│   │   │   └── websocket.py              # WebSocket endpoints (agentes)
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py                   # User, Subscription
│   │   │   ├── agent_config.py           # AgentConfig
│   │   │   ├── recommendation.py         # Recommendation, Operation
│   │   │   ├── audit_log.py              # AuditLog (append-only)
│   │   │   ├── assessment.py             # Assessment, AssessmentResult
│   │   │   ├── education.py              # LiveClass, Recording, Material
│   │   │   ├── gamification.py           # XpEvent, Mission, Challenge, Rank
│   │   │   └── operator_data.py          # NelogicaInput
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── common.py                 # ApiResponse, PaginatedResponse, ErrorResponse
│   │   │   ├── user.py
│   │   │   ├── agent.py
│   │   │   ├── education.py
│   │   │   ├── gamification.py
│   │   │   └── operator.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── user_service.py
│   │   │   ├── auth_service.py           # JWT, Hotmart webhook processing
│   │   │   ├── agent_service.py          # Agent Engine SDK integration
│   │   │   ├── operation_service.py      # Modos autônomo/guiado
│   │   │   ├── learning_service.py       # Aprendizado individual
│   │   │   ├── dashboard_service.py
│   │   │   ├── education_service.py
│   │   │   ├── gamification_service.py   # XP engine, events
│   │   │   ├── operator_service.py
│   │   │   ├── audit_service.py          # Logging imutável
│   │   │   └── file_service.py           # GCS upload/download
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py                 # pydantic-settings
│   │   │   ├── security.py               # JWT encode/decode, RBAC decorators
│   │   │   ├── redis.py                  # Redis client (Memorystore)
│   │   │   ├── database.py               # SQLModel engine, session
│   │   │   ├── exceptions.py             # AppException, NotFoundError, etc.
│   │   │   ├── middleware.py             # Error handler, request_id, logging
│   │   │   └── response.py              # Wrapper helpers: success(), error()
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── helpers.py
│   ├── tests/
│   │   ├── conftest.py                   # Fixtures: db, client, auth
│   │   ├── api/
│   │   │   ├── test_users.py
│   │   │   ├── test_agents.py
│   │   │   ├── test_webhooks.py
│   │   │   └── ...
│   │   └── services/
│   │       ├── test_auth_service.py
│   │       ├── test_gamification_service.py
│   │       └── ...
│   └── alembic/
│       ├── alembic.ini
│       ├── env.py
│       └── versions/
│
├── agents/
│   ├── README.md
│   ├── shared/                          # Utilitários compartilhados entre agentes
│   │   ├── __init__.py
│   │   ├── market_data.py              # Acesso a dados de mercado
│   │   ├── user_profile.py             # Perfil e histórico do trader
│   │   └── audit.py                    # Logging padronizado
│   ├── agent-analise-tecnica/
│   │   ├── agent.py                    # ADK agent definition
│   │   ├── tools.py                    # Tools do agente
│   │   ├── config.yaml
│   │   └── tests/
│   ├── agent-fluxo-volume/
│   │   ├── agent.py
│   │   ├── tools.py
│   │   ├── config.yaml
│   │   └── tests/
│   ├── agent-estatistica/
│   │   ├── agent.py
│   │   ├── tools.py
│   │   ├── config.yaml
│   │   └── tests/
│   ├── agent-execucao/
│   │   ├── agent.py
│   │   ├── tools.py
│   │   ├── config.yaml
│   │   └── tests/
│   └── agent-gestao-risco/
│       ├── agent.py
│       ├── tools.py
│       ├── config.yaml
│       └── tests/
│
└── infra/
    ├── cloud-sql/
    │   └── init.sql                    # Schema inicial (se necessário)
    ├── cloud-run/
    │   ├── frontend-service.yaml
    │   └── backend-service.yaml
    └── scripts/
        ├── deploy-frontend.sh
        ├── deploy-backend.sh
        └── deploy-agents.sh
```

### Architectural Boundaries

**API Boundaries:**

| Boundary | Responsabilidade | Acesso |
|----------|-----------------|--------|
| `/api/v1/webhooks/` | Hotmart → provisionamento | Público (validação HMAC) |
| `/api/v1/users/`, `/api/v1/dashboard/` | Trader endpoints | RBAC: trader |
| `/api/v1/agents/`, `/api/v1/operations/` | Interação com agentes | RBAC: trader |
| `/api/v1/education/`, `/api/v1/gamification/` | Educação e gamificação | RBAC: trader |
| `/api/v1/operator/` | Input dados Nelogica | RBAC: operador |
| `/api/v1/admin/` | CRUD, métricas, gestão | RBAC: admin |
| `/api/v1/support/` | Histórico do trader | RBAC: suporte |
| `ws://api/v1/agents/{id}/stream` | WebSocket agentes | RBAC: trader (JWT no handshake) |

**Service Boundaries (Backend):**
- `auth_service` → Única camada que fala com Hotmart e gerencia JWT
- `agent_service` → Única camada que fala com Agent Engine SDK (circuit breaker aqui)
- `file_service` → Única camada que fala com GCS
- `audit_service` → Chamado por todos os services que precisam logar (injeção de dependência)
- `gamification_service` → Chamado por agent_service, education_service, user_service após eventos relevantes

**Data Boundaries:**
- Cada service acessa apenas seus próprios models via SQLModel session
- Nunca acesso direto ao banco entre services — sempre via service layer
- Redis: auth_service (sessions), agent_service (cache), core/middleware (rate limiting)
- GCS: file_service exclusivo (upload, download, presigned URLs)

### Requirements to Structure Mapping

| FR Category | Backend Router | Backend Service | Frontend Route | Frontend Components |
|-------------|---------------|-----------------|----------------|-------------------|
| FR1-FR6 Onboarding/Auth | `users_router`, `webhooks_router` | `auth_service`, `user_service` | `/login`, `/onboarding/*` | Login, Terms, Assessment |
| FR7-FR15 Agentes IA | `agents_router` | `agent_service`, `audit_service` | `/agents`, `/agents/[id]` | AgentCard, AgentPage, AgentChat |
| FR16-FR19 Modos Operação | `operations_router` | `operation_service` | `/dashboard` | TradeRecommendation, NarrativeSummary |
| FR20-FR23 Aprendizado | `learning_router` | `learning_service` | `/dashboard` | PerformanceDashboard |
| FR24-FR28 Dashboard | `dashboard_router` | `dashboard_service` | `/dashboard` | PerformanceDashboard, NarrativeSummary |
| FR29-FR35 Educação | `education_router` | `education_service`, `file_service` | `/education/*` | CapitalSchoolSection, LiveClassCard |
| FR36-FR42 Gamificação | `gamification_router` | `gamification_service` | Sidebar (todas) | GamificationSidebar, XpBar, Missions |
| FR43-FR46 Operador | `operator_router` | `operator_service` | `/panel` | OperatorPanel |
| FR47-FR51 Admin | `admin_router` | Todos os services | `/admin/*` | AdminPanel, AgentCrud, MetricsDashboard |
| FR52-FR54 Suporte | `support_router` | `user_service` | `/support` | Chat widget (terceiro) |
| FR55-FR59 RBAC/LGPD | `deps.py`, `middleware.py` | `auth_service`, `core/security` | Middleware Next.js | — |

### Integration Points

**Internal Communication:**
```
Frontend → Backend: REST API (TanStack Query) + WebSocket (agentes)
Backend → Agent Engine: SDK Python (agent_service.py)
Backend → Redis: Cache, sessions, rate limiting (core/redis.py)
Backend → Cloud SQL: SQLModel sessions (core/database.py)
Backend → GCS: File upload/download (file_service.py)
```

**External Integrations:**
```
Hotmart → Backend: Webhooks POST /api/v1/webhooks/hotmart (compra/cancelamento/vencimento)
Plataforma aulas → Frontend: iFrame embed (education/live)
Chat suporte → Frontend: Widget JS embed (support)
```

**Data Flow:**
```
Hotmart webhook → auth_service → user criado → assessment → dashboard
Trader → agente (WebSocket) → agent_service → Agent Engine SDK → response → audit_log → dashboard
Operador → operator_service → dados Nelogica → dashboard todos os traders + learning_service
Ação do trader → gamification_service → XP + missões + ranking
Admin → CRUD agentes/educação → agent_configs/education tables → reflete para traders
```

### Development Workflow

**DEV Environment:**
```bash
# Frontend (porta 3000)
cd frontend && npm run dev

# Backend (porta 8000)
cd backend && uvicorn app.main:app --reload

# Agentes (porta 8080 — teste local)
cd agents/agent-analise-tecnica && adk web
```

**Build & Deploy (GitHub Actions):**
```
Push to main → GitHub Actions →
  ├── frontend-ci-cd.yml → Build Next.js → Docker → Cloud Run (frontend)
  └── backend-ci-cd.yml → Lint + Test → Docker → Cloud Run (backend)

Agents: Deploy manual ou pipeline separado → Agent Engine
```

## Architecture Validation Results

### Coherence Validation ✅

**Decision Compatibility:** Todas as tecnologias escolhidas são compatíveis. Next.js 16 (React 19) + TanStack Query 5 + Zustand 5 no frontend. FastAPI 0.135+ + SQLModel + Alembic + Redis 7.2 no backend. ADK Python nos agentes. GCP (Cloud Run + Cloud SQL + Memorystore + GCS + Agent Engine) como plataforma unificada. Sem conflitos de versão ou runtime.

**Pattern Consistency:** Padrões de naming seguem convenções idiomáticas de cada linguagem (snake_case Python, camelCase TypeScript) com interceptor automático na fronteira. Wrapper de API padronizado, testes separados, RBAC por dependency injection — tudo alinhado com as decisões tecnológicas.

**Structure Alignment:** Monorepo com 3 workspaces independentes (frontend, backend, agents) suporta deploy independente via Cloud Run. Estrutura de diretórios mapeia 1:1 com as 9 categorias de FR. Boundaries claros entre services impedem acoplamento.

### Requirements Coverage Validation ✅

**Functional Requirements Coverage:** 59/59 FRs mapeados para routers, services e componentes específicos. Cada FR tem localização exata na estrutura do projeto.

**Non-Functional Requirements Coverage:** Todos os NFRs endereçados: performance (SSR, cache, async), segurança (TLS 1.3, AES-256, JWT, RBAC, rate limiting), escalabilidade (Cloud Run auto-scaling), confiabilidade (Cloud SQL HA, degradação graciosa), compliance (LGPD endpoints, audit logs, CNPI/CVM auditoria), acessibilidade (shadcn/ui WCAG 2.1 A).

### Implementation Readiness Validation ✅

**Decision Completeness:** Todas as decisões críticas documentadas com versões verificadas via web search. Stack completa especificada. Nenhuma decisão ambígua ou incompleta.

**Structure Completeness:** Árvore de diretórios completa com ~120 arquivos/pastas especificados. Cada arquivo tem comentário indicando sua responsabilidade. Mapeamento FR → arquivo é explícito.

**Pattern Completeness:** 22 áreas de conflito potencial identificadas e resolvidas. Exemplos concretos para API wrapper, naming, events, WebSocket messages. Anti-patterns documentados. Guidelines de enforcement claras.

### Gap Analysis Results

| # | Gap | Prioridade | Resolução |
|---|-----|-----------|-----------|
| 1 | Backup/restore strategy | Importante | Cloud SQL automated daily backups + point-in-time recovery |
| 2 | Health checks | Importante | `/api/v1/health` endpoint → Cloud Run probes |
| 3 | Logging estruturado | Nice-to-have | structlog JSON → Cloud Logging |
| 4 | CORS policy | Importante | FastAPI CORSMiddleware, origins = frontend URL |
| 5 | API versioning strategy | Nice-to-have | /api/v1/ definido, v2 via novo router |

Nenhum gap crítico. Gaps importantes são detalhes de implementação resolvíveis na primeira story.

### Architecture Completeness Checklist

**✅ Requirements Analysis**
- [x] Project context thoroughly analyzed (59 FRs, 5 jornadas, 4 roles)
- [x] Scale and complexity assessed (Alta, Full-stack, 10K users)
- [x] Technical constraints identified (Hotmart, Nelogica, Agent Engine, iFrame, chat widget)
- [x] Cross-cutting concerns mapped (7 concerns: auditoria, RBAC, LGPD, gamificação, aprendizado, degradação, real-time)

**✅ Architectural Decisions**
- [x] Critical decisions documented with versions (Next.js 16.1, FastAPI 0.135, TanStack Query 5.x, Zustand 5.x, Redis 7.2)
- [x] Technology stack fully specified (frontend, backend, agents, infra)
- [x] Integration patterns defined (REST, WebSocket, SDK, webhooks, iFrame)
- [x] Performance considerations addressed (cache, async, SSR, auto-scaling)

**✅ Implementation Patterns**
- [x] Naming conventions established (database, API, Python, TypeScript)
- [x] Structure patterns defined (backend, frontend, agents)
- [x] Communication patterns specified (events, WebSocket messages, state management)
- [x] Process patterns documented (error handling, loading, retry, auth flow)

**✅ Project Structure**
- [x] Complete directory structure defined (~120 files/pastas)
- [x] Component boundaries established (API, service, data boundaries)
- [x] Integration points mapped (5 internal, 3 external)
- [x] Requirements to structure mapping complete (59 FRs → routers, services, components)

### Architecture Readiness Assessment

**Overall Status:** READY FOR IMPLEMENTATION

**Confidence Level:** Alta — baseada em stack madura, padrões claros e cobertura completa de requisitos.

**Key Strengths:**
- Stack 100% GCP — integração nativa, sem gerenciamento multi-cloud
- Python backend + ADK agents = mesma linguagem, compartilhamento de código
- Padrões detalhados com exemplos concretos previnem inconsistência entre agentes de IA
- Mapeamento explícito FR → arquivo facilita implementação por stories
- Wrapper API padronizado + interceptor snake↔camel elimina ambiguidade na fronteira

**Areas for Future Enhancement:**
- Message broker (Pub/Sub) para eventos — MVP usa service layer síncrono
- CDN para assets estáticos — avaliar após métricas de performance
- APM e distributed tracing — quando escala justificar
- Redis Cluster — se Memorystore standard atingir limite

### Implementation Handoff

**AI Agent Guidelines:**
- Seguir todas as decisões arquiteturais exatamente como documentadas
- Usar padrões de implementação consistentemente em todos os componentes
- Respeitar estrutura do projeto e boundaries
- Consultar este documento para qualquer dúvida arquitetural

**First Implementation Priority:**
1. Inicializar monorepo com `create-next-app`, FastAPI scaffold, e `adk create`
2. Configurar CI/CD (GitHub Actions → Cloud Run)
3. Setup infra (Cloud SQL, Memorystore, GCS, Secret Manager)
4. Implementar auth (Hotmart webhooks → JWT)

