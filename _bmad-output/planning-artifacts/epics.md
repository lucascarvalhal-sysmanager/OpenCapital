---
stepsCompleted: [step-01-validate-prerequisites, step-02-design-epics, step-03-create-stories, step-04-final-validation]
status: complete
completedAt: '2026-03-11'
inputDocuments: [prd.md, architecture.md]
editHistory:
  - date: '2026-03-27'
    changes: 'Migracao Stripe → Pagar.me como gateway ativo. Stories 14.3 e 14.5 atualizadas (Orders API, webhooks order.paid/order.canceled/charge.refunded). FR83/FR84 atualizados. NFR13 atualizado. Stripe mantido como codigo morto. Adapter pattern via config'
  - date: '2026-03-26'
    changes: 'Seguranca e Sessao: Stories 1.10-1.14 adicionadas (SendGrid, 2FA, Device Mgmt, Gate Assinatura, Sessao Longa). FR88-FR95 no Requirements Inventory e Coverage Map. FR63/FR64 atualizados (AC→SendGrid). Story 14.5 ajustada (email confirmacao). Additional Requirements atualizado. Cobertura 79/79 FRs'
  - date: '2026-03-24'
    changes: 'Migracao Hotmart → Stripe. Story 1.4 deprecated, Story 1.8 trigger atualizado. Epic 14 (Checkout & Billing) com 6 stories. Story 7.4 (CRUD Produtos). FR80-FR87 adicionados. NFR13 atualizado. FR Coverage Map atualizado (70/70). Todas as referencias Hotmart substituidas'
  - date: '2026-03-11'
    changes: 'Adicionado Epic 9: Klarifeed — Noticias Financeiras por IA. FR55-FR61 no Requirements Inventory, FR Coverage Map atualizado (49/49), 6 stories (9.1-9.6) cobrindo backend (API, like, correlacao) e frontend (feed, artigo, dashboard)'
---

# ai-finance-app - Epic Breakdown

## Overview

Este documento fornece o breakdown completo de epicos e historias para o ai-finance-app, decompondo os requisitos do PRD e Architecture em historias implementaveis. Stack Firebase (Auth + Firestore + Storage), monorepo 3 workspaces (Next.js 16 app + Next.js 16 checkout + FastAPI), deploy Cloud Run. Billing via Pagar.me (gateway ativo) em checkout proprio em subdominio dedicado. Stripe mantido como codigo morto.

## Requirements Inventory

### Functional Requirements

**Onboarding & Autenticacao:**
FR1: Conta criada durante o fluxo de checkout proprio (registro + pagamento via Pagar.me)
FR2: Acesso com credenciais recebidas por email
FR3: Acesso revogado via webhook Pagar.me charge.refunded ou acao administrativa. Expiracao automatica por subscription_expires_at
FR4: Aceite obrigatorio de termos de uso e disclaimer de risco antes do primeiro acesso
FR5: Assessment inicial classifica nivel (iniciante/intermediario/avancado)
FR6: Ambiente configurado automaticamente baseado no assessment
FR63: Email de boas-vindas via SendGrid com credenciais apos confirmacao de pagamento Pagar.me (webhook order.paid)
FR64: Reset de senha via flow custom com email via SendGrid

**Registry e Infraestrutura de Agentes de IA:**
FR7: Plataforma exibe catalogo de agentes suportados pelo produto, com status, descricao e acesso a paginas dedicadas
FR8: Admin cadastra e atualiza chave/valor dos endpoints dos agentes suportados
FR9: Backend orquestra fluxos especificos por agente usando o endpoint configurado no cadastro chave/valor
FR10: Logs de todas as recomendacoes com timestamp, input data, decisao, justificativa e resultado
FR11: Feedback do trader sobre qualidade das recomendacoes (infraestrutura pronta)

**Dashboard & Performance:**
FR20: Dashboard com comparativo de carteira vs CDI
FR21: Taxa de acertividade das recomendacoes dos agentes (dados disponiveis quando agentes operarem)
FR22: Historico de operacoes e resultados
FR23: Evolucao de nivel/rank do trader com barra de progressao e XP
FR24: Paginas especificas por agente exibem feedback em tempo real quando o fluxo exigir

**Educacao Integrada:**
FR25: Trader acessa aulas ao vivo via Zoom (link/embed) durante horario programado
FR26: Trader acessa videos gravados via Panda Video, organizados por assuntos e categorias
FR27: Trader visualiza grade da semana com todas as aulas ao vivo programadas
FR28: Trader acessa biblioteca de materiais (PDFs, planilhas Excel) para download
FR29: Admin configura conteudo educacional por nivel do trader
FR30: Admin cadastra, edita e remove aulas ao vivo (Zoom) e gerencia videos gravados (Panda Video API)
FR31: Admin faz upload e gerencia materiais da biblioteca (PDFs, planilhas)

**Gamificacao:**
FR32: Trader acumula XP ao completar acoes na plataforma
FR33: Trader progride em ranks baseado em XP acumulado
FR34: Trader mantem streak de dias consecutivos de acesso com indicador visual
FR35: Trader recebe missoes diarias com recompensas de XP
FR36: Trader recebe desafios semanais com recompensas maiores de XP
FR37: Trader visualiza ranking semanal (leaderboard) com posicao entre os Top 50
FR38: Admin configura missoes diarias, desafios semanais e regras de XP

**~~Input de Dados Operacionais~~ (CANCELADO — substituido por Pluggy Open Finance):**
~~FR39-FR42: Cancelados — substituidos por FR65-FR70~~

**Pluggy Open Finance — Conexao de Investimentos:**
FR65: Trader conecta contas de investimento via Pluggy Connect Widget
FR66: Trader pode conectar multiplas instituicoes financeiras
FR67: Dados de investimentos (posicoes, saldos, transacoes) sincronizados e exibidos no dashboard
FR68: Sync diario automatico via Cloud Run scheduler
FR69: Trader pode solicitar sync manual sob demanda
FR70: Dados de investimentos disponiveis para agentes e correlacao Klarifeed

**Painel Administrativo:**
FR43: Admin gerencia catalogo de cursos e produtos
FR44: Dashboard de metricas (MRR, churn, assinantes, engajamento, DAU/MAU)
FR45: Alertas quando metricas atingem limites criticos
FR46: Visualizacao e gestao de usuarios

**Suporte & Acesso:**
FR47: Chat de suporte embeddado
FR48: Suporte acessa historico de operacoes e recomendacoes do trader
FR49: Status de atualizacao de dados visivel ao trader
FR50: RBAC com 4 roles (trader, operador, admin, suporte) via Firebase Auth custom claims
FR51: Consentimento explicito para coleta de dados (LGPD)
FR52: Direito de exclusao de dados pessoais (LGPD)
FR53: Portabilidade de dados (LGPD)
FR54: Criptografia de dados financeiros em transito e em repouso

**Klarifeed — Noticias Financeiras por IA:**
FR55: Klarifeed exibe artigos financeiros gerados por IA com referencias sempre visiveis
FR56: Pagina de artigo individual via `/news/:macrotheme/:year/:month/:day/:slugname`
FR57: Dashboard exibe secao Klarifeed com 1 noticia de capa + 3 chamadas correlacionadas a carteira
FR58: Pagina dedicada Klarifeed com editorial do dia e paginacao
FR59: Trader pode dar like em noticias como validacao de qualidade
FR60: Logica de correlacao carteira-noticia via macrotheme/theme dos ativos do usuario
FR61: Klarifeed: artigos publicos para leitura. Agente conversacional exclusivo para assinantes (modal cadastro para visitantes)
FR62: Agente conversacional inline na pagina do artigo (estilo Perplexity) com state do usuario + noticia
FR77: Paginas de artigo Klarifeed otimizadas para SEO: SSR/SSG, meta tags dinamicas, structured data schema.org NewsArticle
FR78: Sitemap XML dinamico com artigos publicados do Klarifeed
FR79: Compartilhamento de artigos via link, WhatsApp, X (Twitter) e LinkedIn

**Pagina Institucional (Publica):**
FR71: Pagina institucional publica na raiz (`/`) com foco em credibilidade. Inspirada no Investing.com
FR72: Integracao com noticias Klarifeed como vitrine de conteudo
FR73: Secoes informacionais, mercados, diferenciais e CTA checkout proprio

**FAQ (Publico):**
FR74: FAQ publico em `/faq` com categorias navegaveis e URLs individuais (`/faq/:slug`)
FR75: Conteudo em arquivos Markdown versionados no repositorio
FR76: 9 categorias: Cancelamento e Reembolso, Pagamento e Cobranca, Meu Plano, Primeiros Passos, Programa de Indicacao, Quem Somos, Area do Assinante, Dados e Seguranca, Privacidade e LGPD

**Checkout & Billing (Modulo Independente):**
FR80: Vitrine publica de produtos em subdominio dedicado (checkout.theopencapital.com.br)
FR81: Fluxo de checkout em 3 etapas (cadastro, pagamento, confirmacao)
FR82: Registro de usuario com dados pessoais e endereco
FR83: Pagamento via Pagar.me: Pix (a vista), credito a vista com desconto, parcelado ate 12x. Adapter pattern permite trocar provider via config
FR84: Webhooks Pagar.me: order.paid, order.canceled, charge.refunded com idempotencia e validacao HMAC-SHA256
FR85: Catalogo de produtos com CRUD administrativo
FR86: Checkout busca dados dinamicamente do catalogo
FR87: Order tracking (pending/paid/failed/refunded)

**Seguranca e Sessao:**
FR88: Login requer codigo de verificacao de 5 digitos enviado por email (SendGrid). Codigo expira em 10 minutos. Max 3 tentativas
FR89: Fallback de codigo de verificacao via WhatsApp (SendGrid Messaging API)
FR90: Maximo 2 dispositivos autorizados por conta. Dispositivos excedentes bloqueados no login
FR91: Email de aviso ao usuario quando novo dispositivo registrado na conta
FR92: Sessao permanece ativa pelo maximo tempo possivel (Firebase Auth persistence LOCAL, refresh token ~1 ano)
FR93: Usuario sem assinatura ativa redirecionado para pagina de renovacao. Plataforma inacessivel sem subscription ativa
FR94: Pagina de renovacao de assinatura com produto(s) e CTA para checkout proprio

**Emails Transacionais (SendGrid):**
FR95: Emails transacionais via SendGrid com dynamic templates: boas-vindas, reset senha, confirmacao pagamento, codigo login, aviso dispositivo

Nota: FR12-FR19 sao Phase 2 (requerem agentes operacionais) e NAO estao incluidos neste breakdown.

### NonFunctional Requirements

NFR1: First Contentful Paint < 2s
NFR2: Time to Interactive < 4s
NFR3: Carregamento dashboard < 3s
NFR4: Streaming latencia < 500ms quando aplicavel
NFR5: API responses (CRUD, auth) < 1s
NFR6: Lighthouse score > 70
NFR7: Paginas de agentes com indicador de progresso obrigatorio (latencia variavel)
NFR8: TLS 1.3 em transito, AES-256 em repouso para dados financeiros
NFR9: Firebase Auth com tokens gerenciados e custom claims para RBAC
NFR10: RBAC 4 roles com permissoes estritamente segregadas
NFR11: Logs imutaveis de recomendacoes dos agentes e acoes administrativas
NFR12: LGPD — consentimento, exclusao, portabilidade, politica de retencao
NFR13: Webhooks Pagar.me — validacao de assinatura HMAC-SHA256
NFR14: Rate limiting, CSRF, XSS prevention, validacao de input
NFR15: Isolamento — dados financeiros individuais nunca expostos a outros usuarios
NFR16: Capacidade inicial 10.000 usuarios simultaneos
NFR17: Arquitetura suporta 10x sem redesign
NFR18: Firestore com design de colecoes otimizado para crescimento
NFR19: Uptime 99.9%
NFR20: Zero data loss — replicacao e backup obrigatorios
NFR21: Failover automatico, health checks
NFR22: Degradacao graciosa — agente indisponivel nao afeta os demais
NFR23: WCAG 2.1 nivel A
NFR24: Desktop experiencia primaria, tablet funcional, mobile desejavel

### Additional Requirements

**Da Architecture:**
- Starter template: Monorepo 3 workspaces (Next.js 16 app + Next.js 16 checkout + FastAPI + Firebase Admin SDK)
- Firebase setup: Auth + Firestore + Storage + Security Rules + Emulators
- CI/CD: GitHub Actions -> Cloud Run (3 servicos: frontend + backend + checkout)
- Pagar.me: Orders API, checkout transparente (formulario proprio), webhook HMAC-SHA256. Adapter pattern com Stripe como fallback (codigo morto)
- SendGrid: API v3, Dynamic Templates (6 tipos), WhatsApp Messaging API (fallback 2FA)
- Sessao longa: Firebase Auth browserLocalPersistence, refresh token ~1 ano
- 2FA: codigo 5 digitos, TTL 10min, max 3 tentativas, rate limit 5/hora
- Device management: fingerprint (User-Agent + device_id cookie), max 2 por conta
- Subscription gate: defense in depth (frontend middleware + backend validation)
- Ambientes: DEV + PROD (projetos Firebase separados)
- Health check endpoint: /api/v1/health
- CORS policy: FastAPI CORSMiddleware
- Firestore composite indexes (firestore.indexes.json)
- Logging estruturado (structlog JSON -> Cloud Logging)
- Secrets via Google Secret Manager
- Firebase Storage para PDFs e planilhas
- Interceptor snake_case <-> camelCase no frontend
- Error boundaries por secao no frontend
- API response wrapper padronizado em todas as respostas
- Pydantic v2 para schemas de request/response
- TanStack Query para server state, Firebase onSnapshot para real-time, Zustand para client state
- Backend NUNCA bypassa: audit_service para logs, RBAC em todo endpoint
- Frontend NUNCA escreve diretamente no Firestore — sempre via API REST

### FR Coverage Map

| FR | Epic | Descricao |
|----|------|-----------|
| FR1 | Epic 14 | Conta via checkout Pagar.me |
| FR2 | Epic 1 | Acesso com credenciais |
| FR3 | Epic 14 | Revogacao via webhook Pagar.me ou admin |
| FR4 | Epic 1 | Aceite termos obrigatorio |
| FR5 | Epic 1 | Assessment de nivel |
| FR6 | Epic 1 | Ambiente baseado no assessment |
| FR7 | Epic 5 | Catalogo de agentes suportados |
| FR8 | Epic 5 | Admin chave/valor de endpoints |
| FR9 | Epic 5 | Flows de agentes no backend |
| FR10 | Epic 5 | Audit logs recomendacoes |
| FR11 | Epic 5 | Feedback trader |
| FR20 | Epic 2 | Dashboard vs CDI |
| FR21 | Epic 2 | Acertividade agentes |
| FR22 | Epic 2 | Historico operacoes |
| FR23 | Epic 4 | Evolucao rank/XP |
| FR24 | Epic 5 | Feedback por pagina especifica de agente |
| FR25 | Epic 3 | Aulas ao vivo Zoom |
| FR26 | Epic 3 | Videos Panda Video |
| FR27 | Epic 3 | Grade da semana |
| FR28 | Epic 3 | Biblioteca materiais |
| FR29 | Epic 3 | Config conteudo por nivel |
| FR30 | Epic 3 | Admin CRUD educacao |
| FR31 | Epic 3 | Admin biblioteca |
| FR32 | Epic 4 | XP por acoes |
| FR33 | Epic 4 | Ranks |
| FR34 | Epic 4 | Streaks |
| FR35 | Epic 4 | Missoes diarias |
| FR36 | Epic 4 | Desafios semanais |
| FR37 | Epic 4 | Leaderboard |
| FR38 | Epic 4 | Admin config gamificacao |
| ~~FR39~~ | ~~Epic 6~~ | ~~Input Nelogica~~ → Cancelado, substituido por FR65 |
| ~~FR40~~ | ~~Epic 6~~ | ~~Validacao dados~~ → Cancelado, substituido por FR66 |
| ~~FR41~~ | ~~Epic 6~~ | ~~Integracao dashboards~~ → Cancelado, substituido por FR67 |
| ~~FR42~~ | ~~Epic 6~~ | ~~Dados para agentes~~ → Cancelado, substituido por FR70 |
| FR43 | Epic 7 | Catalogo cursos |
| FR44 | Epic 7 | Metricas negocio |
| FR45 | Epic 7 | Alertas criticos |
| FR46 | Epic 7 | Gestao usuarios |
| FR47 | Epic 8 | Chat suporte |
| FR48 | Epic 8 | Historico trader |
| FR49 | Epic 2 | Status atualizacao |
| FR50 | Epic 1 | RBAC 4 roles |
| FR51 | Epic 8 | Consentimento LGPD |
| FR52 | Epic 8 | Exclusao dados |
| FR53 | Epic 8 | Portabilidade dados |
| FR54 | Epic 1 | Criptografia |
| FR55 | Epic 9 | Klarifeed — artigos com referencias |
| FR56 | Epic 9 | Pagina de artigo individual |
| FR57 | Epic 9 | Klarifeed no dashboard (capa + chamadas) |
| FR58 | Epic 9 | Pagina dedicada Klarifeed |
| FR59 | Epic 9 | Like em noticias |
| FR60 | Epic 9 | Correlacao carteira-noticia |
| FR61 | Epic 9 | Klarifeed autenticado (fase 1) |
| FR62 | Epic 9 | Agente conversacional inline no artigo |
| FR63 | Epic 1 | Email boas-vindas via SendGrid |
| FR64 | Epic 1 | Reset de senha custom via SendGrid |
| FR65 | Epic 10 | Conexao via Pluggy Connect Widget |
| FR66 | Epic 10 | Multiplas instituicoes |
| FR67 | Epic 10 | Dados investimentos no dashboard |
| FR68 | Epic 10 | Sync diario Cloud Run scheduler |
| FR69 | Epic 10 | Sync manual sob demanda |
| FR70 | Epic 10 | Dados para agentes e correlacao Klarifeed |
| FR71 | Epic 11 | Pagina institucional publica |
| FR72 | Epic 11 | Integracao Klarifeed na institucional |
| FR73 | Epic 11 | Secoes informacionais e CTA checkout proprio |
| FR74 | Epic 12 | FAQ publico com URLs por categoria |
| FR75 | Epic 12 | Conteudo FAQ em Markdown versionado |
| FR76 | Epic 12 | 9 categorias de FAQ |
| FR77 | Epic 9 | SEO artigos Klarifeed (SSR/SSG, meta tags, structured data) |
| FR78 | Epic 9 | Sitemap XML dinamico Klarifeed |
| FR79 | Epic 9 | Compartilhamento artigos (link, WhatsApp, X, LinkedIn) |
| FR80 | Epic 14 | Vitrine publica de produtos |
| FR81 | Epic 14 | Fluxo checkout 3 etapas |
| FR82 | Epic 14 | Registro usuario no checkout |
| FR83 | Epic 14 | Pagamento Pagar.me (Pix + credito + parcelado) |
| FR84 | Epic 14 | Webhooks Pagar.me lifecycle |
| FR85 | Epic 7/14 | Catalogo produtos CRUD admin |
| FR86 | Epic 14 | Checkout dinamico por catalogo |
| FR87 | Epic 14 | Order tracking |

| FR88 | Epic 1 | 2FA codigo login por email (SendGrid) |
| FR89 | Epic 1 | Fallback WhatsApp (SendGrid) |
| FR90 | Epic 1 | Limite 2 dispositivos |
| FR91 | Epic 1 | Aviso novo dispositivo (email) |
| FR92 | Epic 1 | Sessao longa (persistence LOCAL) |
| FR93 | Epic 1 | Gate assinatura ativa |
| FR94 | Epic 1 | Pagina renovacao |
| FR95 | Epic 1 | SendGrid 6 emails transacionais |

Cobertura: 79/79 FRs mapeados (FR39-FR42 cancelados, substituidos por FR65-FR70. FR80-FR87 Checkout & Billing. FR88-FR95 Seguranca/Sessao/SendGrid).

## Epic List

### Epic 1: Fundacao, Autenticacao & Onboarding
Usuarios acessam a plataforma com Firebase Auth, aceitam termos de uso, completam o assessment de nivel e tem acesso baseado em role (RBAC). Provisionamento via checkout proprio Pagar.me (Epic 14). Emails transacionais via SendGrid (6 templates). 2FA no login com codigo 5 digitos. Device management (max 2). Sessao longa. Gate de assinatura ativa.
**FRs cobertos:** FR2, FR4, FR5, FR6, FR50, FR54, FR64, FR88, FR89, FR90, FR91, FR92, FR93, FR94, FR95

### Epic 2: Dashboard do Trader & Performance
Traders podem visualizar o desempenho da carteira com comparativo vs CDI, historico de operacoes e status de atualizacao de dados.
**FRs cobertos:** FR20, FR21, FR22, FR49

### Epic 3: Educacao Integrada
Traders podem assistir aulas ao vivo via Zoom, videos gravados via Panda Video, visualizar a grade semanal e fazer download de materiais. Admins gerenciam todo o conteudo educacional.
**FRs cobertos:** FR25, FR26, FR27, FR28, FR29, FR30, FR31

### Epic 4: Gamificacao
Traders acumulam XP, progridem em ranks, mantem streaks, completam missoes diarias e desafios semanais, e competem no leaderboard semanal.
**FRs cobertos:** FR23, FR32, FR33, FR34, FR35, FR36, FR37, FR38

### Epic 5: Paginas de Agentes & Orquestracao de Flows
Traders acessam paginas dedicadas por agente. Admins configuram apenas chave/valor dos endpoints dos agentes suportados. Backend executa flows especificos por agente, usando o endpoint configurado como uma etapa do processo. Auditoria, feedback e observabilidade permanecem consistentes.
**FRs cobertos:** FR7, FR8, FR9, FR10, FR11, FR24

### ~~Epic 6: Input de Dados Operacionais~~ (CANCELADO)
~~Operador insere resultados das operacoes do bot Nelogica via formulario dedicado com validacao.~~ Substituido por Epic 10 (Pluggy Open Finance).
**FRs cobertos:** ~~FR39, FR40, FR41, FR42~~ → Cancelados

### Epic 7: Painel Administrativo & Metricas
Admins gerenciam catalogo de cursos/produtos, visualizam metricas de negocio, recebem alertas criticos e gerenciam usuarios.
**FRs cobertos:** FR43, FR44, FR45, FR46

### Epic 8: Suporte, LGPD & Compliance
Traders acessam chat de suporte embeddado. Suporte visualiza historico do trader. Conformidade LGPD com consentimento, exclusao e portabilidade.
**FRs cobertos:** FR47, FR48, FR51, FR52, FR53

### Epic 9: Klarifeed — Noticias Financeiras por IA
Feed de noticias financeiras geradas por IA a partir de fontes oficiais. Dashboard exibe 1 noticia de capa + 3 chamadas correlacionadas a carteira do usuario. Area dedicada com editorial completo do dia e paginacao. Pagina de artigo individual com paragrafos, referencias e thumbnail. Like para validacao de qualidade. Referencia UX: Perplexity Discover.
**FRs cobertos:** FR55, FR56, FR57, FR58, FR59, FR60, FR61, FR62, FR77, FR78, FR79

### Epic 10: Pluggy Open Finance — Conexao de Investimentos
Trader conecta suas contas de investimento de bancos e corretoras brasileiras via Pluggy Connect Widget (Open Finance). Multiplas instituicoes simultaneas. Dados de posicoes, saldos e transacoes sincronizados diariamente via Cloud Run scheduler + sync manual sob demanda. Dados alimentam o dashboard (carteira vs CDI) e desbloqueiam correlacao com Klarifeed (FR57, FR60). Substitui Epic 6 (Input Nelogica).
**FRs cobertos:** FR65, FR66, FR67, FR68, FR69, FR70

### Epic 11: Pagina Institucional (Publica)
Pagina publica na raiz (`/`) com foco em credibilidade e informacao. Inspirada no Investing.com. Integra noticias do Klarifeed como vitrine de conteudo. Secoes sobre a plataforma, mercados suportados, diferenciais e CTA para checkout proprio. SEO otimizado.
**FRs cobertos:** FR71, FR72, FR73

### Epic 12: FAQ Publico
FAQ publico em `/faq` com 9 categorias, cada uma com URL propria (`/faq/:slug`) para tracking. Conteudo em arquivos Markdown versionados no repositorio, renderizados no frontend. Categorias: Cancelamento e Reembolso, Pagamento e Cobranca, Meu Plano, Primeiros Passos, Programa de Indicacao, Quem Somos, Area do Assinante, Dados e Seguranca, Privacidade e LGPD.
**FRs cobertos:** FR74, FR75, FR76

### Epic 14: Checkout & Billing (Modulo Independente)
Modulo independente de checkout em subdominio proprio (`checkout.theopencapital.com.br`). Vitrine publica de produtos, fluxo de cadastro + pagamento via Pagar.me (Pix, credito a vista com desconto, parcelado ate 12x), confirmacao de pedido. Deploy independente no Cloud Run. Backend compartilha API existente. Catalogo de produtos gerenciado no admin (Story 7.4).
**FRs cobertos:** FR1, FR3, FR63, FR80, FR81, FR82, FR83, FR84, FR85, FR86, FR87

---

## Epic 1: Fundacao, Autenticacao & Onboarding

Usuarios acessam a plataforma com Firebase Auth, aceitam termos de uso, completam o assessment de nivel e tem acesso baseado em role (RBAC). Provisionamento via checkout proprio Pagar.me (Epic 14). Seguranca: 2FA no login (codigo 5 digitos via SendGrid + WhatsApp fallback), device management (max 2 dispositivos), sessao longa (persistence LOCAL). Gate de assinatura ativa obrigatorio. Emails transacionais via SendGrid (6 templates).

### Story 1.1: Setup do Projeto e Infraestrutura Base

As a desenvolvedor,
I want inicializar o monorepo com frontend (Next.js 16 + shadcn/ui) e backend (FastAPI + Firebase Admin SDK) com toda a configuracao base,
So that a equipe tenha a fundacao tecnica pronta para desenvolvimento de todas as features.

**Acceptance Criteria:**

**Given** o repositorio vazio
**When** o setup e executado
**Then** o frontend Next.js 16 com App Router, TypeScript, Tailwind CSS 4 e shadcn/ui esta inicializado em `frontend/`
**And** o backend FastAPI com Firebase Admin SDK esta inicializado em `backend/`
**And** Firebase project esta configurado com Auth, Firestore e Storage habilitados
**And** `firebase/firestore.rules` com security rules basicas (usuarios leem apenas seus dados)
**And** `firebase/storage.rules` com regras basicas de acesso
**And** `.env.example` existe em ambos os workspaces com todas as variaveis necessarias
**And** Dockerfiles existem para frontend e backend
**And** endpoint `GET /api/v1/health` retorna status 200 com timestamp
**And** FastAPI CORSMiddleware configurado com origin do frontend
**And** middleware de request_id e logging estruturado (structlog JSON) configurado
**And** API response wrapper padronizado (`{data, meta}` para sucesso, `{error, meta}` para erro) implementado
**And** Pydantic v2 configurado para schemas de request/response
**And** `firebase/firestore.indexes.json` criado (vazio, pronto para indices compostos)
**And** Firebase Emulators configurados para dev local (Auth + Firestore + Storage)

### Story 1.2: CI/CD e Deploy Cloud Run

As a desenvolvedor,
I want pipelines de CI/CD automatizados via GitHub Actions para deploy no Cloud Run,
So that cada push na main faca build, teste e deploy automatico dos dois servicos.

**Acceptance Criteria:**

**Given** codigo commitado na branch main
**When** push e feito
**Then** GitHub Action `frontend-ci-cd.yml` executa: lint, build Next.js, Docker build, deploy no Cloud Run (frontend)
**And** GitHub Action `backend-ci-cd.yml` executa: lint, pytest, Docker build, deploy no Cloud Run (backend)
**And** ambientes DEV e PROD estao configurados com projetos Firebase separados
**And** secrets (Firebase credentials, Pagar.me keys, Stripe keys (legacy), Panda Video API key) estao no Google Secret Manager
**And** Cloud Run services estao configurados com HTTPS automatico
**And** `infra/cloud-run/frontend-service.yaml` e `backend-service.yaml` existem
**And** `infra/scripts/deploy-frontend.sh` e `deploy-backend.sh` existem
**And** deploy rules do Firebase (firestore.rules, storage.rules) estao incluidas no pipeline

### Story 1.3: Autenticacao Firebase e RBAC

As a usuario da plataforma,
I want fazer login com minhas credenciais e ter acesso baseado no meu role,
So that eu acesse apenas as funcionalidades permitidas para meu perfil.

**Acceptance Criteria:**

**Given** um usuario com conta criada no Firebase Auth
**When** o usuario acessa a pagina de login
**Then** o formulario de login aceita email e senha
**And** Firebase JS SDK autentica o usuario e retorna ID token com custom claims (role)
**And** `onAuthStateChanged` listener mantem estado sincronizado no frontend
**And** auth store (Zustand) armazena user e role
**And** middleware Next.js redireciona usuarios nao autenticados para `/login`
**And** layout `(auth)/` protege rotas de trader
**And** layout `(operator)/` protege rotas de operador (role: operador)
**And** layout `(admin)/` protege rotas de admin (role: admin)
**And** backend `deps.py` implementa `get_current_user` e `require_role` via Firebase Admin SDK
**And** todo endpoint backend verifica ID token no header Authorization
**And** custom claims suportam 4 roles: trader, operador, admin, suporte
**And** usuario com subscription cancelada recebe 403 ao tentar acessar
**And** tela de troca de senha obrigatoria no primeiro login esta implementada em `/onboarding/password`
**And** rate limiting esta configurado no middleware FastAPI (por IP + por usuario)
**And** protecoes CSRF e XSS estao ativas

### Story 1.4: ~~Webhooks Hotmart - Provisionamento e Revogacao~~ (DEPRECATED)

**Status:** DEPRECATED — Substituida por Epic 14 (Checkout & Billing com Pagar.me).
Provisionamento agora via checkout proprio com Pagar.me (Story 14.2, 14.3, 14.5). Revogacao via webhook charge.refunded (Story 14.5) ou acao administrativa.

Aprovado em Sprint Change Proposal 2026-03-24.

### Story 1.5: Onboarding - Termos de Uso e Disclaimer

As a novo usuario,
I want aceitar os termos de uso e disclaimer de risco antes de acessar a plataforma,
So that eu esteja ciente dos riscos e a plataforma tenha conformidade legal.

**Acceptance Criteria:**

**Given** um usuario autenticado que ainda nao aceitou os termos
**When** o usuario tenta acessar qualquer rota protegida
**Then** e redirecionado para `/onboarding/terms`
**And** a pagina exibe termos de uso completos e disclaimer de risco financeiro
**And** checkbox de aceite obrigatorio esta presente
**And** botao de confirmar so fica ativo apos marcar o checkbox
**And** ao confirmar, `termsAccepted: true` e `termsAcceptedAt: timestamp` sao salvos no documento do usuario via API REST
**And** consentimento LGPD e registrado junto com o aceite dos termos
**And** usuario e redirecionado para o proximo passo do onboarding (assessment ou dashboard)

**Given** um usuario que ja aceitou os termos
**When** o usuario acessa a plataforma
**Then** nao e redirecionado para a pagina de termos

### Story 1.6: Assessment de Nivel e Configuracao do Ambiente

As a novo trader,
I want completar um assessment que classifique meu nivel,
So that a plataforma se adapte ao meu conhecimento e experiencia.

**Acceptance Criteria:**

**Given** um usuario que aceitou os termos mas nao completou o assessment
**When** o usuario acessa a plataforma
**Then** e redirecionado para `/onboarding/assessment`
**And** questionario com perguntas sobre experiencia de trading e conhecimento financeiro e exibido
**And** ao finalizar, o sistema classifica o trader como iniciante, intermediario ou avancado
**And** resultado e salvo no perfil: `traderLevel`, `assessmentCompleted: true`, `assessmentCompletedAt: timestamp`
**And** ambiente e configurado automaticamente: conteudo educacional filtrado por nivel, missoes adequadas ao nivel
**And** usuario e redirecionado para o dashboard principal

**Given** um usuario que ja completou o assessment
**When** o usuario acessa a plataforma
**Then** nao e redirecionado para o assessment
**And** o nivel pode ser visualizado no perfil

### Story 1.8: Integracao Email - Boas-Vindas (SendGrid)

As a novo usuario que completou o checkout com pagamento confirmado,
I want receber um email de boas-vindas com minhas credenciais de acesso,
So that eu saiba como acessar a plataforma imediatamente apos a compra.

**Acceptance Criteria:**

**Given** pagamento confirmado via webhook Pagar.me order.paid (Epic 14, Story 14.5)
**When** a conta do usuario e ativada (subscription=active)
**Then** backend envia email de boas-vindas via SendGrid API com: email do usuario e credenciais
**And** service `sendgrid_service.py` encapsula toda comunicacao com a API SendGrid
**And** API key do SendGrid armazenada no Google Secret Manager
**And** template do email configurado no SendGrid Dashboard (Dynamic Template, nao hardcoded no backend)
**And** falha no envio do email NAO bloqueia a criacao da conta (degradacao graciosa)
**And** log de auditoria registra tentativa e resultado do envio
**And** retry automatico em caso de falha temporaria da API SendGrid (max 3 tentativas)

**Given** a API do SendGrid indisponivel
**When** todas as tentativas de retry falham
**Then** log de erro e registrado com detalhes para investigacao
**And** conta do usuario permanece criada e funcional

### Story 1.9: Reset de Senha Custom via SendGrid

As a usuario que esqueceu sua senha,
I want solicitar reset de senha e receber um link seguro por email,
So that eu recupere acesso a minha conta.

**Acceptance Criteria:**

**Given** um usuario com conta ativa
**When** o usuario acessa `/forgot-password` e informa seu email
**Then** frontend exibe mensagem de confirmacao independente de o email existir ou nao (prevencao de enumeracao)
**And** se email existe no Firebase Auth, backend gera token seguro com expiracao (ex: 1 hora)
**And** link de reset e montado: `/reset-password?token={token}`
**And** email com link de reset e enviado via SendGrid API
**And** token e armazenado no Firestore com expiracao e status (pendente/usado)

**Given** um usuario que clica no link de reset
**When** o usuario acessa `/reset-password?token={token}`
**Then** backend valida o token (existencia, expiracao, status)
**And** se valido, formulario de nova senha e exibido
**And** ao submeter, senha e atualizada no Firebase Auth via Admin SDK
**And** token e marcado como usado (single-use)
**And** log de auditoria registra o reset

**Given** um token expirado ou ja usado
**When** o usuario tenta acessar o link
**Then** mensagem de erro amigavel e exibida com opcao de solicitar novo reset

### Story 1.10: Migracao Email Provider — ActiveCampaign para SendGrid

As a plataforma,
I want enviar emails transacionais via SendGrid,
So that tenhamos controle total sobre templates, deliverability e suporte a WhatsApp.

**Acceptance Criteria:**

**Given** o servico de email configurado
**When** um email transacional precisa ser enviado
**Then** `sendgrid_service.py` substitui `activecampaign_service.py`
**And** 6 templates dinamicos configurados no SendGrid Dashboard:
  - Boas-vindas (cadastro checkout)
  - Reset de senha (link seguro)
  - Confirmacao de pagamento (detalhes do pedido)
  - Codigo de login (5 digitos)
  - Aviso de novo dispositivo (nome/tipo do device)
  - Codigo de login via WhatsApp (fallback)
**And** adapter em `auth_service.py` atualizado: `SendGridEmailSender` substitui `ActiveCampaignEmailSender`
**And** `password_reset_service.py` atualizado para usar SendGrid
**And** `pagarme_service.py` continua usando adapter (sem mudanca). `stripe_service.py` mantido como codigo morto
**And** `config.py` atualizado: settings ActiveCampaign removidos, settings SendGrid adicionados (SENDGRID_API_KEY, SENDGRID_FROM_EMAIL, template IDs)
**And** `activecampaign_service.py` removido do projeto
**And** todos os testes atualizados
**And** retry com backoff (3 tentativas) em caso de falha transiente
**And** fallback: falha no envio NAO bloqueia operacao principal (degradacao graciosa)

### Story 1.11: Codigo de Verificacao no Login (2FA Email + WhatsApp)

As a usuario,
I want receber um codigo de verificacao ao fazer login,
So that minha conta esteja protegida contra acesso nao autorizado.

**Acceptance Criteria:**

**Given** um usuario com credenciais validas (email + senha)
**When** o usuario faz login com sucesso no Firebase Auth
**Then** backend gera codigo numerico de 5 digitos
**And** codigo e armazenado em `login_verification_codes/{codeId}` com TTL 10 minutos
**And** codigo e enviado por email via SendGrid (template codigo de login)
**And** frontend exibe tela de input: "Digite o codigo enviado para seu email"
**And** campo aceita 5 digitos, auto-submit ao completar
**And** link "Reenviar codigo" (rate limit: max 5 por hora)
**And** link "Enviar por WhatsApp" (fallback via SendGrid WhatsApp API)
**And** apos 3 tentativas erradas, codigo e invalidado e novo codigo e gerado
**And** apos verificacao bem-sucedida, sessao e criada normalmente

**Given** codigo expirado (> 10 minutos)
**When** usuario tenta usar o codigo
**Then** mensagem "Codigo expirado" + botao para reenviar

**Given** usuario sem assinatura ativa
**When** usuario digita codigo correto
**Then** redirect para /renovacao (gate de assinatura — Story 1.13)

### Story 1.12: Device Management — Limite de 2 Dispositivos Autorizados

As a usuario,
I want que minha conta seja protegida contra uso em multiplos dispositivos,
So that somente eu tenha acesso a plataforma.

**Acceptance Criteria:**

**Given** um usuario fazendo login em um dispositivo
**When** o dispositivo e identificado (fingerprint: User-Agent + device_id cookie UUID)
**Then** backend verifica `users/{userId}/devices/`

**Given** dispositivo ja autorizado (fingerprint conhecido)
**When** login e feito
**Then** `lastSeenAt` e atualizado no documento do device
**And** login prossegue normalmente (vai para 2FA — Story 1.11)

**Given** dispositivo novo e usuario tem < 2 dispositivos autorizados
**When** login e feito
**Then** novo device e registrado em `users/{userId}/devices/{deviceId}`
**And** email de aviso enviado via SendGrid: "Novo dispositivo detectado na sua conta"
**And** login prossegue normalmente (vai para 2FA — Story 1.11)

**Given** dispositivo novo e usuario ja tem 2 dispositivos autorizados
**When** login e tentado
**Then** login e bloqueado
**And** mensagem exibida: "Limite de dispositivos atingido (2/2). Remova um dispositivo em Perfil > Dispositivos para continuar."
**And** link para pagina de gerenciamento de dispositivos

**Given** usuario na pagina de perfil > Dispositivos
**When** lista de dispositivos e exibida
**Then** cada device mostra: nome (ex: "Chrome - Windows"), ultimo acesso, data de registro
**And** botao "Revogar" por dispositivo (nao disponivel para device atual)
**And** ao revogar, device e removido da colecao
**And** usuario pode fazer login em novo dispositivo apos remocao

### Story 1.13: Gate de Assinatura Ativa e Pagina de Renovacao

As a plataforma,
I want que usuarios sem assinatura ativa nao acessem funcionalidades,
So that apenas assinantes tenham acesso ao produto.

**Acceptance Criteria:**

**Given** um usuario autenticado
**When** custom claim `subscription` != "active" OU `subscription_expires_at` < now
**Then** middleware Next.js redireciona para `/renovacao`
**And** nenhuma outra rota e acessivel (exceto /renovacao, /profile, /logout)
**And** backend retorna 403 em endpoints protegidos para usuarios sem assinatura ativa

**Given** usuario na pagina `/renovacao`
**When** a pagina carrega
**Then** layout fullscreen sem sidebar nem navegacao principal
**And** mensagem clara: "Sua assinatura expirou" ou "Renove para continuar acessando"
**And** exibe produto(s) disponivel(is) com preco e forma de pagamento
**And** CTA "Renovar Assinatura" redireciona para checkout (checkout.theopencapital.com.br/[product-slug])
**And** link "Sair" para logout

**Given** usuario renovou assinatura (pagamento confirmado)
**When** webhook Pagar.me atualiza custom claims para subscription=active
**Then** proximo acesso redireciona para dashboard normalmente

### Story 1.14: Sessao Longa — Firebase Auth Persistence

As a usuario,
I want permanecer logado na plataforma pelo maximo tempo possivel,
So that eu nao precise fazer login repetidamente.

**Acceptance Criteria:**

**Given** configuracao do Firebase Auth no frontend
**When** o usuario faz login
**Then** `setPersistence(browserLocalPersistence)` e configurado antes do signIn
**And** refresh token persiste no localStorage (dura ~1 ano)
**And** ID token e renovado automaticamente a cada ~55 minutos pelo SDK
**And** usuario permanece logado entre recarregamentos, abas e sessoes do browser
**And** logout explicito limpa tokens e redireciona para /login

**Given** token revogado pelo backend (ex: refund, acao admin)
**When** proximo refresh e tentado
**Then** Firebase retorna erro e usuario e deslogado automaticamente
**And** redirect para /login com mensagem "Sessao encerrada"

---

## Epic 2: Dashboard do Trader & Performance

Traders podem visualizar o desempenho da carteira com comparativo vs CDI, historico de operacoes e status de atualizacao de dados.

### Story 2.1: Dashboard Principal - Carteira vs CDI

As a trader,
I want visualizar meu dashboard com comparativo de performance da carteira vs CDI,
So that eu acompanhe se meus investimentos estao superando o benchmark.

**Acceptance Criteria:**

**Given** um trader autenticado com dados de operacoes disponiveis
**When** o trader acessa `/dashboard`
**Then** secao de performance e exibida acima do ecossistema de IAs na tela principal (posicionamento definido: secao integrada ao dashboard, nao pagina separada — alinhado com principio UX "resultado visivel primeiro")
**And** grafico de linha exibe evolucao da carteira vs CDI no periodo selecionado
**And** cards de resumo mostram: rentabilidade total, rentabilidade vs CDI (multiplicador), saldo atual
**And** filtros de periodo estao disponiveis (7d, 30d, 90d, YTD, todos)
**And** dados sao carregados via Firebase onSnapshot para atualizacao real-time
**And** skeleton loading e exibido durante carregamento (nunca tela em branco)
**And** dashboard carrega em < 3s (NFR3)

**Given** um trader sem dados de operacoes
**When** o trader acessa o dashboard
**Then** estado vazio e exibido com mensagem orientativa
**And** dashboard permanece funcional

### Story 2.2: Historico de Operacoes e Resultados

As a trader,
I want visualizar o historico completo das minhas operacoes e resultados,
So that eu acompanhe cada trade realizado e seus resultados.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa a secao de historico no dashboard
**Then** tabela exibe lista de operacoes com: data, ativo, mercado, entrada, saida, volume, P&L
**And** ordenacao por data (mais recente primeiro) e padrao
**And** filtros por mercado (B3, indice, cripto), periodo e ativo estao disponiveis
**And** paginacao implementada (20 itens por pagina)
**And** dados individuais sao isolados — trader ve apenas seus proprios dados (NFR15)
**And** valores monetarios formatados em BRL (R$) com centavos
**And** P&L positivo em verde, negativo em vermelho

**Given** um trader sem operacoes
**When** o trader acessa o historico
**Then** estado vazio com mensagem informativa e exibido

### Story 2.3: Acertividade dos Agentes e Status de Atualizacao

As a trader,
I want ver a taxa de acertividade das recomendacoes e o status de atualizacao dos dados,
So that eu saiba a qualidade das recomendacoes e quando os dados foram atualizados.

**Acceptance Criteria:**

**Given** um trader autenticado no dashboard
**When** dados de recomendacoes dos agentes estao disponiveis
**Then** card exibe taxa de acertividade (% de recomendacoes com resultado positivo)
**And** tooltip explica como a acertividade e calculada

**Given** dados de operacoes atualizados pelo operador
**When** o trader visualiza o dashboard
**Then** indicador mostra data/hora da ultima atualizacao de dados
**And** se dados tem mais de 24h sem atualizacao, indicador muda para amarelo com aviso
**And** status e visivel em todas as paginas relevantes do trader

**Given** nenhum dado de recomendacao disponivel (agentes ainda nao operacionais)
**When** o trader visualiza o card de acertividade
**Then** mensagem "Disponivel quando agentes estiverem operacionais" e exibida

---

## Epic 3: Educacao Integrada

Traders podem assistir aulas ao vivo via Zoom, videos gravados via Panda Video, visualizar a grade semanal e fazer download de materiais. Admins gerenciam todo o conteudo educacional.

### Story 3.1: Grade Semanal e Aulas ao Vivo via Zoom

As a trader,
I want visualizar a grade da semana com aulas ao vivo e acessar via Zoom,
So that eu participe das aulas ao vivo e organize minha agenda de aprendizado.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/education/live`
**Then** grade da semana exibe todas as aulas programadas com: titulo, professor, categoria, horario, duracao
**And** aulas sao organizadas por dia da semana em formato de calendario/timeline
**And** aulas filtradas pelo nivel do trader (iniciante/intermediario/avancado)
**And** cada aula exibe botao para acessar a sala Zoom (link/embed)
**And** aulas passadas sao visualmente diferenciadas das futuras
**And** colecao `education_live_classes` no Firestore armazena os dados

**Given** uma aula ao vivo em andamento
**When** o trader clica no botao de acesso
**Then** Zoom abre em nova aba ou embed na pagina

**Given** nenhuma aula programada para a semana
**When** o trader acessa a grade
**Then** mensagem "Nenhuma aula programada para esta semana" e exibida

### Story 3.2: Videos Gravados via Panda Video

As a trader,
I want assistir videos educacionais gravados organizados por assunto e categoria,
So that eu aprenda no meu ritmo com conteudo sob demanda.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/education/videos`
**Then** lista de videos gravados e exibida, organizados por categorias e assuntos
**And** videos filtrados pelo nivel do trader
**And** cada card de video exibe: titulo, descricao, categoria, thumbnail
**And** ao clicar, player Panda Video e exibido via embed (iframe/SDK)
**And** backend consulta Panda Video API para listagem de videos
**And** colecao `education_videos` no Firestore armazena metadados (pandaVideoId, categoria, nivel)

**Given** Panda Video API indisponivel
**When** o trader acessa a pagina de videos
**Then** mensagem de fallback "Videos temporariamente indisponiveis" e exibida
**And** resto da plataforma continua funcional (degradacao graciosa)

### Story 3.3: Biblioteca de Materiais

As a trader,
I want fazer download de materiais educacionais (PDFs, planilhas),
So that eu tenha acesso a conteudo complementar para estudo offline.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/education/library`
**Then** lista de materiais e exibida com: titulo, descricao, categoria, tipo de arquivo, tamanho
**And** materiais filtrados pelo nivel do trader
**And** botao de download gera signed URL do Firebase Storage
**And** PDFs podem ser visualizados inline (preview) antes de download
**And** colecao `education_materials` no Firestore armazena metadados (fileUrl, fileType, fileSize)

**Given** um material indisponivel no Storage
**When** o trader tenta download
**Then** mensagem de erro amigavel e exibida

### Story 3.4: Admin CRUD Educacao

As a admin,
I want cadastrar, editar e remover aulas ao vivo, videos e materiais da biblioteca,
So that eu gerencie todo o conteudo educacional da plataforma.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/education`
**When** o admin gerencia aulas ao vivo
**Then** CRUD completo de aulas: titulo, professor, categoria, link Zoom, horario, duracao, nivel do trader
**And** dados salvos na colecao `education_live_classes`

**Given** um admin gerenciando videos
**When** o admin cadastra ou edita video
**Then** formulario aceita: titulo, descricao, categoria, assunto, nivel, pandaVideoId
**And** backend valida existencia do video na Panda Video API
**And** metadados salvos na colecao `education_videos`

**Given** um admin gerenciando biblioteca
**When** o admin faz upload de material
**Then** arquivo (PDF ou planilha) e enviado ao Firebase Storage via backend (`file_service`)
**And** metadados salvos na colecao `education_materials` com fileUrl, fileType, fileSize
**And** admin pode editar metadados e remover materiais

**Given** um admin configurando conteudo por nivel
**When** o admin define nivel para qualquer conteudo educacional
**Then** campo `traderLevel` e salvo no documento
**And** traders so veem conteudo do seu nivel ou inferior

---

## Epic 4: Gamificacao

Traders acumulam XP, progridem em ranks, mantem streaks, completam missoes diarias e desafios semanais, e competem no leaderboard semanal.

### Story 4.1: Engine de XP e Sistema de Ranks

As a trader,
I want acumular XP ao realizar acoes na plataforma e progredir em ranks,
So that eu tenha uma experiencia gamificada que me motive a usar a plataforma.

**Acceptance Criteria:**

**Given** um trader autenticado realizando acoes na plataforma
**When** o trader completa uma acao que gera XP (assistir aula, explorar agente, acessar dashboard)
**Then** evento e registrado em `users/{userId}/xp_events` com: source, action, xpAmount, timestamp
**And** XP total do usuario e atualizado no documento `users/{userId}` campo `xp`
**And** gamification_service expoe funcao `award_xp(userId, source, action, xpAmount)` chamada pelo service que gerou a acao (sincrono no MVP)
**And** engine de XP e generica e event-driven — aceita qualquer source/action. Eventos especificos (ex: `education.video_watched`, `education.class_attended`, `agent.registry_explored`) serao registrados pelos respectivos modulos (Epic 3, Epic 5) quando implementados
**And** para testes isolados desta story, XP pode ser concedido via acao generica `platform.daily_login` (acesso diario)

**Given** um trader com XP suficiente para progredir
**When** o XP acumulado atinge o threshold do proximo rank
**Then** rank e atualizado automaticamente no perfil (Trader -> Analista -> niveis superiores)
**And** notificacao visual de rank up e exibida

**Given** um trader visualizando seu perfil
**When** o trader acessa a sidebar de gamificacao
**Then** barra de progressao de XP exibe: XP atual, XP necessario para proximo rank, rank atual
**And** dados carregam via Firebase onSnapshot (real-time)

### Story 4.2: Streaks e Missoes Diarias

As a trader,
I want manter meu streak de dias consecutivos e completar missoes diarias,
So that eu mantenha o habito de acessar a plataforma e ganhe recompensas.

**Acceptance Criteria:**

**Given** um trader acessando a plataforma em dias consecutivos
**When** o trader faz login em um novo dia
**Then** streak e incrementado no campo `streak` do documento do usuario
**And** indicador visual de streak e atualizado na sidebar de gamificacao
**And** streak exibe icone de fogo com contador de dias

**Given** um trader que perdeu um dia de acesso
**When** o trader faz login apos 1+ dia sem acesso
**Then** streak e resetado para 1
**And** indicador visual reflete o reset

**Given** missoes diarias configuradas pelo admin
**When** o trader acessa a lista de missoes
**Then** missoes do dia sao exibidas com: titulo, descricao, recompensa XP, status (completa/pendente)
**And** missoes sao carregadas da colecao `gamification_missions` (type: daily, isActive: true)
**And** ao completar criterio da missao, progresso e registrado em `users/{userId}/gamification_progress`
**And** XP e concedido automaticamente ao completar missao

### Story 4.3: Desafios Semanais e Leaderboard

As a trader,
I want completar desafios semanais e ver minha posicao no ranking,
So that eu compita com outros traders e ganhe recompensas maiores.

**Acceptance Criteria:**

**Given** desafios semanais configurados pelo admin
**When** o trader acessa a secao de desafios
**Then** desafios da semana sao exibidos com: titulo, descricao, recompensa XP, progresso, prazo
**And** desafios carregados da colecao `gamification_missions` (type: weekly, isActive: true)
**And** progresso e rastreado em `users/{userId}/gamification_progress`
**And** XP concedido ao completar desafio

**Given** um trader querendo ver o ranking
**When** o trader acessa o leaderboard
**Then** ranking semanal exibe Top 50 usuarios com: posicao, nome, XP da semana, rank
**And** posicao do trader e destacada na lista
**And** dados carregados da colecao `leaderboard/{period}`
**And** leaderboard atualizado periodicamente (recalculo via backend)

### Story 4.4: Admin Config Gamificacao

As a admin,
I want configurar missoes diarias, desafios semanais e regras de XP,
So that eu controle a experiencia de gamificacao da plataforma.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/gamification`
**When** o admin gerencia missoes
**Then** CRUD completo de missoes: titulo, descricao, xpReward, type (daily/weekly), criteria, isActive
**And** dados salvos na colecao `gamification_missions`
**And** admin pode ativar/desativar missoes individualmente

**Given** um admin configurando regras de XP
**When** o admin define recompensas por acao
**Then** mapeamento acao -> XP e configuravel (ex: assistir video = 10 XP, completar missao = 50 XP)
**And** thresholds de rank sao configuraveis (ex: 0-100 XP = Trader, 101-500 = Analista)

### Story 4.5: Sidebar de Gamificacao e Barra de Progressao

As a trader,
I want ver minha progressao de XP, rank, streak e missoes em uma sidebar persistente,
So that eu acompanhe meu progresso em qualquer pagina da plataforma.

**Acceptance Criteria:**

**Given** um trader autenticado em qualquer pagina
**When** a pagina carrega
**Then** sidebar de gamificacao exibe: rank atual, barra de XP com progressao, streak com icone, missoes do dia com status
**And** dados carregam via Firebase onSnapshot (atualizacao real-time)
**And** sidebar e responsiva (colapsavel em telas menores)
**And** componentes: GamificationSidebar, XpBar, StreakTracker, DailyMissions
**And** FR23 atendido: evolucao de nivel/rank com barra de progressao e XP visivel

---

## Epic 5: Paginas de Agentes & Orquestracao de Flows

Traders acessam paginas dedicadas por agente. Admins configuram apenas chave/valor dos endpoints dos agentes suportados. Backend executa flows especificos por agente, usando o endpoint configurado como uma etapa do processo. Auditoria, feedback e observabilidade permanecem consistentes.

### Story 5.1: Catalogo de Agentes Suportados e Navegacao

As a trader,
I want visualizar os agentes suportados pelo produto e navegar para suas paginas dedicadas,
So that eu acesse diretamente o fluxo correto de cada agente.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/agents`
**Then** catalogo de agentes suportados e exibido com nome, descricao, icone e status de disponibilidade
**And** apenas agentes implementados no codigo aparecem na listagem
**And** cada card direciona para sua rota dedicada em `/agents/{slug}`

**Given** um agente sem endpoint configurado
**When** o trader visualiza o catalogo
**Then** o agente aparece como indisponivel
**And** a UI orienta que o modulo depende de configuracao administrativa

### Story 5.2: Admin Chave/Valor de Endpoints dos Agentes

As a admin,
I want cadastrar e atualizar pares chave/valor dos endpoints dos agentes suportados,
So that a plataforma resolva corretamente qual runtime externo usar em cada fluxo.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/agents`
**When** o admin cadastra ou edita um valor
**Then** formulario aceita apenas `key` e `value`
**And** chaves seguem padrao conhecido do produto (ex: `AGENT_IMAGE_ANALYSIS_URL`)
**And** valores sao URLs HTTPS validas

**Given** um admin salvando um endpoint
**When** a operacao e concluida
**Then** o par chave/valor fica disponivel para resolucao pelo backend
**And** campos de auditoria (`createdAt`, `updatedAt`, `createdBy`) sao preenchidos automaticamente

**Given** um admin removendo ou limpando um valor
**When** o endpoint deixa de existir
**Then** o agente correspondente passa a ser tratado como indisponivel na plataforma

### Story 5.3: Flows de Agentes no Backend com Resolucao por Chave

As a plataforma,
I want executar flows especificos por agente no backend,
So that o agente de IA participe do processo sem expor sua URL diretamente ao frontend.

**Acceptance Criteria:**

**Given** uma request para um agente especifico
**When** o backend inicia o fluxo
**Then** o fluxo resolve a chave do endpoint correspondente ao `slug` do agente
**And** busca o valor configurado no cadastro administrativo
**And** usa esse endpoint para chamar o agente externo

**Given** um fluxo que precisa de etapas adicionais
**When** o agente e executado
**Then** o backend pode validar input, buscar dados auxiliares, chamar o agente e pos-processar a resposta antes de retornar ao frontend

**Given** um endpoint nao configurado ou indisponivel
**When** o backend tenta executar o fluxo
**Then** resposta 503 e retornada ao frontend com mensagem orientativa
**And** fallback UI e exibido sem afetar os demais agentes

### Story 5.4: Audit Logs e Feedback por Fluxo de Agente

As a plataforma,
I want registrar execucoes dos agentes em logs imutaveis e coletar feedback dos traders,
So that haja auditoria completa e melhoria continua em cada pagina de agente.

**Acceptance Criteria:**

**Given** um fluxo de agente executado
**When** o resultado e gerado
**Then** log e criado na colecao `audit_logs/{logId}` com: userId, agentSlug, inputData resumido, outputData resumido, status, timestamp e requestId
**And** documento e append-only (NUNCA update ou delete)
**And** apenas backend (Admin SDK) escreve na colecao

**Given** um trader visualizando o resultado de um agente
**When** o trader submete feedback
**Then** feedback (rating, comentario) e salvo na colecao `recommendations/{recId}` campo `feedback`
**And** API REST de feedback do agente processa o envio

### Story 5.5: Paginas Especificas por Agente

As a trader,
I want abrir uma pagina propria para cada agente,
So that a interface reflita exatamente o processo daquele agente.

**Acceptance Criteria:**

**Given** um agente suportado pelo produto
**When** o trader acessa `/agents/{slug}`
**Then** uma pagina especifica do agente e renderizada
**And** a tela nao depende de um shell generico de conversa
**And** os componentes da pagina refletem o caso de uso do agente

**Given** agentes com naturezas diferentes
**When** o trader acessa suas paginas
**Then** cada pagina pode ter inputs e outputs diferentes
**And** exemplos suportados incluem upload de imagem, analise de carteira e consolidacao de noticias

**Given** um fluxo que exige feedback incremental
**When** o backend produz atualizacoes em etapas
**Then** a pagina exibe progresso em tempo real apenas quando necessario (NFR7)

### Story 5.6: Observabilidade e Visualizacao de Audit Logs

As a admin da plataforma,
I want visualizar audit logs dos agentes em uma interface administrativa com filtros e paginacao,
So that eu consiga monitorar execucoes, diagnosticar falhas e auditar o comportamento dos agentes sem depender do console Firebase.

**Acceptance Criteria:**

**Given** um admin autenticado
**When** acessa endpoint de logs administrativos
**Then** API `GET /api/v1/admin/audit-logs` retorna logs de `audit_logs` com wrapper `{data, meta}`
**And** suporta filtros por `agent_slug`, `user_id`, `request_id`, `status`, `date_from`, `date_to`
**And** suporta paginacao

**Given** um admin autenticado no frontend
**When** acessa `/admin/audit-logs`
**Then** lista de logs e exibida em tabela com filtros, loading, estado vazio e erro tratados

**Given** payloads extensos ou sensiveis nos logs
**When** admin visualiza detalhes
**Then** dados sao apresentados de forma truncada ou sanitizada
**And** nao ha exposicao de campos sensiveis proibidos

### Story 5.7: Catalogo de Modulos Suportados pelo Codigo

As a plataforma,
I want manter um catalogo versionado dos agentes suportados pelo codigo,
So that frontend, backend e admin compartilhem os mesmos `slug`, pagina e chave de endpoint.

**Acceptance Criteria:**

**Given** a aplicacao carregando o catalogo de agentes suportados
**When** um modulo e registrado
**Then** ele declara ao menos: `slug`, `title`, `description`, `route`, `configKey` e `backendFlow`

**Given** um `slug` nao suportado
**When** usuario tenta acessar `/agents/{slug}`
**Then** a aplicacao retorna 404 ou estado equivalente de agente inexistente

**Given** um agente suportado sem chave configurada no admin
**When** a aplicacao tenta exibi-lo
**Then** o sistema mostra agente indisponivel
**And** nao tenta executar o fluxo remoto sem configuracao

---

## ~~Epic 6: Input de Dados Operacionais~~ (CANCELADO)

~~Substituido por Epic 10 (Pluggy Open Finance). Stories 6.1 e 6.2 canceladas.~~

---

## Epic 7: Painel Administrativo & Metricas

Admins gerenciam catalogo de cursos/produtos, visualizam metricas de negocio, recebem alertas criticos e gerenciam usuarios.

### Story 7.1: Dashboard de Metricas de Negocio

As a admin,
I want visualizar metricas de negocio em tempo real,
So that eu acompanhe a saude da plataforma e tome decisoes baseadas em dados.

**Acceptance Criteria:**

**Given** um admin autenticado em `/admin/dashboard`
**When** o admin acessa o dashboard
**Then** metricas sao exibidas: MRR, churn mensal, total de assinantes ativos, DAU/MAU, engajamento
**And** graficos de evolucao temporal para cada metrica principal
**And** dados calculados a partir de colecoes Firestore (users, subscriptions, xp_events)
**And** dashboard carrega em < 3s
**And** skeleton loading durante carregamento

**Given** dados de metricas disponiveis
**When** o admin filtra por periodo
**Then** metricas sao recalculadas para o periodo selecionado
**And** comparativo com periodo anterior e exibido (ex: churn este mes vs mes passado)

### Story 7.2: Gestao de Usuarios e Catalogo

As a admin,
I want gerenciar usuarios da plataforma e o catalogo de cursos/produtos,
So that eu tenha controle completo sobre a base de usuarios e ofertas.

**Acceptance Criteria:**

**Given** um admin em `/admin/users`
**When** o admin acessa a gestao de usuarios
**Then** lista paginada de usuarios com: nome, email, role, nivel, status da subscription, data de cadastro
**And** busca por nome ou email
**And** filtros por role, nivel e status
**And** admin pode visualizar detalhes completos do usuario
**And** admin pode alterar role do usuario (via Firebase Auth custom claims pelo backend)
**And** admin pode desativar/reativar usuario

**Given** um admin em `/admin/education` (secao catalogo)
**When** o admin gerencia cursos e produtos
**Then** CRUD de cursos/produtos com: titulo, descricao, categoria, nivel, status (ativo/inativo)
**And** associacao de conteudo educacional (videos, aulas, materiais) a cursos

### Story 7.3: Alertas de Metricas Criticas

As a admin,
I want receber alertas quando metricas atingem limites criticos,
So that eu possa agir rapidamente antes que problemas escalonem.

**Acceptance Criteria:**

**Given** metricas configuradas com limites criticos
**When** churn mensal ultrapassa 5%
**Then** alerta visual e exibido no dashboard admin com destaque vermelho
**And** detalhes do alerta incluem: metrica, valor atual, limite, tendencia

**Given** outras metricas com limites
**When** DAU/MAU cai abaixo de 40% ou MRR cai abaixo do target
**Then** alertas correspondentes sao exibidos

**Given** um admin visualizando alertas
**When** o admin acessa a secao de alertas
**Then** historico de alertas disparados e exibido com timestamps
**And** admin pode marcar alertas como "tratados"
**And** limites de alerta sao configuraveis pelo admin

### Story 7.4: CRUD de Produtos no Admin

As a admin,
I want cadastrar, editar e gerenciar produtos disponiveis para venda,
So that o checkout exiba produtos atualizados com precos e formas de pagamento corretos.

**Acceptance Criteria:**

**Given** um admin autenticado no painel administrativo
**When** o admin acessa a secao de Produtos
**Then** lista de produtos e exibida com: nome, slug, preco a vista, status (ativo/inativo), data de criacao

**Given** o admin clicando em "Novo Produto"
**When** o formulario de cadastro e exibido
**Then** campos obrigatorios: nome, slug (auto-gerado a partir do nome, editavel), descricao, imagem (upload), preco a vista (centavos), preco parcelado total (centavos), numero de parcelas, formas de pagamento habilitadas (pix, cartao), status
**And** validacao impede slug duplicado
**And** ao salvar, documento e criado em `products/{productId}` no Firestore
**And** endpoint publico `GET /api/v1/checkout/products/{slug}` retorna dados do produto ativo

**Given** o admin editando um produto existente
**When** o admin altera campos e salva
**Then** documento e atualizado no Firestore com `updated_at`
**And** produtos inativos nao aparecem no checkout publico

---

## Epic 8: Suporte, LGPD & Compliance

Traders acessam chat de suporte embeddado. Suporte visualiza historico do trader. Conformidade LGPD com consentimento, exclusao e portabilidade.

### Story 8.1: Chat de Suporte Embeddado

As a trader,
I want acessar um chat de suporte direto na plataforma,
So that eu resolva duvidas e problemas sem sair da plataforma.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/support` ou clica no widget de suporte
**Then** widget de chat de terceiro e carregado e exibido
**And** dados do usuario (nome, email, role, nivel) sao passados ao widget para contexto
**And** widget nao interfere com outras funcionalidades da plataforma
**And** widget e responsivo e funciona em desktop e tablet

**Given** o servico de chat indisponivel
**When** o widget nao carrega
**Then** fallback com informacoes de contato alternativo e exibido (email, FAQ)
**And** degradacao graciosa — resto da plataforma nao e afetado

### Story 8.2: Acesso ao Historico do Trader (Suporte)

As a atendente de suporte,
I want acessar o historico de operacoes e recomendacoes de um trader,
So that eu possa entender o contexto e resolver problemas rapidamente.

**Acceptance Criteria:**

**Given** um usuario com role suporte autenticado
**When** o atendente busca um trader por email ou nome
**Then** perfil do trader e exibido com: dados pessoais, nivel, rank, XP, subscription status
**And** historico de operacoes do trader e acessivel (somente leitura)
**And** historico de recomendacoes e feedback dos agentes e acessivel (colecao `audit_logs` e `recommendations`)
**And** API REST `GET /api/v1/support/users/{id}/history` retorna dados
**And** atendente NAO pode alterar dados do trader (somente leitura)

**Given** busca sem resultados
**When** o atendente pesquisa um email inexistente
**Then** mensagem "Usuario nao encontrado" e exibida

### Story 8.3: LGPD - Consentimento, Exclusao e Portabilidade

As a trader,
I want ter controle sobre meus dados pessoais conforme a LGPD,
So that meus direitos de privacidade sejam respeitados.

**Acceptance Criteria:**

**Given** um trader autenticado em `/profile`
**When** o trader acessa a secao de privacidade
**Then** status do consentimento LGPD e exibido com data de aceite
**And** opcao de revogar consentimento esta disponivel

**Given** um trader solicitando exclusao de dados
**When** o trader acessa "Solicitar exclusao dos meus dados"
**Then** confirmacao com aviso de consequencias e exibida
**And** ao confirmar, API REST `POST /api/v1/users/me/data-deletion` processa a solicitacao
**And** soft-delete e aplicado: dados marcados para exclusao com periodo de retencao conforme politica
**And** apos periodo de retencao, dados sao permanentemente removidos
**And** conta no Firebase Auth e desativada
**And** log de auditoria registra a solicitacao

**Given** um trader solicitando portabilidade
**When** o trader acessa "Exportar meus dados"
**Then** API REST `GET /api/v1/users/me/data-export` gera arquivo com todos os dados pessoais
**And** arquivo inclui: perfil, historico de operacoes, recomendacoes, feedback, XP, missoes completadas
**And** formato JSON ou CSV para download
**And** log de auditoria registra a solicitacao de exportacao

---

## Epic 9: Klarifeed — Noticias Financeiras por IA

Feed de noticias financeiras geradas por IA a partir de fontes oficiais. Dashboard exibe 1 noticia de capa + 3 chamadas correlacionadas a carteira do usuario. Area dedicada com editorial completo do dia e paginacao. Pagina de artigo individual com paragrafos, referencias e thumbnail. Like para validacao de qualidade. Referencia UX: Perplexity Discover.

### Story 9.1: Backend — API de Noticias e Paginacao

As a plataforma,
I want endpoints REST para listar e detalhar noticias da colecao `news` do Firestore,
So that o frontend consuma noticias de forma paginada e performatica.

**Acceptance Criteria:**

**Given** a colecao `news` no Firestore com documentos publicados (status: "published")
**When** o frontend chama `GET /api/v1/news`
**Then** endpoint retorna lista paginada de noticias ordenadas por `published_at` desc
**And** paginacao por cursor (campo `published_at`) para suportar volume alto
**And** parametros opcionais: `macrotheme`, `day`, `month`, `year`, `limit` (default 20, max 50)
**And** response inclui para cada noticia: id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day
**And** response NAO inclui paragraphs (otimizacao — corpo carregado apenas no detalhe)
**And** response wrapper padronizado `{data, meta}` com meta contendo cursor para proxima pagina

**Given** um slug e parametros de rota validos
**When** o frontend chama `GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug}`
**Then** endpoint retorna noticia completa: title, slug, macrotheme, theme, paragraphs (com references), thumbnail, title_references, published_at, type, createdAt
**And** retorna 404 se noticia nao encontrada ou status != "published"

**Given** um usuario autenticado
**When** qualquer endpoint de news e chamado
**Then** autenticacao e verificada via Firebase Auth token
**And** usuario nao autenticado recebe 401

### Story 9.2: Backend — Like em Noticias

As a trader,
I want dar like em noticias para validar a qualidade do conteudo,
So that a plataforma saiba quais noticias sao mais relevantes para os usuarios.

**Acceptance Criteria:**

**Given** um trader autenticado visualizando uma noticia
**When** o trader chama `POST /api/v1/news/{newsId}/like`
**Then** like e registrado em subcollection `news/{newsId}/likes/{userId}` no Firestore
**And** contador de likes da noticia e incrementado atomicamente
**And** response confirma o like com status 201

**Given** um trader que ja deu like na noticia
**When** o trader chama `POST /api/v1/news/{newsId}/like` novamente
**Then** like e removido (toggle) e contador decrementado
**And** response confirma a remocao com status 200

**Given** um trader autenticado visualizando uma lista de noticias
**When** o frontend chama `GET /api/v1/news` ou detalhe
**Then** response inclui campo `liked: true/false` indicando se o usuario atual deu like

### Story 9.3: Backend — Noticias Correlacionadas a Carteira

As a trader,
I want ver noticias correlacionadas com minha carteira no dashboard,
So that eu receba informacoes relevantes aos meus investimentos.

**Acceptance Criteria:**

**Given** um trader autenticado com ativos na carteira
**When** o frontend chama `GET /api/v1/news/recommended`
**Then** endpoint retorna ate 4 noticias (1 capa + 3 chamadas) do dia atual
**And** logica de correlacao cruza macrotheme/theme das noticias com os setores/ativos da carteira do usuario
**And** se nao houver correlacao suficiente, complementa com noticias mais recentes do dia
**And** response inclui: id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day
**And** primeira noticia e marcada como `featured: true` (capa)

**Given** um trader sem ativos na carteira
**When** o endpoint e chamado
**Then** retorna as 4 noticias mais recentes do dia sem correlacao

**Given** nenhuma noticia publicada no dia
**When** o endpoint e chamado
**Then** retorna as 4 noticias mais recentes disponiveis

### Story 9.4: Frontend — Pagina Dedicada Klarifeed

As a trader,
I want acessar uma area dedicada de noticias com editorial completo do dia,
So that eu me mantenha informado sobre o cenario financeiro.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/news`
**Then** pagina exibe todas as noticias do dia em formato editorial (referencia: Perplexity Discover)
**And** cada card de noticia exibe: titulo, theme, thumbnail, fonte original (nome + logo), data de publicacao
**And** cards sao clicaveis e navegam para a pagina do artigo
**And** paginacao infinita ou botao "carregar mais" para historico
**And** filtro por macrotheme disponivel
**And** skeleton loading durante carregamento
**And** carregamento inicial < 2s (NFR)
**And** TanStack Query gerencia cache e server state

**Given** nenhuma noticia disponivel
**When** o trader acessa `/news`
**Then** estado vazio com mensagem informativa e exibido

### Story 9.5: Frontend — Pagina de Artigo Individual

As a trader,
I want ler uma noticia completa com todas as referencias das fontes originais,
So that eu entenda o contexto e possa verificar as fontes.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/news/:macrotheme/:year/:month/:day/:slugname`
**Then** pagina exibe o artigo completo com: titulo, thumbnail (com credito da fonte), paragrafos em sequencia
**And** cada paragrafo que possui references exibe as fontes inline ou ao final do paragrafo (nome da fonte, logo, titulo original, link para noticia original)
**And** title_references sao exibidas no topo do artigo junto ao titulo
**And** botao de like e exibido com estado atual (liked/not liked) e contador
**And** navegacao de volta para o feed Klarifeed esta disponivel
**And** referencias das fontes sao sempre clicaveis (abrem em nova aba)
**And** carregamento do artigo < 1.5s (NFR)
**And** layout responsivo — desktop primario, tablet funcional

**Given** URL de artigo invalida ou noticia nao encontrada
**When** o trader acessa a URL
**Then** pagina 404 e exibida com link para voltar ao Klarifeed

### Story 9.6: Frontend — Secao Klarifeed no Dashboard

As a trader,
I want ver noticias relevantes a minha carteira diretamente no dashboard,
So that eu tenha contexto financeiro sem sair da tela principal.

**Acceptance Criteria:**

**Given** um trader autenticado no dashboard
**When** o dashboard carrega
**Then** secao Klarifeed exibe 1 noticia de capa (destaque visual grande) + 3 chamadas em colunas abaixo
**And** noticias sao correlacionadas com os ativos da carteira do usuario
**And** noticia de capa exibe: titulo, thumbnail, theme, fonte (nome + logo)
**And** chamadas exibem: titulo, theme, fonte (nome + logo) em formato compacto
**And** cada item e clicavel e navega para `/news/:macrotheme/:year/:month/:day/:slugname`
**And** link "Ver todas as noticias" navega para `/news`
**And** referencias das fontes visiveis em todos os cards
**And** skeleton loading durante carregamento
**And** secao carrega sem impactar o tempo do dashboard (< 3s total, NFR3)

**Given** nenhuma noticia disponivel
**When** o dashboard carrega
**Then** secao Klarifeed exibe estado vazio discreto sem quebrar o layout

### Story 9.7: Agente Conversacional na Pagina do Artigo

As a trader,
I want fazer perguntas sobre a noticia e assuntos correlacionados diretamente na pagina do artigo,
So that eu aprofunde meu entendimento do cenario financeiro de forma personalizada.

**Acceptance Criteria:**

**Given** um trader autenticado na pagina de um artigo (`/news/:macrotheme/:year/:month/:day/:slugname`)
**When** a pagina carrega
**Then** area de conversacao inline e exibida abaixo do artigo (estilo Perplexity "Ask follow-up")
**And** campo de input com placeholder convida o trader a fazer perguntas sobre a noticia
**And** agente e cadastrado no registry de agentes (Epic 5) com endpoint configurado via admin chave/valor

**Given** um trader que digita uma pergunta e envia
**When** a mensagem e enviada ao endpoint do agente
**Then** state e montado e enviado com: userName, experienceYears, riskToleranceLevel, investmentProfile, investmentMode, marketKnowledge e conteudo da noticia (campo news)
**And** resposta do agente e exibida inline com streaming (se suportado pelo endpoint) ou loading indicator
**And** trader pode fazer perguntas de follow-up na mesma conversa
**And** historico da conversa e mantido apenas durante a sessao na pagina (efemero)

**Given** um trader que navega para fora da pagina do artigo
**When** o trader sai da pagina
**Then** historico da conversa e descartado (sem persistencia)

**Given** o agente Klarifeed exibido no dashboard ou em outras areas
**When** o trader clica no agente
**Then** e redirecionado para `/news` (pagina dedicada Klarifeed) — agente conversacional so ativa na pagina do artigo individual

**Given** o endpoint do agente indisponivel
**When** o trader tenta enviar uma pergunta
**Then** mensagem de erro amigavel e exibida
**And** resto da pagina do artigo continua funcional (degradacao graciosa)

**Given** um visitante nao autenticado na pagina publica de um artigo
**When** o visitante clica no campo de pergunta ou tenta interagir com o agente
**Then** modal de cadastro/login e exibido (ex: "Cadastre-se agora para conversar com nossa IA")
**And** agente NAO e acionado — nenhuma chamada ao endpoint
**And** modal inclui CTA para cadastro (checkout.theopencapital.com.br) e link para login

### Story 9.8: SEO e Indexacao Publica dos Artigos Klarifeed

As a plataforma,
I want que os artigos do Klarifeed sejam indexados por motores de busca,
So that visitantes encontrem nosso conteudo via Google e sejam atraidos para a plataforma.

**Acceptance Criteria:**

**Given** um artigo publicado no Klarifeed
**When** um crawler (Googlebot, Bingbot) acessa `/news/:macrotheme/:year/:month/:day/:slugname`
**Then** pagina e renderizada via SSR ou SSG com HTML completo (nao depende de JS client-side para conteudo)
**And** meta tags dinamicas sao geradas por artigo: `<title>` com titulo da noticia, `<meta description>` com primeiro paragrafo (truncado), `<meta og:image>` com thumbnail URL, `<meta og:title>`, `<meta og:type>` article
**And** structured data schema.org `NewsArticle` e incluido com: headline, datePublished, author, image, publisher, articleBody (truncado)
**And** canonical URL aponta para a URL limpa do artigo

**Given** artigos publicados no Klarifeed
**When** o sitemap e solicitado via `/sitemap.xml`
**Then** sitemap XML dinamico inclui todos os artigos com status "published"
**And** cada entry contem: `<loc>` (URL do artigo), `<lastmod>` (published_at), `<changefreq>` daily, `<priority>` 0.7
**And** sitemap inclui tambem paginas estaticas: `/`, `/faq`, `/faq/:slug`
**And** sitemap e atualizado automaticamente quando novos artigos sao publicados

**Given** a pagina do artigo publico
**When** um visitante nao autenticado acessa
**Then** artigo completo e legivel (paragrafos, referencias, thumbnail)
**And** campo do agente conversacional e visivel com placeholder convidativo
**And** ao interagir com o campo, modal de cadastro/login e exibido
**And** `robots.txt` permite indexacao de `/news/*` e `/faq/*`

### Story 9.9: Compartilhamento de Artigos Klarifeed

As a trader ou visitante,
I want compartilhar artigos do Klarifeed nas redes sociais e por link,
So that eu divulgue conteudo relevante e a plataforma ganhe visibilidade organica.

**Acceptance Criteria:**

**Given** um usuario (autenticado ou visitante) na pagina de um artigo
**When** o usuario visualiza o artigo
**Then** botoes de compartilhamento sao exibidos: copiar link, WhatsApp, X (Twitter), LinkedIn
**And** botoes posicionados de forma visivel (topo ou lateral do artigo)

**Given** o usuario clica em "Copiar link"
**When** a acao e executada
**Then** URL publica do artigo (`/news/:macrotheme/:year/:month/:day/:slugname`) e copiada para o clipboard
**And** feedback visual confirma "Link copiado!"

**Given** o usuario clica em "WhatsApp"
**When** a acao e executada
**Then** abre WhatsApp (web ou app) com mensagem pre-preenchida: titulo do artigo + URL publica

**Given** o usuario clica em "X (Twitter)"
**When** a acao e executada
**Then** abre compose do X com texto pre-preenchido: titulo do artigo + URL publica

**Given** o usuario clica em "LinkedIn"
**When** a acao e executada
**Then** abre share do LinkedIn com URL publica do artigo
**And** og:title e og:image (FR77) garantem preview rico no LinkedIn

**Given** os botoes de compartilhamento na pagina
**When** a pagina e renderizada
**Then** compartilhamento funciona tanto para usuarios autenticados quanto visitantes publicos
**And** URLs compartilhadas sao sempre as URLs publicas SEO-friendly (nao URLs internas/autenticadas)

---

## Epic 10: Pluggy Open Finance — Conexao de Investimentos

Trader conecta suas contas de investimento de bancos e corretoras brasileiras via Pluggy Connect Widget (Open Finance). Multiplas instituicoes simultaneas. Dados de posicoes, saldos e transacoes sincronizados diariamente via Cloud Run scheduler + sync manual sob demanda. Dados alimentam o dashboard (carteira vs CDI) e desbloqueiam correlacao com Klarifeed (FR57, FR60). Substitui Epic 6 (Input Nelogica).

### Story 10.1: Backend — Integracao Pluggy API e Gerenciamento de Itens

As a plataforma,
I want integrar com a API Pluggy para autenticacao, criacao e gerenciamento de itens conectados,
So that os traders possam conectar suas contas de investimento de forma segura.

**Acceptance Criteria:**

**Given** a plataforma com client_id e client_secret do Pluggy configurados
**When** o backend inicializa a integracao
**Then** service `pluggy_service.py` encapsula toda comunicacao com a API Pluggy
**And** autenticacao via API key gera access token com renovacao automatica
**And** client_id e client_secret armazenados no Google Secret Manager
**And** endpoint `POST /api/v1/pluggy/connect-token` gera Connect Token para o widget frontend
**And** Connect Token e gerado com escopo do usuario autenticado

**Given** o Pluggy Connect Widget finaliza com sucesso (item criado)
**When** o frontend envia o itemId via `POST /api/v1/pluggy/items`
**Then** backend salva o item na colecao `users/{userId}/pluggy_items/{itemId}` com: itemId, institutionName, status, connectedAt, lastSyncAt
**And** backend dispara sync inicial dos dados de investimentos do item

**Given** um trader com itens conectados
**When** o trader chama `GET /api/v1/pluggy/items`
**Then** endpoint retorna lista de instituicoes conectadas com status de cada uma

**Given** um trader que deseja desconectar uma instituicao
**When** o trader chama `DELETE /api/v1/pluggy/items/{itemId}`
**Then** item e removido na API Pluggy e marcado como desconectado no Firestore
**And** dados historicos sao mantidos (soft-delete do item, dados permanecem)

### Story 10.2: Frontend — Pluggy Connect Widget e Gestao de Conexoes

As a trader,
I want conectar minhas contas de investimento e gerenciar minhas conexoes,
So that a plataforma tenha acesso aos meus dados reais de investimento.

**Acceptance Criteria:**

**Given** um trader autenticado
**When** o trader acessa `/investments/connect` ou secao de conexoes no perfil
**Then** botao "Conectar instituicao" esta disponivel
**And** lista de instituicoes ja conectadas e exibida com: nome, logo, status, data da ultima sincronizacao

**Given** o trader clica em "Conectar instituicao"
**When** o widget Pluggy Connect e carregado
**Then** frontend solicita Connect Token ao backend (`POST /api/v1/pluggy/connect-token`)
**And** widget abre com lista de instituicoes disponiveis (bancos e corretoras)
**And** trader seleciona instituicao, autentica e autoriza compartilhamento
**And** callback `onSuccess` recebe o itemId e envia ao backend
**And** confirmacao visual de conexao bem sucedida e exibida
**And** dados comecam a ser sincronizados automaticamente

**Given** o trader quer conectar mais instituicoes
**When** o trader clica novamente em "Conectar instituicao"
**Then** pode conectar multiplas instituicoes sem limite

**Given** o trader quer desconectar uma instituicao
**When** o trader clica em "Desconectar" na instituicao
**Then** confirmacao e solicitada antes de desconectar
**And** ao confirmar, item e removido e lista atualiza

**Given** o Pluggy Connect Widget falha ou e cancelado
**When** callback `onError` ou `onClose` e disparado
**Then** mensagem amigavel e exibida sem quebrar a pagina

### Story 10.3: Backend — Sync de Investimentos e Transacoes

As a plataforma,
I want sincronizar posicoes de investimento e transacoes dos itens conectados via Pluggy,
So that os dados do trader estejam sempre atualizados.

**Acceptance Criteria:**

**Given** um item conectado com sucesso
**When** o sync e disparado (inicial, diario ou manual)
**Then** backend consulta `GET /investments` na API Pluggy para o itemId
**And** dados de investimentos sao salvos em `users/{userId}/investments/{investmentId}` com: name, type, subtype, balance, quantity, amount, institutionName, lastSyncAt
**And** transacoes sao salvas em `users/{userId}/investment_transactions/{transactionId}` com: investmentId, type (application/withdrawal), amount, date, quantity
**And** campo `lastSyncAt` do item e atualizado

**Given** sync diario automatico
**When** Cloud Run scheduler dispara o job (horario configuravel, ex: 06h)
**Then** job itera sobre todos os itens conectados ativos de todos os usuarios
**And** consulta API Pluggy para cada item e atualiza dados
**And** itens com erro de conexao (token expirado, instituicao indisponivel) sao marcados com status de erro
**And** log estruturado registra resultado do sync por item (sucesso/erro)

**Given** um trader que solicita sync manual
**When** o trader chama `POST /api/v1/pluggy/items/{itemId}/sync`
**Then** backend dispara sync imediato para o item especifico
**And** rate limit de 1 sync manual por item a cada 15 minutos
**And** frontend exibe loading durante o sync e atualiza dados ao concluir

**Given** a API Pluggy indisponivel durante sync
**When** a chamada falha
**Then** retry automatico (max 3 tentativas com backoff)
**And** se todas falham, item marcado com status de erro e log registrado
**And** dados anteriores permanecem disponiveis (degradacao graciosa)

### Story 10.4: Frontend — Dashboard de Investimentos e Carteira

As a trader,
I want visualizar meus investimentos consolidados e acompanhar dia a dia,
So that eu tenha visibilidade completa da minha carteira real.

**Acceptance Criteria:**

**Given** um trader autenticado com investimentos sincronizados
**When** o trader acessa `/investments` ou secao de investimentos no dashboard
**Then** visao consolidada exibe: saldo total, distribuicao por tipo de investimento, evolucao temporal
**And** lista de investimentos por instituicao com: nome, tipo, subtipo, saldo, quantidade
**And** historico de transacoes (aplicacoes e resgates) com filtros por periodo e instituicao
**And** comparativo de performance vs CDI utiliza dados reais do Pluggy (substitui dados do operador)
**And** indicador de ultima sincronizacao com opcao de "Atualizar agora" (sync manual)
**And** dados carregam em < 3s (NFR3)
**And** skeleton loading durante carregamento

**Given** um trader sem instituicoes conectadas
**When** o trader acessa a area de investimentos
**Then** estado vazio convida o trader a conectar sua primeira instituicao
**And** CTA "Conectar meus investimentos" direciona para o widget Pluggy

**Given** um item com status de erro de sincronizacao
**When** o trader visualiza a lista de conexoes
**Then** indicador visual de erro e exibido com mensagem explicativa
**And** opcao de reconectar ou tentar sync novamente

### Story 10.5: Integracao Dashboard Existente e Correlacao Klarifeed

As a trader,
I want que meus dados reais de investimento alimentem o dashboard principal e as noticias do Klarifeed,
So that toda a plataforma reflita minha carteira real.

**Acceptance Criteria:**

**Given** um trader com investimentos sincronizados via Pluggy
**When** o trader acessa o dashboard principal
**Then** secao de performance (Story 2.1) utiliza dados reais de investimento do Pluggy
**And** comparativo carteira vs CDI reflete posicoes e saldos reais
**And** historico de operacoes (Story 2.2) inclui transacoes do Pluggy

**Given** um trader com investimentos sincronizados
**When** o dashboard carrega a secao Klarifeed (Story 9.6)
**Then** correlacao carteira-noticia (FR60) utiliza os tipos/setores dos investimentos reais do trader
**And** noticias no dashboard sao priorizadas com base nos ativos reais da carteira
**And** desbloqueia Story 9.3 (noticias correlacionadas a carteira)

**Given** um trader sem investimentos sincronizados
**When** o dashboard carrega
**Then** secao de performance exibe estado vazio com CTA para conectar investimentos
**And** Klarifeed exibe noticias sem correlacao personalizada (fallback: mais recentes)

---

## Epic 11: Pagina Institucional (Publica)

Pagina publica na raiz (`/`) com foco em credibilidade e informacao. Inspirada no Investing.com. Integra noticias do Klarifeed como vitrine de conteudo. SEO otimizado.

### Story 11.1: Estrutura e Layout da Pagina Institucional

As a visitante,
I want acessar uma pagina institucional que apresente a plataforma de forma profissional,
So that eu entenda o que o produto oferece e ganhe confianca antes de assinar.

**Acceptance Criteria:**

**Given** um visitante (sem login) acessando `/`
**When** a pagina carrega
**Then** pagina publica e renderizada sem exigir autenticacao
**And** layout responsivo com secoes: hero (proposta de valor principal), mercados suportados (B3, indice, cripto), diferenciais da plataforma, como funciona, secao de noticias Klarifeed, CTA para checkout proprio
**And** design inspirado no Investing.com — limpo, credivel, informacional
**And** navegacao com links para FAQ (`/faq`), login (`/login`) e CTA checkout
**And** meta tags SEO configuradas (title, description, og:image, og:title)
**And** First Contentful Paint < 2s
**And** pagina e server-side rendered (SSR) ou static (SSG) para SEO

**Given** a pagina institucional carregada
**When** o visitante visualiza a secao de CTA
**Then** botao direciona para checkout proprio (checkout.theopencapital.com.br)

### Story 11.2: Integracao Klarifeed na Pagina Institucional

As a visitante,
I want ver noticias financeiras recentes na pagina institucional,
So that eu perceba a qualidade do conteudo gerado pela plataforma.

**Acceptance Criteria:**

**Given** um visitante na pagina institucional
**When** a secao de noticias carrega
**Then** ate 3-5 noticias recentes do Klarifeed sao exibidas com: titulo, theme, thumbnail, fonte
**And** noticias sao buscadas via endpoint publico (sem autenticacao) — `GET /api/v1/news/public`
**And** endpoint publico retorna apenas noticias com status "published", campos limitados (sem paragraphs)
**And** cards sao clicaveis e abrem a pagina publica do artigo completo (leitura livre)
**And** na pagina do artigo publico, campo do agente conversacional e visivel mas ao interagir abre modal de cadastro/login
**And** secao carrega de forma assincrona sem bloquear o render da pagina
**And** fallback se nenhuma noticia disponivel: secao oculta graciosamente

---

## Epic 12: FAQ Publico

FAQ publico com conteudo em Markdown versionado no repositorio. Cada categoria com URL propria para tracking.

### Story 12.1: Estrutura do FAQ e Renderizacao de Markdown

As a visitante ou usuario,
I want acessar um FAQ organizado por categorias com URLs individuais,
So that eu encontre respostas rapidas e a plataforma possa trackear quais categorias sao mais acessadas.

**Acceptance Criteria:**

**Given** um visitante acessando `/faq`
**When** a pagina carrega
**Then** pagina publica exibe lista de 9 categorias com titulo e descricao breve
**And** cada categoria e um link para `/faq/:slug`
**And** slugs das categorias: `cancelamento-e-reembolso`, `pagamento-e-cobranca`, `meu-plano`, `primeiros-passos`, `programa-de-indicacao`, `quem-somos`, `area-do-assinante`, `dados-e-seguranca`, `privacidade-e-lgpd`

**Given** um visitante acessando `/faq/:slug` (ex: `/faq/cancelamento-e-reembolso`)
**When** a pagina carrega
**Then** conteudo da categoria e renderizado a partir de arquivo Markdown localizado no repositorio (ex: `content/faq/cancelamento-e-reembolso.md`)
**And** Markdown e convertido para HTML com formatacao adequada (titulos, listas, links, negrito)
**And** navegacao lateral ou breadcrumb permite voltar ao indice e navegar entre categorias
**And** meta tags SEO configuradas por categoria (title, description)
**And** pagina e SSR/SSG para SEO

**Given** um slug invalido
**When** o visitante acessa `/faq/:slug-inexistente`
**Then** pagina 404 e exibida com link para o indice do FAQ

### Story 12.2: Conteudo Markdown e Estrutura de Arquivos

As a equipe,
I want que o conteudo do FAQ seja versionado em arquivos Markdown no repositorio,
So that mudancas passem por review e estejam sempre sincronizadas com o deploy.

**Acceptance Criteria:**

**Given** a estrutura do repositorio
**When** os arquivos de FAQ sao criados
**Then** diretorio `content/faq/` contem um arquivo `.md` por categoria:
  - `cancelamento-e-reembolso.md`
  - `pagamento-e-cobranca.md`
  - `meu-plano.md`
  - `primeiros-passos.md`
  - `programa-de-indicacao.md`
  - `quem-somos.md`
  - `area-do-assinante.md`
  - `dados-e-seguranca.md`
  - `privacidade-e-lgpd.md`
**And** cada arquivo contem frontmatter com: title, slug, description, order (para ordenacao no indice)
**And** conteudo e escrito em Markdown padrao com perguntas como headings (`##`) e respostas como paragrafos
**And** alteracoes no conteudo seguem o fluxo normal de git (branch, review, merge)
**And** build do frontend processa os arquivos MD em tempo de build (SSG) ou em runtime (SSR)

---

## Epic 14: Checkout & Billing (Modulo Independente)

Modulo independente de checkout em subdominio proprio (`checkout.theopencapital.com.br`). Vitrine publica de produtos, fluxo de cadastro + pagamento via Pagar.me (Pix, credito a vista com desconto, parcelado ate 12x), confirmacao de pedido. Deploy independente no Cloud Run. Backend compartilha API existente.

### Story 14.1: Setup do Modulo Checkout (Frontend)

As a visitante,
I want acessar checkout.theopencapital.com.br e ver os produtos disponiveis,
So that eu escolha o produto que quero comprar.

**Acceptance Criteria:**

**Given** o modulo checkout
**When** o setup e executado
**Then** workspace `checkout/` existe no monorepo com Next.js 16, TypeScript, Tailwind CSS 4, shadcn/ui
**And** Dockerfile existe para build independente
**And** pipeline CI/CD (GitHub Actions) faz build e deploy no Cloud Run
**And** dominio `checkout.theopencapital.com.br` configurado com HTTPS
**And** pagina inicial (/) exibe lista de produtos ativos buscados via `GET /api/v1/checkout/products`
**And** cada produto exibe: imagem, titulo, descricao curta, preco a vista, preco parcelado, CTA "Assinar"
**And** pagina e SSR para SEO e performance
**And** design responsivo (mobile-first para conversao)

### Story 14.2: Pagina de Cadastro do Checkout

As a visitante que escolheu um produto,
I want preencher meus dados pessoais para criar minha conta,
So that eu possa prosseguir para o pagamento.

**Acceptance Criteria:**

**Given** um visitante em `/[product-slug]/cadastro`
**When** a pagina carrega
**Then** formulario exibe campos: nome completo, email, senha, confirmar senha, CPF, telefone, data de nascimento
**And** secao de endereco: CEP (com auto-preenchimento via ViaCEP), rua, numero, complemento, bairro, cidade, estado
**And** checkbox de aceite de termos de uso (obrigatorio)
**And** checkbox de aceite de notificacoes (opcional)
**And** validacao client-side: email valido, CPF valido (11 digitos), CEP valido (8 digitos), senhas coincidem, campos obrigatorios
**And** ao submeter, `POST /api/v1/checkout/register` cria usuario no Firebase Auth e perfil no Firestore
**And** se email ja existe, exibe mensagem e oferece opcao de login
**And** apos registro bem-sucedido, redireciona para `/[product-slug]/pagamento`

**Given** um usuario ja cadastrado que faz login
**When** o login e bem-sucedido
**Then** dados do perfil sao pre-preenchidos no formulario (nome, email, CPF, endereco)
**And** usuario pode atualizar dados antes de prosseguir

### Story 14.3: Pagina de Pagamento (Pagar.me)

As a usuario cadastrado,
I want escolher minha forma de pagamento e concluir a compra,
So that meu acesso a plataforma seja ativado.

**Acceptance Criteria:**

**Given** um usuario autenticado em `/[product-slug]/pagamento`
**When** a pagina carrega
**Then** resumo do produto e exibido: nome, descricao, preco
**And** opcoes de pagamento: Pix (a vista), Cartao de Credito a vista com desconto, Parcelado ate 12x
**And** ao selecionar forma de pagamento, preco e atualizado (a vista vs parcelado)

**Given** o usuario seleciona Pix
**When** `POST /api/v1/checkout/create-order` e chamado com payment_method=pix
**Then** QR code Pix e exibido para pagamento (retornado pela Pagar.me Orders API)
**And** pagina aguarda confirmacao via polling ou webhook redirect
**And** timeout de 30 minutos para pagamento Pix

**Given** o usuario seleciona Cartao de Credito
**When** `POST /api/v1/checkout/create-order` e chamado com payment_method=credit_card
**Then** formulario proprio de cartao (checkout transparente Pagar.me) e renderizado: numero, validade, CVV, nome
**And** usuario pode selecionar a vista (1x com desconto) ou parcelado (ate 12x)
**And** dados do cartao sao tokenizados via Pagar.me encryption key
**And** ao confirmar, Pagar.me processa pagamento

**Given** pagamento processado com sucesso
**When** webhook order.paid e recebido
**Then** order status atualizado para "paid"
**And** custom claims do usuario atualizados: subscription=active, expires_at=+365 dias
**And** email de boas-vindas disparado via SendGrid
**And** usuario redirecionado para `/[product-slug]/confirmacao`

### Story 14.4: Pagina de Confirmacao

As a usuario que completou o pagamento,
I want ver a confirmacao do meu pedido,
So that eu tenha certeza de que minha compra foi processada.

**Acceptance Criteria:**

**Given** um usuario em `/[product-slug]/confirmacao`
**When** a pagina carrega
**Then** exibe mensagem de sucesso com: nome do produto, valor pago, forma de pagamento, numero do pedido
**And** CTA "Acessar a Plataforma" redireciona para o app principal (login automatico ou redirect para /login)
**And** informacao de que email de boas-vindas foi enviado

**Given** pagamento pendente ou falho
**When** o usuario tenta acessar a confirmacao
**Then** exibe status do pedido e opcao de tentar novamente

### Story 14.5: Webhooks Pagar.me e Provisionamento

As a plataforma,
I want processar webhooks do Pagar.me automaticamente,
So that acessos sejam provisionados e revogados corretamente.

**Acceptance Criteria:**

**Given** webhook `order.paid` recebido em `POST /api/v1/webhooks/pagarme`
**When** a assinatura HMAC-SHA256 do webhook e validada
**Then** order e atualizada para status "paid" com paid_at
**And** custom claims do usuario: `{role: "trader", subscription: "active", subscription_expires_at: +365d}`
**And** perfil do usuario atualizado: subscription_status=active
**And** email de boas-vindas disparado via SendGrid
**And** email de confirmacao de pagamento disparado via SendGrid (nome produto, valor, forma pagamento, numero pedido)
**And** processamento e idempotente (webhook_events collection previne duplicatas)

**Given** webhook `order.canceled`
**When** recebido e validado
**Then** order atualizada para status "canceled"

**Given** webhook `charge.refunded`
**When** recebido e validado
**Then** order atualizada para status "refunded"
**And** custom claims atualizados: subscription=cancelled
**And** perfil atualizado: subscription_status=cancelled

**Given** webhook com assinatura HMAC invalida
**When** o endpoint recebe o request
**Then** retorna 401 e nao processa

### Story 14.6: Integracao Checkout com Catalogo de Produtos

As a visitante,
I want que os precos e detalhes dos produtos sejam sempre atualizados,
So that eu veja informacoes corretas no checkout.

**Acceptance Criteria:**

**Given** admin ativou um produto no painel (Story 7.4)
**When** visitante acessa checkout.theopencapital.com.br
**Then** produto aparece na vitrine com dados atualizados

**Given** admin desativou um produto
**When** visitante tenta acessar `/[product-slug]/cadastro`
**Then** exibe mensagem "Produto indisponivel" e redireciona para vitrine

**Given** admin alterou preco de um produto
**When** visitante acessa pagina de pagamento
**Then** Order Pagar.me e criado com preco atual do catalogo (nao hardcoded)
**And** endpoint `GET /api/v1/checkout/products/{slug}` retorna dados atualizados
