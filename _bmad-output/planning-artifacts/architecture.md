---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
lastStep: 8
status: 'complete'
completedAt: '2026-03-05'
lastEdited: '2026-03-27'
inputDocuments: [product-brief-ai-finance-app-2026-03-02.md, prd.md, ux-design-specification.md]
workflowType: 'architecture'
project_name: 'ai-finance-app'
user_name: 'Alex'
date: '2026-03-05'
rewriteReason: 'PRD atualizado: Firebase Auth + Firestore, remoção PostgreSQL/Redis/JWT, 2 workspaces, Panda Video API + Zoom'
editHistory:
  - date: '2026-03-27'
    changes: 'Migracao Stripe → Pagar.me como gateway ativo. Stripe mantido como codigo morto. Adapter pattern para trocar provider via config. Webhooks: order.paid, order.canceled, charge.refunded. Secrets: PAGARME_API_KEY, PAGARME_ENCRYPTION_KEY. Auth flow, data flow, componentes arquiteturais atualizados'
  - date: '2026-03-26'
    changes: 'Seguranca e Sessao: SendGrid substitui ActiveCampaign. Novas colecoes Firestore (user_devices, login_verification_codes). Auth flow expandido (2FA + device check + subscription gate). Novos services (sendgrid_service, verification_code_service, device_service). Sessao longa (browserLocalPersistence)'
  - date: '2026-03-24'
    changes: 'Migracao Hotmart → Stripe checkout proprio. Monorepo 2 → 3 workspaces (+ checkout). Novo Cloud Run service. Stripe como dependencia. Catalogo de produtos. Colecoes orders/products/webhook_events adicionadas'
---

# Architecture Decision Document

_Reescrita completa baseada no PRD atualizado (2026-03-05). Atualizado em 2026-03-26: SendGrid substitui ActiveCampaign, 2FA no login, device management (max 2), sessao longa, subscription gate._

## Project Context Analysis

### Requirements Overview

**Requisitos Funcionais:**
70 FRs organizados em 12 dominios funcionais. O core arquitetural gira em torno da infraestrutura de consumo de agentes de IA (FR7-FR11) expostos por runtimes externos e consumidos pela plataforma via facade backend. Modos de operacao (FR12-FR15) e aprendizado adaptativo (FR16-FR19) sao Phase 2. Suportado por autenticacao Firebase Auth + checkout proprio Stripe (FR1-FR6, FR80-FR87), seguranca avancada com 2FA e device management (FR88-FR92), sessao longa e subscription gate (FR92-FR94), emails transacionais via SendGrid (FR95), dashboard de performance (FR20-FR24), educacao integrada com Panda Video + Zoom (FR25-FR31), gamificacao transversal (FR32-FR38), painel administrativo com catalogo de produtos (FR43-FR46, FR85), suporte e compliance (FR47-FR54), checkout e billing independente (FR80-FR87).

Implicacoes arquiteturais:
- Firebase Auth + Firestore como stack unica de backend — simplifica infra, elimina ORM e migrations
- Agentes de IA consumidos (nao construidos) — plataforma precisa de registry + camada de abstracao de runtime para consumir APIs externas sem acoplamento de UX
- Panda Video API para videos gravados + Zoom para aulas ao vivo — duas integracoes externas de educacao
- Admin cadastra agentes dinamicamente — registry em Firestore com CRUD
- Dados fluem de multiplas fontes (checkout Pagar.me, Panda Video, Pluggy) para multiplos consumidores (dashboards, gamificacao)
- 2FA no login com codigo 5 digitos via SendGrid (email + WhatsApp fallback) — novo fluxo de autenticacao
- Device management: max 2 dispositivos por conta, fingerprinting, colecao Firestore
- Subscription gate: acesso condicionado a assinatura ativa, defense in depth (frontend + backend)
- SendGrid substitui ActiveCampaign — 6 emails transacionais com dynamic templates

**Requisitos Nao-Funcionais:**
- **Performance:** FCP < 2s, TTI < 4s, dashboard < 3s, streaming < 500ms quando aplicavel, API < 1s, Lighthouse > 70
- **Seguranca:** TLS 1.3, AES-256 em repouso, Firebase Auth com custom claims, RBAC 4 roles, validacao webhooks Pagar.me (HMAC-SHA256), 2FA por email/WhatsApp no login, device management (max 2), subscription gate, rate limiting, CSRF/XSS prevention
- **Escalabilidade:** 10.000 usuarios simultaneos, suporte a 10x sem redesign, streams apenas sob demanda, Firestore com design de colecoes otimizado
- **Confiabilidade:** 99.9% uptime, zero data loss, failover automatico, degradacao graciosa por agente
- **Compliance:** LGPD completo, CNPI/CVM (auditoria), logs imutaveis, disclaimer obrigatorio
- **Acessibilidade:** WCAG 2.1 nivel A

**Escala & Complexidade:**

- Dominio primario: Full-stack (SPA + API + Firebase + runtime abstraction + optional streaming + batch processing)
- Nivel de complexidade: Alto
- Componentes arquiteturais estimados: ~15-17 (auth, 2FA verification, device management, subscription gate, API, agent registry, agent runtime integration, optional streaming, gamification engine, education service, checkout module, product catalog, pagarme billing, sendgrid email, admin panel, audit logger, file storage)

### Technical Constraints & Dependencies

- **Runtimes de agentes externos:** Agentes provisionados externamente em Cloud Run — comunicacao via HTTP/stream, necessita timeout, retry, circuit breaker e normalizacao de contrato
- **Pagar.me:** Gateway ativo. Billing proprio via checkout em subdominio dedicado (`checkout.theopencapital.com.br`). Orders API para Pix, credito a vista com desconto, parcelado ate 12x. Webhooks: order.paid, order.canceled, charge.refunded. Checkout transparente (formulario proprio). Adapter pattern permite trocar provider via config. Stripe mantido como codigo morto para uso futuro
- **Firebase Auth:** Autenticacao gerenciada — custom claims para RBAC, provisionamento via checkout Pagar.me
- **Firebase Firestore:** Banco de dados principal — NoSQL document-based, security rules para isolamento por usuario
- **Panda Video:** API para videos gravados — listagem, organizacao por categorias, embed do player. Dependencia externa
- **Zoom:** Aulas ao vivo — link/embed de sala. Admin cadastra links na plataforma
- **Chat de suporte:** Widget de terceiro embeddado — dependencia externa
- **Horarios de operacao:** B3 (10h-17h) + cripto 24/7 — sistema precisa operar em dois regimes

### Cross-Cutting Concerns Identified

1. **Auditoria & Compliance:** Colecao `audit_logs` append-only no Firestore com todas as recomendacoes dos agentes (timestamp, input, decisao, justificativa, resultado). Permeia agentes, modos de operacao e aprendizado
2. **RBAC:** 4 roles via Firebase Auth custom claims cruzam toda a aplicacao — cada endpoint, cada tela, cada acao
3. **LGPD:** Consentimento, retencao, exclusao e portabilidade afetam todos os modulos que armazenam dados do trader
4. **Gamificacao:** Eventos de XP sao gerados por educacao, acesso diario, exploracao de agentes — engine transversal que escuta acoes de multiplos modulos
5. **Degradacao Graciosa:** Falha em um agente nao pode afetar os demais. Falha na educacao nao pode afetar dashboard. Isolamento e arquitetural
6. **Real-time vs Batch:** streaming sob demanda para agentes conversacionais, request/response para agentes action, polling/refresh para dados do operador — tres padroes de atualizacao coexistentes

## Starter Template Evaluation

### Primary Technology Domain

Full-stack split (Next.js frontend + FastAPI backend) baseado nos requisitos do projeto: SPA com modos de interacao distintos para agentes, API Python para integracao com runtimes externos, Firebase (Auth + Firestore) como backend-as-a-service para dados e autenticacao.

### Technical Preferences

- **Backend:** Python (FastAPI) — facade de runtime para agentes externos, contratos canonicos e observabilidade centralizada
- **Database:** Firebase Firestore (NoSQL, managed, serverless)
- **Auth:** Firebase Auth (managed, custom claims)
- **Experiencia do time:** Alta
- **Deploy:** GitHub Actions CI/CD -> Google Cloud Run
- **Cloud:** GCP (Cloud Run + Firebase)

### Starter Options Considered

| Starter | Pros | Contras | Decisao |
|---------|------|---------|---------|
| create-next-app + shadcn init | Setup oficial, Next.js 16, TypeScript, Tailwind 4, shadcn/ui | Sem backend — apenas frontend | Adotado para frontend |
| FastAPI scaffold manual | Backend production-ready, async, tipado | Sem ORM necessario (Firestore SDK direto) | Adotado para backend |
| Firebase + Next.js (full-stack) | Tudo integrado | Lock-in total, menos controle no backend | Descartado — backend Python necessario para facade de runtime, auditoria e contratos |

### Selected Starter: Monorepo com 3 Workspaces

**Rationale:**
O projeto exige tres dominios tecnologicos distintos: app principal (frontend SPA autenticado), checkout (frontend publico em subdominio) e API Python (backend compartilhado). Cada um com ciclo de deploy independente. Firebase substitui a necessidade de um workspace de banco de dados/infra. Agentes sao consumidos via runtimes externos (time externo), nao construidos dentro do projeto. Cloud Run suporta deploy independente de cada servico.

**Initialization Commands:**

```bash
# Frontend (Next.js 16 + shadcn/ui)
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir
cd frontend && npx shadcn@latest init

# Backend (FastAPI + Firebase Admin SDK)
mkdir -p backend/app
# Estrutura:
# app/main.py, app/api/, app/core/, app/services/
# Dependencias: fastapi, firebase-admin, httpx, tenacity, pytest, uvicorn
```

**Architectural Decisions Provided by Starters:**

**Language & Runtime:**
- Frontend: TypeScript 5 + React 19 + Next.js 16 (App Router)
- Backend: Python 3.12+ + FastAPI 0.135+ + Uvicorn

**Styling Solution:**
- Tailwind CSS 4 + shadcn/ui (dark theme default, customizavel)

**Build Tooling:**
- Frontend: Turbopack (Next.js 16 built-in)
- Backend: Docker + uvicorn
- CI/CD: GitHub Actions -> Cloud Run deploy

**Testing Framework:**
- Frontend: Vitest + React Testing Library
- Backend: pytest + httpx (async test client)

**Code Organization:**
- Monorepo com 3 workspaces independentes
- Frontend (app): App Router (app/), components/, lib/, hooks/
- Checkout (publico): App Router, SSR, Pagar.me checkout transparente (formulario proprio), paginas de produto/cadastro/pagamento/confirmacao
- Backend: app/api/ (routes), app/core/ (config, security), app/services/ (business logic)

**Development Experience:**
- Frontend: Hot reload via Turbopack, TypeScript strict mode
- Backend: Hot reload via uvicorn --reload, type hints

**Note:** Inicializacao do projeto usando estes comandos sera a primeira story de implementacao.

## Core Architectural Decisions

### Decision Priority Analysis

**Critical Decisions (Block Implementation):**
- Data architecture: Firebase Firestore + Firebase Auth (custom claims)
- Auth: Checkout Pagar.me -> Firebase Auth user creation + custom claims para RBAC
- API: REST (FastAPI) + streaming opcional sob demanda
- Frontend: Next.js 16 + TanStack Query + Zustand
- Deploy: GitHub Actions -> Cloud Run (DEV + PROD)

**Important Decisions (Shape Architecture):**
- Audit logs em colecao dedicada Firestore (append-only, compliance)
- File storage via Firebase Storage (PDFs, planilhas da biblioteca)
- Backend <-> Runtimes de agentes via provider abstraction
- Secrets via Google Secret Manager
- Panda Video API para videos gravados
- Zoom links/embeds para aulas ao vivo

**Deferred Decisions (Post-MVP):**
- CDN para assets estaticos (avaliar apos metricas de performance)
- Redis/Memorystore para caching (se Firestore nao atender latencia)
- Observability avancada (APM, distributed tracing)

### Data Architecture

| Decisao | Escolha | Rationale |
|---------|---------|-----------|
| Database | Firebase Firestore | NoSQL document-based, serverless, auto-scaling, security rules nativas, SDK para Python e JS |
| Auth | Firebase Auth | Managed auth, custom claims para RBAC, integracao nativa com Firestore security rules |
| Audit logs | Colecao dedicada Firestore | Documentos append-only (nunca update/delete), query por user_id + agent_id + timestamp |
| File storage | Firebase Storage | PDFs, planilhas da biblioteca educacional, integrado com Firebase Auth para controle de acesso |
| Caching | Firestore in-memory (SDK) | Cache local do SDK Firestore para leituras frequentes. Redis/Memorystore se necessario post-MVP |
| Session/tokens | Firebase Auth tokens | ID tokens gerenciados pelo Firebase, custom claims para roles, refresh automatico |

**Modelo de dados — colecoes Firestore:**

```
users/{userId}
  - email, displayName, role, traderLevel, xp, rank, streak, createdAt, updatedAt
  - assessmentCompleted, termsAccepted, subscriptionStatus, subscriptionExpiresAt

agent_configs/{agentId}
  - name, description, type, markets[], status (active/inactive)
  - runtimeEndpoint, interactionMode, transportMode, resultMode
  - rendererKey, supportsSession, inputSchema, config{}, createdAt, updatedAt, createdBy

audit_logs/{logId}
  - userId, agentId, action, inputData, decision, justification, result
  - timestamp, requestId
  (append-only — NUNCA update ou delete)

operations/{operationId}
  - userId, asset, market, entryPrice, exitPrice, volume, pnl
  - operatorId, createdAt, validatedAt

recommendations/{recId}
  - userId, agentId, type, content, confidence, feedback
  - createdAt, status

education_live_classes/{classId}
  - title, professor, category, zoomLink, scheduledAt, duration
  - traderLevel, status, createdBy

education_videos/{videoId}
  - title, description, category, subject, traderLevel
  - pandaVideoId, pandaVideoUrl, thumbnailUrl
  - createdAt, createdBy

education_materials/{materialId}
  - title, description, category, traderLevel
  - fileUrl (Firebase Storage), fileType (pdf/xlsx), fileSize
  - createdAt, createdBy

gamification_missions/{missionId}
  - title, description, xpReward, type (daily/weekly)
  - criteria{}, isActive, createdBy

users/{userId}/gamification_progress/{progressId}
  - missionId, completed, completedAt, xpEarned

users/{userId}/xp_events/{eventId}
  - source, action, xpAmount, timestamp

leaderboard/{period}
  - rankings[]: {userId, displayName, xp, rank, position}
  - updatedAt

products/{productId}
  - name, slug, description, imageUrl
  - priceCashCents, priceInstallmentTotalCents, installments
  - paymentMethods[] (pix, card), status (active/inactive)
  - createdAt, updatedAt, createdBy

orders/{orderId}
  - orderId, userUid, productSlug
  - amountCents, paymentMethod, installments
  - status (pending/paid/failed/refunded)
  - pagarmeOrderId, stripePaymentIntentId (legacy), xpromo
  - createdAt, updatedAt, paidAt

webhook_events/{eventId}
  - status (processing/processed/ignored), eventType
  - processedByRequestId, createdAt, updatedAt
  (idempotencia — previne processamento duplicado de webhooks Pagar.me/Stripe)

users/{userId}/devices/{deviceId}
  - deviceName (ex: "Chrome - Windows"), deviceFingerprint
  - userAgent, ipAddress, isAuthorized
  - lastSeenAt, createdAt
  (max 2 devices autorizados por usuario)

login_verification_codes/{codeId}
  - userId, email, code (5 digitos numerico)
  - method (email/whatsapp)
  - status (pending/verified/expired/exhausted)
  - attempts (int), maxAttempts (3)
  - createdAt, expiresAt (TTL 10 minutos)
  (rate limit: max 5 codigos por hora por email)
```

**Firestore Security Rules (principios):**
- Cada usuario le/escreve apenas seus proprios dados
- `audit_logs`: apenas backend (Admin SDK) escreve; ninguem deleta
- `agent_configs`: apenas role admin escreve
- `products`: apenas role admin escreve; endpoint publico le produtos ativos
- `orders`: backend (Admin SDK) escreve via checkout/webhooks; usuario le seus proprios
- `webhook_events`: apenas backend (Admin SDK) escreve (idempotencia)
- `users/{userId}/devices`: backend escreve (registro/revogacao); usuario le seus proprios devices
- `login_verification_codes`: apenas backend escreve e valida; ninguem le diretamente
- `education_*`: apenas role admin escreve, traders leem
- `operations`: apenas role operador escreve, traders leem seus proprios dados
- Rate limiting via Cloud Functions ou middleware backend

### Authentication & Security

| Decisao | Escolha | Rationale |
|---------|---------|-----------|
| Auth provider | Firebase Auth | Managed, SDKs oficiais Python/JS, custom claims, integracao Firestore |
| User provisioning | Checkout Pagar.me -> backend cria user via Firebase Admin SDK | Registro no checkout + pagamento = conta criada e ativada |
| RBAC | Firebase Auth custom claims (role: trader/operador/admin/suporte) | Propagado automaticamente no ID token, verificavel no frontend e backend |
| Token strategy | Firebase ID tokens (1h auto-refresh) | Gerenciado pelo SDK, sem implementacao manual de JWT/refresh |
| Webhook validation | Pagar.me HMAC-SHA256 signature | Prevenir falsificacao de webhooks |
| Encryption at rest | Firestore encryption (Google-managed) | Dados financeiros sensiveis, encryption transparente |
| Encryption in transit | TLS 1.3 | Padrao de seguranca |
| Rate limiting | Middleware FastAPI (in-memory ou Firestore counters) | Protecao contra abuso, por IP + por usuario |
| LGPD | Consentimento explicito, soft-delete com retencao, endpoint de exclusao/portabilidade | Compliance obrigatorio |

**Fluxo de autenticacao (checkout proprio):**

```
1. Visitante acessa checkout.theopencapital.com.br e escolhe produto
2. Visitante preenche cadastro em /[product-slug]/cadastro
3. POST /api/v1/checkout/register -> backend cria usuario no Firebase Auth (email + senha)
4. Backend seta custom claims: {role: "trader", subscription: "pending"}
5. Backend cria documento em users/{userId} no Firestore
6. Usuario avanca para /[product-slug]/pagamento
7. POST /api/v1/checkout/create-order -> Pagar.me Order criado via adapter
8. Usuario paga via Pix, credito a vista ou parcelado (formulario proprio, checkout transparente Pagar.me)
9. Pagar.me envia webhook order.paid -> POST /api/v1/webhooks/pagarme
10. Backend valida assinatura HMAC-SHA256
11. Backend atualiza custom claims: {subscription: "active", subscription_expires_at: +365d}
12. Backend atualiza order status para "paid"
13. Email de boas-vindas enviado via SendGrid
14. Email de confirmacao de pagamento enviado via SendGrid
15. Usuario faz login no app principal (ver fluxo de login abaixo)
```

**Fluxo de login (app principal — com 2FA e device check):**

```
1. Usuario informa email + senha no frontend
2. Firebase Auth valida credenciais (frontend SDK)
3. Frontend envia request ao backend: POST /api/v1/auth/verify-login
4. Backend verifica subscription (custom claims):
   - Se subscription != "active" OU subscription_expires_at < now → retorna {redirect: "/renovacao"}
5. Backend identifica dispositivo (fingerprint: User-Agent + device_id cookie UUID)
6. Backend verifica devices em users/{userId}/devices/:
   - Se device conhecido (fingerprint match) → atualiza lastSeenAt → passo 8
   - Se device novo e < 2 autorizados → registra device + envia email aviso (SendGrid) → passo 8
   - Se device novo e = 2 autorizados → retorna {blocked: "device_limit", devices: [...]}
7. Frontend exibe tela de limite de dispositivos (se bloqueado) → FIM
8. Backend gera codigo 5 digitos, salva em login_verification_codes (TTL 10min)
9. SendGrid envia codigo por email (+ WhatsApp se habilitado pelo usuario)
10. Frontend exibe tela de input de codigo (5 campos, auto-advance)
11. Usuario digita codigo → POST /api/v1/auth/verify-code
12. Backend valida: codigo correto + nao expirado + < 3 tentativas
    - Se invalido: incrementa attempts. Apos 3 erros: status=exhausted, gera novo codigo
    - Se valido: status=verified
13. Frontend configura setPersistence(browserLocalPersistence)
14. Sessao criada — ID token com custom claims disponivel
15. Todas as requests ao backend incluem ID token no header Authorization
16. Backend verifica token via Firebase Admin SDK + checa custom claims + subscription
17. Refresh token persiste ~1 ano (sessao longa). ID token renova automaticamente a cada ~55min
```

**Fluxo de subscription gate (defense in depth):**

```
Frontend (middleware Next.js):
1. onAuthStateChanged verifica custom claims no ID token
2. Se subscription != "active" → redirect /renovacao
3. Rotas permitidas sem subscription: /renovacao, /profile, /logout

Backend (dependency injection):
1. Cada endpoint protegido verifica custom claims via Firebase Admin SDK
2. Se subscription != "active" → retorna 403 {code: "SUBSCRIPTION_REQUIRED"}
3. Endpoints do checkout sao publicos (nao exigem subscription)
```

**Fluxo de revogacao (reembolso):**

```
1. Pagar.me envia webhook charge.refunded -> POST /api/v1/webhooks/pagarme
2. Backend valida assinatura HMAC-SHA256
3. Backend atualiza order status para "refunded"
4. Backend atualiza custom claims: {subscription: "cancelled"}
5. Backend revoga refresh tokens do usuario (Firebase Admin SDK)
6. Proximo request do usuario retorna 403 → redirect /renovacao
```

### API & Communication Patterns

| Decisao | Escolha | Rationale |
|---------|---------|-----------|
| API style | REST | FastAPI nativo, OpenAPI docs automatico, padrao do time |
| Streaming | SSE/WebSocket nativo FastAPI quando necessario | Agentes conversacionais com feedback incremental |
| Backend <-> Agent Runtime | HTTP/stream via provider interno | Comunicacao normalizada, timeout, retry e circuit breaker |
| Backend <-> Firestore | Firebase Admin SDK (Python) | Acesso server-side com privilegios admin, sem security rules |
| Frontend <-> Firestore | Firebase JS SDK (leituras real-time) | Listeners para updates de dashboard e gamificacao |
| Backend <-> Panda Video | REST API (httpx) | Listagem e gestao de videos gravados |
| Backend <-> SendGrid | SendGrid Python SDK (sendgrid) | Emails transacionais (6 templates) + WhatsApp messaging |
| API docs | Swagger/OpenAPI (FastAPI auto-generated) | Zero esforco, sempre atualizado |
| Error handling | Respostas padronizadas JSON: `{detail, code, status}` | Consistencia, facilidade de parsing no frontend |
| Serialization | Pydantic v2 (via FastAPI) | Validacao + serializacao unificada |

**Nota sobre acesso ao Firestore:**
- **Backend (Python):** Firebase Admin SDK — bypassa security rules, acesso total. Usado para writes criticos (audit logs, operacoes, webhooks)
- **Frontend (JS):** Firebase JS SDK — respeitando security rules. Usado para reads real-time (dashboard, gamificacao, perfil)
- **Writes do frontend:** Sempre via API REST (backend valida e escreve no Firestore). Frontend NUNCA escreve diretamente no Firestore

### Frontend Architecture

| Decisao | Escolha | Versao | Rationale |
|---------|---------|--------|-----------|
| Framework | Next.js (App Router) | 16 | SSR/SSG para performance, SPA-like com App Router |
| Server state | TanStack Query | 5.x | Cache, invalidacao, background refetch para dados da API REST |
| Client state | Zustand | 5.x | Estado local leve (tema, UI state, preferencias), minimal boilerplate |
| Real-time state | Firebase JS SDK (onSnapshot) | latest | Listeners Firestore para dashboard e gamificacao em real-time |
| Styling | Tailwind CSS + shadcn/ui | Tailwind 4, shadcn latest | Design system consistente, dark theme, componentes acessiveis |
| Forms | React Hook Form + Zod | latest | Validacao type-safe, performance, integracao com shadcn/ui |
| Real-time (agentes) | Streaming sob demanda (SSE/WebSocket) | — | Apenas para agentes com `transport_mode=stream` |
| Video player | Panda Video embed | — | Player gerenciado pela Panda Video, embed via iframe/SDK |
| Icons | Lucide React | latest | Padrao do shadcn/ui |
| Auth | Firebase JS SDK (onAuthStateChanged) | latest | Login, logout, token management automatico |

### Infrastructure & Deployment

| Decisao | Escolha | Rationale |
|---------|---------|-----------|
| Cloud | GCP + Firebase | Cloud Run, Firebase (Auth + Firestore + Storage) |
| Compute | Cloud Run (3 servicos: frontend + backend + checkout) | Serverless, auto-scaling, pay-per-use |
| Database | Firebase Firestore | Managed, serverless, auto-scaling, security rules |
| Auth | Firebase Auth | Managed, custom claims, SDKs oficiais |
| File storage | Firebase Storage | PDFs, planilhas, integrado com Firebase Auth |
| Secrets | Google Secret Manager | Chaves API (Pagar.me, Panda Video, SendGrid), PAGARME_API_KEY, PAGARME_ENCRYPTION_KEY, Stripe keys (legacy/morto), SendGrid API key |
| CI/CD | GitHub Actions | 3 pipelines: frontend + backend + checkout, deploy automatico |
| Environments | DEV + PROD | Projetos Firebase separados (dev/prod), Cloud Run separado |
| Monitoring | Cloud Monitoring + Cloud Logging | Nativo GCP, sem custo adicional |
| DNS/SSL | Cloud Run managed HTTPS | TLS automatico |

### Decision Impact Analysis

**Implementation Sequence:**
1. Firebase setup (Auth + Firestore + Storage + Security Rules)
2. Backend FastAPI (auth middleware, Firestore integration, API REST)
3. Frontend Next.js (setup, shadcn, Firebase Auth, routing)
4. Integracao frontend <-> backend (TanStack Query + Firebase real-time)
5. Integracoes externas (Pagar.me checkout/webhooks, Panda Video API, Zoom)
6. Checkout frontend (Next.js SSR, subdominio)
7. CI/CD GitHub Actions (3 pipelines)

**Cross-Component Dependencies:**
- Auth permeia tudo: Checkout Pagar.me -> backend (Firebase Admin SDK) -> frontend (Firebase JS SDK) -> custom claims em cada endpoint
- Firestore e compartilhado: backend escreve (Admin SDK), frontend le (JS SDK com security rules)
- Audit logs sao escritos por: agent_service (recomendacoes), admin actions, operator panel (input dados)
- Gamificacao escuta eventos de: educacao, login diario, exploracao de agentes — service layer no backend
- TanStack Query no frontend para API REST; Firebase onSnapshot para real-time

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

**20 areas de conflito potencial identificadas** onde agentes de IA poderiam fazer escolhas diferentes. Padroes definidos abaixo garantem consistencia.

### Naming Patterns

**Firestore Collection/Document Naming:**
- Colecoes: `snake_case` plural -> `users`, `audit_logs`, `agent_configs`, `education_videos`
- Campos de documentos: `snake_case` -> `user_id`, `created_at`, `is_active`
- Subcollections: `snake_case` -> `users/{id}/xp_events`, `users/{id}/gamification_progress`
- Document IDs: auto-generated (Firestore) para entidades, `userId` para documentos de perfil

**API Naming Conventions:**
- Base path: `/api/v1/`
- Endpoints: plural, kebab-case -> `/api/v1/users`, `/api/v1/agent-configs`, `/api/v1/audit-logs`
- Route params: `{id}` -> `/api/v1/users/{id}`
- Query params: `snake_case` -> `?page_size=20&sort_by=created_at`
- Headers custom: `X-Request-Id`, `X-User-Role`
- JSON fields: `snake_case` em toda a API -> `user_id`, `created_at`, `is_active`

**Backend Code Naming (Python):**
- Funcoes/variaveis: `snake_case` -> `get_user_by_id`, `validate_webhook`
- Classes: `PascalCase` -> `UserService`, `AgentConfig`, `AuditLogService`
- Constantes: `UPPER_SNAKE_CASE` -> `MAX_RETRY_COUNT`, `PANDA_VIDEO_API_URL`
- Arquivos/modulos: `snake_case` -> `user_service.py`, `agent_config.py`
- Routers FastAPI: `{dominio}_router.py` -> `users_router.py`, `agents_router.py`

**Frontend Code Naming (TypeScript):**
- Componentes: `PascalCase` -> `AgentCard.tsx`, `PerformanceDashboard.tsx`
- Hooks: `camelCase` com prefix `use` -> `useAgentData.ts`, `useAgentStream.ts`
- Utilitarios: `camelCase` -> `formatCurrency.ts`, `parseApiResponse.ts`
- Variaveis/funcoes: `camelCase` -> `getUserData`, `isLoading`
- Pastas: `kebab-case` -> `agent-cards/`, `performance-dashboard/`
- Types/Interfaces: `PascalCase` -> `User`, `AgentConfig`, `ApiResponse<T>`
- Constantes: `UPPER_SNAKE_CASE` -> `API_BASE_URL`, `WS_RECONNECT_INTERVAL`

**Conversao snake_case <-> camelCase:**
- Interceptor no frontend (TanStack Query) converte automaticamente `snake_case` (API) -> `camelCase` (JS) nas responses
- Interceptor converte `camelCase` (JS) -> `snake_case` (API) nos requests
- Nenhuma conversao manual nos componentes
- Firebase JS SDK retorna campos como estao no Firestore (snake_case) — interceptor no hook converte

### Structure Patterns

**Backend (Python):**
```
backend/
├── app/
│   ├── main.py                 # FastAPI app, middleware, startup
│   ├── api/
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── users_router.py        # FR1-FR6: auth, profile, LGPD
│   │   │   ├── agents_router.py       # FR7-FR11: agent registry, interaction
│   │   │   ├── dashboard_router.py    # FR20-FR24: performance, historico
│   │   │   ├── education_router.py    # FR25-FR31: aulas, videos, biblioteca
│   │   │   ├── gamification_router.py # FR32-FR38: XP, missoes, ranking
│   │   │   ├── checkout_router.py      # FR80-FR87: registro, pagamento, orders (adapter Pagar.me/Stripe)
│   │   │   ├── admin_router.py        # FR43-FR46, FR85: CRUD, metricas, produtos
│   │   │   └── support_router.py      # FR47-FR49: suporte
│   │   ├── deps.py                    # get_current_user, require_role
│   │   └── agents_stream_router.py   # Stream endpoints opcionais (agentes conversacionais)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py           # Firebase Auth, user provisioning, email sender adapter
│   │   ├── user_service.py
│   │   ├── agent_service.py          # Agent runtime abstraction + envelope canonico
│   │   ├── dashboard_service.py
│   │   ├── education_service.py      # Panda Video API + Zoom + materiais
│   │   ├── gamification_service.py   # XP engine, events
│   │   ├── pagarme_service.py          # Pagar.me Orders API, webhooks, provisionamento (gateway ativo)
│   │   ├── stripe_service.py          # Stripe PaymentIntent (CODIGO MORTO — mantido para uso futuro)
│   │   ├── product_service.py         # CRUD catalogo de produtos
│   │   ├── sendgrid_service.py        # Emails transacionais (6 templates) + WhatsApp fallback
│   │   ├── verification_code_service.py # Gera, armazena e valida codigos 2FA (Firestore + SendGrid)
│   │   ├── device_service.py          # Device management: fingerprint, registro, revogacao, limite 2
│   │   ├── audit_service.py          # Logging imutavel (Firestore)
│   │   └── file_service.py           # Firebase Storage upload/download
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                 # pydantic-settings
│   │   ├── security.py               # Firebase token verification, RBAC
│   │   ├── firebase.py               # Firebase Admin SDK initialization
│   │   ├── exceptions.py             # AppException, NotFoundError, etc.
│   │   ├── middleware.py             # Error handler, request_id, logging
│   │   └── response.py              # Wrapper helpers: success(), error()
│   └── schemas/
│       ├── __init__.py
│       ├── common.py                 # ApiResponse, PaginatedResponse, ErrorResponse
│       ├── user.py
│       ├── agent.py
│       ├── checkout.py                # CheckoutUserRegistration, PaymentIntent, Order
│       ├── product.py                 # Product CRUD schemas
│       ├── education.py
│       └── gamification.py
├── tests/
│   ├── conftest.py                   # Fixtures: firebase mock, client, auth
│   ├── api/
│   │   ├── test_users.py
│   │   ├── test_agents.py
│   │   ├── test_webhooks.py
│   │   └── ...
│   └── services/
│       ├── test_auth_service.py
│       ├── test_gamification_service.py
│       └── ...
├── requirements.txt
└── Dockerfile
```

**Frontend (TypeScript):**
```
frontend/
├── src/
│   ├── app/                    # Next.js App Router
│   │   ├── globals.css
│   │   ├── layout.tsx           # Root layout (providers, theme, Firebase init)
│   │   ├── login/
│   │   │   └── page.tsx         # Login page (Firebase Auth)
│   │   ├── onboarding/
│   │   │   ├── terms/
│   │   │   │   └── page.tsx     # Termos de uso + disclaimer
│   │   │   ├── password/
│   │   │   │   └── page.tsx     # Troca de senha
│   │   │   └── assessment/
│   │   │       └── page.tsx     # Assessment de nivel
│   │   ├── (auth)/
│   │   │   ├── layout.tsx       # Auth layout (header, nav tabs)
│   │   │   ├── dashboard/
│   │   │   │   └── page.tsx     # Dashboard principal
│   │   │   ├── agents/
│   │   │   │   ├── page.tsx     # Lista de agentes (registry)
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx # Pagina dedicada do agente
│   │   │   ├── education/
│   │   │   │   ├── page.tsx     # Capital School
│   │   │   │   ├── live/
│   │   │   │   │   └── page.tsx # Aulas ao vivo (Zoom embed/link)
│   │   │   │   ├── videos/
│   │   │   │   │   └── page.tsx # Videos gravados (Panda Video)
│   │   │   │   └── library/
│   │   │   │       └── page.tsx # Biblioteca (PDFs, planilhas)
│   │   │   ├── profile/
│   │   │   │   └── page.tsx     # Perfil + LGPD (exclusao, portabilidade)
│   │   │   └── support/
│   │   │       └── page.tsx     # Chat de suporte
│   │   ├── (operator)/
│   │   │   ├── layout.tsx       # Operator layout
│   │   │   └── panel/
│   │   │       └── page.tsx     # Input dados Nelogica
│   │   └── (admin)/
│   │       ├── layout.tsx       # Admin layout
│   │       ├── dashboard/
│   │       │   └── page.tsx     # Metricas (MRR, churn, etc.)
│   │       ├── agents/
│   │       │   └── page.tsx     # CRUD registry agentes de IA
│   │       ├── education/
│   │       │   └── page.tsx     # CRUD aulas (Zoom), videos (Panda Video), biblioteca
│   │       ├── gamification/
│   │       │   └── page.tsx     # Config missoes, desafios, XP
│   │       └── users/
│   │           └── page.tsx     # Gestao de usuarios
│   ├── components/
│   │   ├── ui/                  # shadcn/ui components
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── dialog.tsx
│   │   │   ├── skeleton.tsx
│   │   │   ├── toast.tsx
│   │   │   └── ...
│   │   ├── layout/
│   │   │   ├── Header.tsx
│   │   │   ├── NavTabs.tsx
│   │   │   └── ErrorBoundary.tsx
│   │   ├── agent/
│   │   │   ├── AgentCard.tsx
│   │   │   ├── AgentPage.tsx
│   │   │   ├── AgentChat.tsx
│   │   │   └── AgentStatus.tsx
│   │   ├── dashboard/
│   │   │   ├── NarrativeSummary.tsx
│   │   │   ├── PerformanceDashboard.tsx
│   │   │   └── TradeRecommendation.tsx
│   │   ├── gamification/
│   │   │   ├── GamificationSidebar.tsx
│   │   │   ├── XpBar.tsx
│   │   │   ├── StreakTracker.tsx
│   │   │   ├── DailyMissions.tsx
│   │   │   ├── WeeklyChallenges.tsx
│   │   │   └── Leaderboard.tsx
│   │   ├── education/
│   │   │   ├── CapitalSchoolSection.tsx
│   │   │   ├── LiveClassCard.tsx
│   │   │   ├── VideoPlayer.tsx
│   │   │   ├── WeeklySchedule.tsx
│   │   │   └── MaterialLibrary.tsx
│   │   ├── operator/
│   │   │   └── OperatorPanel.tsx
│   │   └── admin/
│   │       ├── AdminPanel.tsx
│   │       ├── AgentRegistryCrud.tsx
│   │       ├── EducationCrud.tsx
│   │       └── MetricsDashboard.tsx
│   ├── hooks/
│   │   ├── use-auth.ts          # Firebase Auth state
│   │   ├── use-agent-data.ts
│   │   ├── use-websocket.ts
│   │   ├── use-gamification.ts  # Firestore real-time listener
│   │   ├── use-dashboard.ts     # Firestore real-time listener
│   │   └── use-education.ts
│   ├── lib/
│   │   ├── api-client.ts       # Fetch wrapper + snake<->camel + Firebase token
│   │   ├── firebase.ts         # Firebase JS SDK initialization
│   │   ├── websocket-client.ts  # Stream client opcional para agentes conversacionais
│   │   ├── utils.ts            # formatCurrency, formatDate, etc.
│   │   └── constants.ts
│   ├── stores/
│   │   ├── auth-store.ts       # Zustand: user, role
│   │   └── ui-store.ts         # Zustand: theme, sidebar, modais
│   └── types/
│       ├── api.ts              # ApiResponse<T>, PaginatedResponse<T>
│       ├── user.ts
│       ├── agent.ts
│       ├── education.ts
│       └── gamification.ts
├── __tests__/
│   ├── components/
│   │   ├── agent/
│   │   ├── dashboard/
│   │   └── gamification/
│   ├── hooks/
│   └── lib/
├── public/
│   └── assets/
└── Dockerfile
```

### Format Patterns

**API Response Wrapper (padrao obrigatorio):**

```json
// Sucesso
{
    "data": { ... },
    "meta": {
        "timestamp": "2026-03-05T10:30:00Z",
        "request_id": "uuid"
    }
}

// Sucesso com lista + paginacao
{
    "data": [ ... ],
    "meta": {
        "timestamp": "2026-03-05T10:30:00Z",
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
        "timestamp": "2026-03-05T10:30:00Z",
        "request_id": "uuid"
    }
}

// Erro de validacao
{
    "error": {
        "code": "VALIDATION_ERROR",
        "detail": "Invalid input",
        "fields": [
            {"field": "email", "message": "Invalid email format"}
        ]
    },
    "meta": {
        "timestamp": "2026-03-05T10:30:00Z",
        "request_id": "uuid"
    }
}
```

**HTTP Status Codes (padrao):**
- `200` — Sucesso (GET, PUT, PATCH)
- `201` — Criado (POST)
- `204` — Sem conteudo (DELETE)
- `400` — Erro de validacao
- `401` — Nao autenticado
- `403` — Nao autorizado (RBAC)
- `404` — Nao encontrado
- `409` — Conflito
- `422` — Erro de processamento
- `429` — Rate limit excedido
- `500` — Erro interno
- `503` — Servico indisponivel (agente fora)

**Data Formats:**
- Datas: ISO 8601 com timezone -> `2026-03-05T10:30:00Z`
- Moeda: Centavos (int) internamente, formatacao no frontend -> `3820` = R$ 38,20
- Percentuais: Decimal -> `0.73` = 73%
- IDs: Firestore auto-generated IDs para entidades, Firebase Auth UID para usuarios
- Booleans: `true`/`false` (nunca `1`/`0`)
- Nulls: Campos ausentes = nao incluir no JSON (nunca `"field": null` a menos que semantico)

### Communication Patterns

**Event System (interno — gamificacao):**
- Naming: `snake_case` com `{dominio}.{acao}` -> `education.video_watched`, `education.class_attended`, `gamification.xp_earned`, `agent.registry_explored`
- Payload padrao:
```json
{
    "event": "education.video_watched",
    "user_id": "firebase-uid",
    "timestamp": "2026-03-05T10:30:00Z",
    "data": { ... }
}
```
- Implementacao: Service layer sincrono no MVP (sem message broker). Servico de gamificacao chamado apos acoes relevantes

**Agent Execution Envelope (canonico):**
- Formato unificado para agentes conversacionais e action
```json
{
  "agent_id": "id",
  "interaction_mode": "conversation | action",
  "transport_mode": "request_response | stream",
  "session_id": "optional",
  "messages": [],
  "result": {
    "kind": "markdown | structured_json",
    "renderer_key": "optional",
    "data": {}
  },
  "error": {
    "code": "optional",
    "detail": "optional"
  }
}
```

**State Management (Zustand + Firebase):**
- Zustand: apenas client state (tema, sidebar, modais)
- TanStack Query: server state via API REST
- Firebase onSnapshot: real-time state (dashboard, gamificacao, perfil)
- Pattern: actions dentro do store, nunca mutacao direta

### Process Patterns

**Error Handling:**
- Backend: Custom exceptions (`AppException`, `NotFoundError`, `ForbiddenError`) -> middleware converte para wrapper padrao
- Frontend: Error boundaries por secao (dashboard, agents, education) — falha isolada
- Agentes indisponiveis: retorno `503` com fallback UI ("Agente temporariamente indisponivel")
- Panda Video indisponivel: fallback UI ("Videos temporariamente indisponiveis")
- Nunca expor stack traces ao usuario

**Loading States:**
- TanStack Query gerencia loading/error/success automaticamente
- Skeleton loading (shadcn `Skeleton`) para componentes
- Progress indicator para interacoes com agentes (latencia variavel)
- Nunca tela em branco — sempre skeleton ou spinner

**Retry Patterns:**
- Backend -> Agent Runtime: 3 retries com backoff exponencial (tenacity/httpx)
- Backend -> Panda Video API: 2 retries com backoff
- Backend -> SendGrid API: 3 retries com backoff (degradacao graciosa — falha nao bloqueia operacao principal)
- Frontend -> Backend: TanStack Query retry (3x, backoff)
- Pagar.me webhooks: Pagar.me faz retry proprio; backend idempotente via `webhook_events` collection

**Authentication Flow:**
- Firebase Auth persistence: `browserLocalPersistence` — sessao permanece entre recarregamentos e sessoes do browser
- Firebase ID token expirado -> SDK faz refresh automatico (~55min). Refresh token ~1 ano
- Login: credenciais → device check → codigo 2FA (SendGrid) → sessao criada
- Subscription cancelada (webhook Pagar.me charge.refunded ou expiracao) -> custom claim atualizado + refresh tokens revogados -> proximo request retorna `403` -> redirect `/renovacao`
- Device novo: registrado automaticamente se < 2 autorizados. Email aviso enviado. Se = 2: login bloqueado
- Codigo 2FA: 5 digitos, TTL 10min, max 3 tentativas, rate limit 5 codigos/hora
- Frontend: `onAuthStateChanged` listener mantem estado sincronizado

### Enforcement Guidelines

**Todos os agentes de IA DEVEM:**
1. Seguir naming conventions por camada (Python snake_case, TypeScript camelCase, Firestore snake_case)
2. Usar o wrapper padronizado em TODAS as respostas da API
3. Colocar testes na pasta `tests/` (backend) ou `__tests__/` (frontend), nunca co-located
4. Usar Pydantic para schemas de request/response, nunca dicts raw
5. Usar TanStack Query para server state via API, Firebase onSnapshot para real-time, Zustand apenas para client state
6. Implementar error boundaries por secao no frontend
7. Logar todas as acoes dos agentes na colecao `audit_logs` via `audit_service`
8. Verificar RBAC em todo endpoint via Firebase token + custom claims (dependency injection)
9. Frontend NUNCA escreve diretamente no Firestore — sempre via API REST
10. Usar Firebase Admin SDK no backend para todas as operacoes Firestore

**Anti-Patterns (PROIBIDOS):**
- `any` no TypeScript (usar types explicitos)
- Firestore queries sem indice (criar indices compostos necessarios)
- `console.log` em producao (usar logger estruturado)
- State global mutavel (usar Zustand ou TanStack Query)
- Retornar resposta sem wrapper na API
- Armazenar secrets em codigo ou .env commitado
- Frontend escrevendo diretamente no Firestore (sempre via backend API)
- Deletar ou atualizar documentos em `audit_logs`

## Project Structure & Boundaries

### Complete Project Directory Structure

```
ai-finance-app/
├── README.md
├── .gitignore
├── .github/
│   └── workflows/
│       ├── frontend-ci-cd.yml       # Build, test, deploy frontend (app)
│       ├── backend-ci-cd.yml        # Build, test, deploy backend
│       └── checkout-ci-cd.yml       # Build, test, deploy checkout frontend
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
│   │   ├── app/                     # (ver Structure Patterns acima)
│   │   ├── components/              # (ver Structure Patterns acima)
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── stores/
│   │   └── types/
│   ├── __tests__/
│   └── public/
│
├── checkout/                             # Checkout frontend (subdominio publico)
│   ├── package.json
│   ├── next.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── components.json
│   ├── .env.example
│   ├── Dockerfile
│   └── src/
│       ├── app/
│       │   ├── layout.tsx               # Root layout (theme, payment context)
│       │   ├── page.tsx                 # Vitrine de produtos
│       │   └── [slug]/
│       │       ├── cadastro/
│       │       │   └── page.tsx         # Formulario de registro
│       │       ├── pagamento/
│       │       │   └── page.tsx         # Pagar.me checkout transparente (Pix/credito/parcelado)
│       │       └── confirmacao/
│       │           └── page.tsx         # Confirmacao do pedido
│       ├── components/
│       │   ├── ui/                      # shadcn/ui components
│       │   ├── ProductCard.tsx
│       │   ├── CheckoutStepper.tsx
│       │   ├── RegistrationForm.tsx
│       │   ├── PaymentForm.tsx
│       │   ├── PixPayment.tsx
│       │   └── OrderConfirmation.tsx
│       ├── hooks/
│       │   ├── use-checkout.ts
│       │   └── use-payment.ts
│       ├── lib/
│       │   ├── api-client.ts
│       │   ├── pagarme.ts              # Pagar.me checkout transparente init
│       │   └── utils.ts
│       └── types/
│           ├── product.ts
│           ├── checkout.ts
│           └── order.ts
│
├── backend/
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .env.example
│   ├── .env                         # (gitignored)
│   ├── app/
│   │   ├── main.py
│   │   ├── api/                     # (ver Structure Patterns acima)
│   │   ├── services/
│   │   ├── core/
│   │   └── schemas/
│   └── tests/
│
├── firebase/
│   ├── firestore.rules              # Security rules
│   ├── firestore.indexes.json       # Composite indexes
│   └── storage.rules                # Firebase Storage rules
│
└── infra/
    ├── cloud-run/
    │   ├── frontend-service.yaml
    │   ├── backend-service.yaml
    │   └── checkout-service.yaml        # Cloud Run service para checkout
    └── scripts/
        ├── deploy-frontend.sh
        ├── deploy-backend.sh
        └── deploy-checkout.sh
```

### Architectural Boundaries

**API Boundaries:**

| Boundary | Responsabilidade | Acesso |
|----------|-----------------|--------|
| `/api/v1/checkout/` | Registro, pagamento, orders | Publico (checkout) + webhooks (signing secret) |
| `/api/v1/users/`, `/api/v1/dashboard/` | Trader endpoints | RBAC: trader |
| `/api/v1/agents/` | Registry e interacao com agentes | RBAC: trader |
| `/api/v1/education/` | Aulas, videos, materiais | RBAC: trader |
| `/api/v1/gamification/` | XP, missoes, ranking | RBAC: trader |
| `/api/v1/admin/` | CRUD, metricas, gestao, catalogo produtos | RBAC: admin |
| `/api/v1/support/` | Historico do trader | RBAC: suporte |
| `/api/v1/agents/{id}/stream` | Streaming opcional de agentes | RBAC: trader (token Firebase) |

**Service Boundaries (Backend):**
- `auth_service` -> Unica camada que fala com Firebase Auth Admin SDK (user creation, custom claims, token revocation). Coordena 2FA e device check no login
- `sendgrid_service` -> Unica camada que fala com SendGrid API (6 templates de email + WhatsApp messaging). Substitui ActiveCampaign
- `verification_code_service` -> Gera codigos 5 digitos, armazena no Firestore (TTL 10min), valida tentativas, dispara envio via sendgrid_service
- `device_service` -> Gerencia dispositivos autorizados por usuario. Fingerprinting, registro, revogacao, limite 2. CRUD em users/{userId}/devices
- `pagarme_service` -> Gateway ativo. Fala com Pagar.me Orders API (pedidos, webhooks, provisionamento/revogacao). Adapter pattern permite trocar para Stripe via config
- `stripe_service` -> CODIGO MORTO. Mantido para uso futuro. Fala com Stripe PaymentIntent API
- `product_service` -> CRUD de catalogo de produtos (Firestore collection `products`)
- `agent_service` -> Unica camada que executa agentes via providers internos e normaliza respostas
- `cloud_run_agent_provider` -> Implementacao inicial para runtimes expostos em Cloud Run
- `education_service` -> Unica camada que fala com Panda Video API
- `file_service` -> Unica camada que fala com Firebase Storage
- `audit_service` -> Chamado por todos os services que precisam logar (injecao de dependencia)
- `gamification_service` -> Chamado por education_service, user_service apos eventos relevantes

**Data Boundaries:**
- Backend escreve no Firestore via Admin SDK (bypassa security rules)
- Frontend le do Firestore via JS SDK (security rules aplicadas)
- Frontend NUNCA escreve no Firestore diretamente — sempre via API REST -> backend
- Cada service acessa apenas suas proprias colecoes Firestore
- Firebase Storage: file_service exclusivo (upload, download, signed URLs)

### Requirements to Structure Mapping

| FR Category | Backend Router | Backend Service | Frontend Route | Frontend Components |
|-------------|---------------|-----------------|----------------|-------------------|
| FR1-FR6 Onboarding/Auth | `users_router`, `checkout_router` | `auth_service`, `pagarme_service` | `/login`, `/onboarding/*`, `checkout/*` | Login, Terms, Assessment, Checkout |
| FR80-FR87 Checkout/Billing | `checkout_router`, `admin_router` | `pagarme_service`, `product_service` | `checkout.theopencapital.com.br/*` | ProductCard, RegistrationForm, PaymentForm, OrderConfirmation |
| FR88-FR92 Seguranca (2FA/Devices) | `users_router` | `auth_service`, `verification_code_service`, `device_service`, `sendgrid_service` | `/login`, `/profile#devices` | VerificationCodeInput, DeviceList, DeviceLimitModal |
| FR93-FR94 Subscription Gate | `middleware`, `deps.py` | `auth_service` | `/renovacao` | RenewalPage |
| FR95 Emails Transacionais | — | `sendgrid_service` | — | — (backend only) |
| FR7-FR11 Registry Agentes | `agents_router` | `agent_service`, `audit_service` | `/agents`, `/agents/[id]` | AgentCard, AgentWorkspace, ConversationalAgentView, ActionAgentView |
| FR20-FR24 Dashboard | `dashboard_router` | `dashboard_service` | `/dashboard` | PerformanceDashboard, NarrativeSummary |
| FR25-FR31 Educacao | `education_router` | `education_service`, `file_service` | `/education/*` | CapitalSchoolSection, VideoPlayer, LiveClassCard |
| FR32-FR38 Gamificacao | `gamification_router` | `gamification_service` | Sidebar (todas) | GamificationSidebar, XpBar, Missions |
| FR43-FR46, FR85 Admin | `admin_router` | Todos os services, `product_service` | `/admin/*` | AdminPanel, AgentRegistryCrud, EducationCrud, ProductsCrud |
| FR47-FR49 Suporte | `support_router` | `user_service` | `/support` | Chat widget (terceiro) |
| FR50-FR54 RBAC/LGPD | `deps.py`, `middleware.py` | `auth_service`, `core/security` | Middleware Next.js | — |

### Integration Points

**Internal Communication:**
```
Frontend -> Backend: REST API (TanStack Query) + streaming sob demanda (agentes conversacionais)
Frontend -> Firestore: Real-time listeners (Firebase JS SDK) para dashboard e gamificacao
Backend -> Firestore: CRUD via Firebase Admin SDK
Backend -> Firebase Auth: User management via Admin SDK
Backend -> Agent Runtime: HTTP/stream via provider interno (agent_service.py)
Backend -> Panda Video: REST API (education_service.py)
Backend -> Firebase Storage: File upload/download (file_service.py)
Backend -> SendGrid: Emails transacionais + WhatsApp (sendgrid_service.py)
```

**External Integrations:**
```
Pagar.me -> Backend: Webhooks POST /api/v1/webhooks/pagarme (order.paid, order.canceled, charge.refunded)
Checkout Frontend -> Backend: REST API para registro, create-order, orders (formulario proprio, checkout transparente Pagar.me)
Panda Video -> Backend: REST API para listagem e gestao de videos gravados
Zoom -> Frontend: Link/embed de sala ao vivo (admin cadastra link)
Chat suporte -> Frontend: Widget JS embed (support)
SendGrid -> Usuario: Emails transacionais (6 templates) + WhatsApp (fallback codigo login)
```

**Data Flow:**
```
Visitante -> checkout frontend -> registro + pagamento -> Pagar.me Order -> webhook order.paid -> pagarme_service -> Firebase Auth user + claims -> email boas-vindas (SendGrid) + email confirmacao pagamento (SendGrid)
Trader -> login (email+senha) -> backend verifica subscription + device -> gera codigo 2FA -> SendGrid envia email -> trader digita codigo -> sessao criada (persistence LOCAL)
Trader sem subscription ativa -> middleware redirect /renovacao -> checkout -> pagamento -> webhook -> claims atualizados -> acesso restaurado
Trader -> tela de agente -> backend facade -> provider do runtime -> envelope canonico -> audit_logs -> dashboard
Acao do trader -> gamification_service -> XP + missoes + ranking -> Firestore -> real-time update
Admin -> CRUD agentes/educacao/produtos -> Firestore -> reflete para traders e checkout
Admin -> Panda Video API -> gestao de videos -> education_videos collection
Pagar.me webhook charge.refunded -> pagarme_service -> claims cancelled -> refresh tokens revogados -> acesso revogado
Novo device detectado -> device_service registra -> SendGrid envia email aviso
```

### Development Workflow

**DEV Environment:**
```bash
# Frontend (porta 3000)
cd frontend && npm run dev

# Backend (porta 8000)
cd backend && uvicorn app.main:app --reload

# Firebase Emulators (Auth + Firestore + Storage)
firebase emulators:start
```

**Build & Deploy (GitHub Actions):**
```
Push to main -> GitHub Actions ->
  ├── frontend-ci-cd.yml -> Build Next.js -> Docker -> Cloud Run (frontend app)
  ├── backend-ci-cd.yml -> Lint + Test -> Docker -> Cloud Run (backend)
  └── checkout-ci-cd.yml -> Build Next.js -> Docker -> Cloud Run (checkout, subdominio)

Firebase rules: Deploy via firebase deploy --only firestore:rules,storage
```

## Architecture Validation Results

### Coherence Validation

**Decision Compatibility:** Todas as tecnologias escolhidas sao compativeis. Next.js 16 (React 19) + TanStack Query 5 + Zustand 5 + Firebase JS SDK no frontend. FastAPI 0.135+ + Firebase Admin SDK + httpx/tenacity no backend. Firebase (Auth + Firestore + Storage) como plataforma unificada de dados. GCP (Cloud Run + Firebase) como infra. Sem conflitos de versao ou runtime.

**Pattern Consistency:** Padroes de naming seguem convencoes idiomaticas de cada linguagem (snake_case Python, camelCase TypeScript, snake_case Firestore) com interceptor automatico na fronteira. Wrapper de API padronizado, testes separados, RBAC via Firebase custom claims — tudo alinhado com as decisoes tecnologicas.

**Structure Alignment:** Monorepo com 3 workspaces independentes (frontend, backend, checkout) + pasta firebase para rules. Deploy independente via Cloud Run (3 servicos). Estrutura de diretorios mapeia com as categorias de FR. Boundaries claros entre services impedem acoplamento.

### Requirements Coverage Validation

**Functional Requirements Coverage:** 70 FRs mapeados para routers, services e componentes especificos (incluindo FR80-FR87 Checkout & Billing, FR88-FR95 Seguranca/Sessao/SendGrid). Cada FR tem localizacao exata na estrutura do projeto. FRs 12-19 (Phase 2) tem infraestrutura preparada mas nao implementados.

**Non-Functional Requirements Coverage:** Todos os NFRs enderecados: performance (SSR, Firestore cache, async), seguranca (TLS 1.3, Firebase Auth, custom claims, RBAC), escalabilidade (Cloud Run auto-scaling, Firestore auto-scaling), confiabilidade (Firebase managed, degradacao graciosa), compliance (LGPD endpoints, audit logs), acessibilidade (shadcn/ui WCAG 2.1 A).

### Implementation Readiness Validation

**Decision Completeness:** Todas as decisoes criticas documentadas. Stack completa especificada. Nenhuma decisao ambigua ou incompleta. Firebase elimina necessidade de gerenciar banco, auth e storage separadamente.

**Structure Completeness:** Arvore de diretorios completa. Cada arquivo tem comentario indicando sua responsabilidade. Mapeamento FR -> arquivo e explicito.

**Pattern Completeness:** 20 areas de conflito potencial identificadas e resolvidas. Exemplos concretos para API wrapper, naming, envelopes de execucao e state management. Anti-patterns documentados. Guidelines de enforcement claras.

### Gap Analysis Results

| # | Gap | Prioridade | Resolucao |
|---|-----|-----------|-----------|
| 1 | Firestore backup strategy | Importante | Firebase automatic daily backups + point-in-time recovery (Blaze plan) |
| 2 | Health checks | Importante | `/api/v1/health` endpoint -> Cloud Run probes |
| 3 | Logging estruturado | Nice-to-have | structlog JSON -> Cloud Logging |
| 4 | CORS policy | Importante | FastAPI CORSMiddleware, origins = frontend URL |
| 5 | Firebase Emulators setup | Importante | Emulators para dev local (Auth + Firestore + Storage) |
| 6 | Firestore composite indexes | Importante | Definir em firestore.indexes.json para queries compostas |
| 7 | Panda Video API rate limits | Nice-to-have | Caching de listagem de videos no backend |

Nenhum gap critico. Gaps importantes sao detalhes de implementacao resolviveis na primeira story.

### Architecture Completeness Checklist

**Requirements Analysis**
- [x] Project context thoroughly analyzed (54 FRs, 5 jornadas, 4 roles)
- [x] Scale and complexity assessed (Alta, Full-stack, 10K users)
- [x] Technical constraints identified (Pagar.me, SendGrid, runtimes externos de agentes, Panda Video, Zoom, Pluggy)
- [x] Cross-cutting concerns mapped (6 concerns: auditoria, RBAC, LGPD, gamificacao, degradacao, real-time)

**Architectural Decisions**
- [x] Critical decisions documented (Firebase Auth + Firestore, FastAPI, Next.js 16, Cloud Run)
- [x] Technology stack fully specified (frontend, backend, Firebase, infra)
- [x] Integration patterns defined (REST, streaming opcional, Firebase SDK, Pagar.me API, SendGrid API, Panda Video API, Zoom, webhooks)
- [x] Performance considerations addressed (Firestore cache, async, SSR, auto-scaling)

**Implementation Patterns**
- [x] Naming conventions established (Firestore, API, Python, TypeScript)
- [x] Structure patterns defined (backend, frontend)
- [x] Communication patterns specified (events, execution envelope, state management)
- [x] Process patterns documented (error handling, loading, retry, auth flow)

**Project Structure**
- [x] Complete directory structure defined
- [x] Component boundaries established (API, service, data boundaries)
- [x] Integration points mapped (9 internal, 6 external — incluindo Pagar.me e SendGrid)
- [x] Requirements to structure mapping complete (70 FRs -> routers, services, components)

### Architecture Readiness Assessment

**Overall Status:** READY FOR IMPLEMENTATION

**Confidence Level:** Alta — baseada em stack madura (Firebase + FastAPI + Next.js), padroes claros e cobertura completa de requisitos.

**Key Strengths:**
- Firebase elimina complexidade de gerenciar banco, auth, storage e migrations separadamente
- Stack 100% GCP/Firebase — integracao nativa, sem gerenciamento multi-cloud
- 3 workspaces (frontend app + checkout + backend) — checkout isolado com deploy independente para uptime e release cycle proprio
- Panda Video API + Zoom substituem solucao generica de iFrame — integracoes explicitas e controlaveis
- Backend Python possibilita facade de runtime, observabilidade centralizada e normalizacao de contratos
- Padroes detalhados com exemplos concretos previnem inconsistencia entre agentes de IA
- Mapeamento explicito FR -> arquivo facilita implementacao por stories
- Frontend le Firestore em real-time (onSnapshot) sem polling

**Simplificacoes vs arquitetura anterior:**
- Removido: PostgreSQL, SQLModel, Alembic, Redis/Memorystore, JWT manual, refresh tokens
- Adicionado: Firebase Auth, Firestore, Firebase Storage, Firebase Security Rules, Panda Video API
- Expandido: 2 -> 3 workspaces (checkout como modulo independente em subdominio)
- Removido: Hotmart (billing externo) — substituido por Pagar.me (checkout proprio). Stripe mantido como codigo morto

**Areas for Future Enhancement:**
- Message broker (Pub/Sub) para eventos — MVP usa service layer sincrono
- Redis/Memorystore para caching — se Firestore nao atender latencia em escala
- APM e distributed tracing — quando escala justificar
- Cloud Functions para processamento assincrono (ex: recalculo de leaderboard)

### Implementation Handoff

**AI Agent Guidelines:**
- Seguir todas as decisoes arquiteturais exatamente como documentadas
- Usar padroes de implementacao consistentemente em todos os componentes
- Respeitar estrutura do projeto e boundaries
- Frontend NUNCA escreve no Firestore diretamente — sempre via API REST
- Consultar este documento para qualquer duvida arquitetural

**First Implementation Priority:**
1. Firebase setup (projeto, Auth, Firestore, Storage, Security Rules, Emulators)
2. Backend FastAPI (Firebase Admin SDK init, auth middleware, health check)
3. Frontend Next.js (setup, shadcn, Firebase JS SDK, auth flow)
4. CRUD de Produtos no admin (catalogo no Firestore)
5. Checkout frontend (Next.js SSR, subdominio, Pagar.me checkout transparente)
6. Pagar.me integration (Orders API, webhooks, provisionamento de usuarios). Adapter pattern com Stripe como fallback
7. CI/CD GitHub Actions (frontend + backend + checkout -> Cloud Run)
