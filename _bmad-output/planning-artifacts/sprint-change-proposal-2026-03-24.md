# Sprint Change Proposal - Migracao Hotmart para Stripe Checkout Proprio

**Data:** 2026-03-24
**Autor:** Alex (facilitado por agente PM — John)
**Status:** Aprovado
**Classificacao de Escopo:** MAJOR

---

## 1. Issue Summary

### Trigger
- Decisao estrategica do fundador: migrar 100% do billing de Hotmart para Stripe com checkout proprio.
- Contexto: backend do checkout ja parcialmente implementado na branch `checkout` (stripe_service.py, checkout_router.py, schemas). Frontend nao iniciado.

### Core Problem
- O PRD, Architecture, Epics e UX assumem Hotmart como plataforma de billing externa. Todas as referencias a provisionamento, revogacao, webhooks, KYC e CTA de compra estao acopladas ao Hotmart.
- A decisao implica:
  1. **Modulo independente** de checkout em subdominio proprio (`checkout.theopencapital.com.br`) com deploy separado
  2. **Catalogo de produtos** gerenciado no admin (preco, formas de pagamento, status)
  3. **Checkout proprio** com fluxo: vitrine → cadastro → pagamento (Stripe) → confirmacao
  4. **Deprecacao total** do Hotmart — nenhum webhook, nenhuma dependencia

### Evidence
- Codigo existente na branch `checkout`:
  - `backend/app/services/stripe_service.py` — servico completo com registro, PaymentIntent (Pix/cartao 1x/12x), webhooks Stripe (succeeded, failed, refunded), idempotencia
  - `backend/app/api/v1/checkout_router.py` — 5 endpoints REST
  - `backend/app/schemas/checkout.py` — schemas Pydantic com validacao CPF/CEP
- Frontend do checkout: **nao existe** (apenas cache .next)
- PRD classifica billing como `Hotmart (externo)` em 15+ referencias
- Story 1.4 (Webhooks Hotmart) esta em status `review`
- Nenhum artefato de planejamento documenta a mudanca para Stripe

---

## 2. Impact Analysis

### 2.1 Epic Impact

#### Epic 1: Fundacao, Autenticacao & Onboarding
Status: `afetada diretamente`

Impacto por story:
- **Story 1.4 (Webhooks Hotmart)**: `DEPRECATED` — substituida integralmente pelo fluxo de checkout Stripe. Webhooks Hotmart deixam de existir. Webhooks Stripe (payment_intent.succeeded, payment_intent.payment_failed, charge.refunded) ja implementados no stripe_service.py
- **Story 1.8 (Email Boas-Vindas ActiveCampaign)**: `AJUSTE` — trigger muda de "webhook Hotmart processado" para "pagamento Stripe confirmado (payment_intent.succeeded)". O email de boas-vindas ja esta sendo disparado no webhook handler do Stripe
- **Story 1.3 (Auth Firebase e RBAC)**: `AJUSTE MENOR` — remover referencia a "subscription cancelada via Hotmart". Cancelamento agora via admin ou webhook Stripe (charge.refunded)
- **Stories 1.1, 1.2, 1.5, 1.6, 1.7, 1.9**: sem impacto

#### Epic 7: Painel Administrativo & Metricas
Status: `afetada — nova story necessaria`

- **Nova Story 7.4: CRUD de Produtos** — admin cadastra, edita, ativa/desativa produtos com: nome, slug, descricao, imagem, preco a vista, preco parcelado, parcelas, formas de pagamento habilitadas (pix, cartao), status (ativo/inativo)
- **Story 7.1 (Metricas)**: `AJUSTE` — MRR passa a ser calculado a partir de orders/subscriptions no Firestore (nao mais Hotmart)
- **Story 7.2 (Gestao de Usuarios)**: `AJUSTE MENOR` — referencia a "assinatura Hotmart" muda para "subscription Stripe"

#### Epic 11: Pagina Institucional (Publica)
Status: `afetada`

- **Story 11.1**: `AJUSTE` — CTA muda de "link de compra no Hotmart (externo)" para "link para checkout.theopencapital.com.br/[product-slug]"
- **Story 11.2**: sem impacto

#### Novo Epic 14: Checkout & Billing (Modulo Independente)
Status: `novo epic necessario`

Modulo independente de checkout com:
- Aplicacao frontend propria (Next.js, SSR/SSG, SEO, publico)
- Backend proprio (FastAPI, compartilha Firebase Auth/Firestore)
- Deploy independente no Cloud Run
- Subdominio: `checkout.theopencapital.com.br`
- Integracao Stripe (Pix + cartao com parcelas)

**FRs novos propostos:**
- FR80: Vitrine publica de produtos em `checkout.theopencapital.com.br` com listagem de produtos ativos, imagem, titulo, preco e detalhes
- FR81: Fluxo de checkout em 3 etapas: cadastro (`/[product-slug]/cadastro`), pagamento (`/[product-slug]/pagamento`), confirmacao (`/[product-slug]/confirmacao`)
- FR82: Registro de usuario no checkout com: nome, email, senha, CPF, telefone, data de nascimento, endereco completo, aceite de termos
- FR83: Pagamento via Stripe com suporte a Pix (a vista) e cartao de credito (a vista ou 12x)
- FR84: Webhook Stripe processa payment_intent.succeeded (provisiona acesso), payment_intent.payment_failed (marca falha), charge.refunded (revoga acesso)
- FR85: Catalogo de produtos no Firestore com CRUD administrativo: nome, slug, descricao, imagem, precos, formas de pagamento, status
- FR86: Checkout busca dados do produto dinamicamente do catalogo (preco nao hardcoded)
- FR87: Order tracking — pedido criado com status pending, atualizado para paid/failed/refunded via webhook

#### Outros epicos
- **Epic 2 (Dashboard)**: sem impacto direto
- **Epic 3 (Educacao)**: sem impacto
- **Epic 4 (Gamificacao)**: sem impacto
- **Epic 5 (Agentes)**: sem impacto
- **Epic 8 (LGPD)**: sem impacto (LGPD aplica-se igualmente)
- **Epic 9 (Klarifeed)**: sem impacto
- **Epic 10 (Pluggy)**: sem impacto
- **Epic 12 (FAQ)**: `AJUSTE MENOR` — categoria "Pagamento e Cobranca" deve referenciar Stripe/checkout proprio em vez de Hotmart
- **Epic 13 (PWA)**: sem impacto

### 2.2 Artifact Conflicts

#### PRD
Conflitos identificados (15+ referencias a Hotmart):

| Secao | Conflito |
|-------|----------|
| Classification | `Billing: Hotmart (externo)` |
| Executive Summary | `assinatura de R$ 299/mes via Hotmart` |
| MVP Capabilities #1 | `provisionamento via webhooks Hotmart` |
| Success Criteria | `Hotmart: Webhooks funcionando com < 5min` |
| Measurable Outcomes | `MRR: Hotmart + analytics` |
| User Journeys (Lucas) | `Paga R$ 299 no Hotmart` |
| User Journeys (Carla) | `Paga no Hotmart` |
| User Journeys (Admin) | Sem referencia a catalogo de produtos proprio |
| Integration Requirements | `Hotmart: Webhooks compra/cancelamento/vencimento` |
| FR1 | `Conta criada via webhook de compra do Hotmart` |
| FR3 | `Acesso revogado via webhook cancelamento/vencimento` |
| FR63 | `webhook Hotmart` como trigger |
| FR73 | `CTA para aquisicao via Hotmart` |
| Security | `Webhooks Hotmart: validacao de assinatura` |
| Risk Analysis | `Integracao Hotmart (3 webhooks)` |
| Compliance | `KYC delegado ao Hotmart` |

Impacto: Substituicao sistematica de todas as referencias Hotmart por Stripe/checkout proprio. Adicao de FRs novos (FR80-FR87). Atualizacao de Integration Requirements.

#### Architecture
Conflitos identificados:

| Area | Conflito |
|------|----------|
| Requirements Overview | `Hotmart webhooks (FR1-FR6)` |
| Technical Constraints | `Hotmart: Billing 100% externo` |
| Cross-Cutting Concerns | `dados fluem de Hotmart` |
| Starter Template | Monorepo 2 workspaces → precisa contemplar 3o workspace (checkout) ou repo separado |
| CI/CD | Pipeline nao contempla deploy do checkout |
| Secrets | `Hotmart keys` → `Stripe keys` |
| Infrastructure | Sem Cloud Run service para checkout |

Impacto: Adicao do modulo checkout como 3o workspace ou repositorio separado. Nova dependencia: Stripe API. Remocao de Hotmart como dependencia. Novo Cloud Run service para checkout.

#### UX Design
Conflitos identificados:

| Area | Conflito |
|------|----------|
| User Journeys | Ausencia total de fluxo de checkout/compra |
| Platform Strategy | Checkout como aplicacao publica nao contemplada |
| Components | Nenhum componente de checkout definido |

Impacto: Novo fluxo UX necessario para: vitrine de produtos, formulario de cadastro, pagina de pagamento (Stripe Elements), pagina de confirmacao. Tudo publico, responsivo, otimizado para conversao.

#### Epics
Conflitos identificados:

| Area | Conflito |
|------|----------|
| Epic 1 Description | `cadastrar via Hotmart` |
| Story 1.4 | Inteira dedicada a webhooks Hotmart |
| Story 1.8 | Trigger referencia Hotmart |
| NFR13 | `Webhooks Hotmart — validacao de assinatura HMAC` |
| FR Coverage Map | FR1 e FR3 referenciam Hotmart |
| Additional Requirements | `Hotmart keys` em secrets |

#### Artefatos Secundarios

| Artefato | Impacto |
|----------|---------|
| CI/CD pipelines | Novo pipeline para checkout (build, test, deploy Cloud Run) |
| Infrastructure | Novo `infra/cloud-run/checkout-service.yaml` |
| Secrets | Adicionar Stripe Secret Key e Webhook Signing Secret no Secret Manager |
| Story files | `1-4-webhooks-hotmart-provisionamento-e-revogacao.md` → marcar deprecated |
| sprint-status.yaml | Adicionar Epic 14, deprecar Story 1.4 |
| FAQ content | `pagamento-e-cobranca.md` precisa referenciar checkout proprio |

### 2.3 Path Forward Evaluation

#### Option 1: Direct Adjustment
Viabilidade: `Sim`

- Descricao: Deprecar Story 1.4, ajustar stories afetadas, criar Epic 14 (Checkout), adicionar Story 7.4 (CRUD Produtos), atualizar PRD/Architecture/UX/Epics
- Effort: `High` (novo epic com ~6 stories + atualizacao sistematica de artefatos)
- Risk: `Low-Medium` (backend ja parcialmente implementado, Stripe e bem documentado, decisao clara)

Vantagens:
- Backend ja tem base solida (stripe_service.py funcional)
- Decisao clara e definitiva do fundador
- Stripe e mais flexivel que Hotmart (pricing dinamico, multiplos produtos, analytics)
- Independencia total do billing

#### Option 2: Potential Rollback
Viabilidade: `Nao`

- Motivo: Nao ha o que reverter — a decisao e estrategica e o codigo Stripe ja existe como avanco

#### Option 3: PRD MVP Review
Viabilidade: `Nao`

- Motivo: Nao ha reducao de escopo — ha substituicao de provider de billing e adicao de funcionalidade (checkout proprio + catalogo)

#### Recommended Path
Selecionado: `Option 1 — Direct Adjustment`

Rationale:
- Decisao inequivoca do fundador
- Backend ja parcialmente implementado
- Nao afeta o core do produto (agentes, educacao, gamificacao, Klarifeed)
- Stripe oferece mais controle e flexibilidade
- Modulo independente isola risco e permite ciclo de release proprio

---

## 3. Recommended Approach

### Decisoes Estruturais

1. **Checkout como 3o workspace no monorepo** (recomendado sobre repo separado):
   - Compartilha tipos TypeScript, configs Firebase e utilidades
   - Deploy independente via pipeline proprio
   - Reduz duplicacao de configuracao
   - Estrutura: `checkout/` ao lado de `frontend/` e `backend/`

2. **Backend do checkout dentro do backend existente** (recomendado):
   - Endpoints de checkout ja existem em `backend/app/api/v1/checkout_router.py`
   - Webhooks Stripe ja implementados no `stripe_service.py`
   - Evita duplicar Firebase Admin SDK, Firestore client, auth service
   - Checkout frontend consome a mesma API backend

3. **Catalogo de produtos no Firestore**:
   - Colecao `products/{productId}` com schema: name, slug, description, image_url, price_cash_cents, price_installment_total_cents, installments, payment_methods[], status, created_at, updated_at
   - CRUD via admin panel (Epic 7)
   - Checkout busca produto por slug via endpoint publico

4. **Stripe como unica plataforma de billing**:
   - PaymentIntent API (nao Checkout Session) — mais controle sobre UX
   - Suporte a Pix e cartao (1x ou 12x)
   - Webhooks: payment_intent.succeeded, payment_intent.payment_failed, charge.refunded
   - Webhook signing secret para validacao

### Diretrizes de Arquitetura do Checkout

- Frontend: Next.js (SSR para SEO), publico (sem auth obrigatorio), responsivo, otimizado para conversao
- Rota base: `checkout.theopencapital.com.br`
- Paginas: `/` (vitrine), `/[slug]/cadastro`, `/[slug]/pagamento`, `/[slug]/confirmacao`
- Stripe Elements para formulario de cartao (PCI compliance)
- ViaCEP para preenchimento automatico de endereco
- Backend: reutiliza o backend existente em `/api/v1/checkout/*`
- Auth: usuario e criado durante o cadastro (Firebase Auth), login opcional para usuarios existentes

---

## 4. Detailed Change Proposals

### 4.1 Stories / Epics

#### Story 1.4
Section: `Status`

OLD:
```md
### Story 1.4: Webhooks Hotmart - Provisionamento e Revogacao

As a comprador no Hotmart,
I want que minha conta seja criada automaticamente ao comprar e revogada ao cancelar,
So that eu tenha acesso imediato apos pagamento e perca acesso ao cancelar.
```

NEW:
```md
### Story 1.4: ~~Webhooks Hotmart - Provisionamento e Revogacao~~ (DEPRECATED)

**Status:** DEPRECATED — Substituida por Epic 14 (Checkout & Billing com Stripe).
Provisionamento agora via checkout proprio com Stripe. Revogacao via webhook charge.refunded ou acao administrativa.
```

Rationale:
- Hotmart deixa de existir como plataforma de billing
- Toda a funcionalidade de provisionamento migrou para o Stripe checkout

#### Story 1.8
Section: `Acceptance Criteria`

OLD:
```md
As a novo usuario que comprou via Hotmart,
I want receber um email de boas-vindas com minhas credenciais de acesso,
So that eu saiba como acessar a plataforma imediatamente apos a compra.

**Given** webhook de compra do Hotmart processado com sucesso (Story 1.4)
```

NEW:
```md
As a novo usuario que completou o checkout com pagamento confirmado,
I want receber um email de boas-vindas com minhas credenciais de acesso,
So that eu saiba como acessar a plataforma imediatamente apos a compra.

**Given** pagamento confirmado via webhook Stripe payment_intent.succeeded (Epic 14)
```

Rationale:
- Trigger muda de webhook Hotmart para webhook Stripe
- Funcionalidade permanece identica

#### Nova Story 7.4: CRUD de Produtos
Section: `New Story`

NEW:
```md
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
```

Rationale:
- Catalogo de produtos e pre-requisito para checkout dinamico
- Preco deixa de ser hardcoded no backend

#### Novo Epic 14: Checkout & Billing
Section: `New Epic`

NEW:
```md
### Epic 14: Checkout & Billing (Modulo Independente)

Modulo independente de checkout em subdominio proprio (`checkout.theopencapital.com.br`). Vitrine publica de produtos, fluxo de cadastro + pagamento via Stripe (Pix e cartao), confirmacao de pedido. Deploy independente no Cloud Run. Backend compartilha API existente.

**FRs cobertos:** FR80, FR81, FR82, FR83, FR84, FR85, FR86, FR87

#### Story 14.1: Setup do Modulo Checkout (Frontend)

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

#### Story 14.2: Pagina de Cadastro do Checkout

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

#### Story 14.3: Pagina de Pagamento (Stripe)

As a usuario cadastrado,
I want escolher minha forma de pagamento e concluir a compra,
So that meu acesso a plataforma seja ativado.

**Acceptance Criteria:**

**Given** um usuario autenticado em `/[product-slug]/pagamento`
**When** a pagina carrega
**Then** resumo do produto e exibido: nome, descricao, preco
**And** opcoes de pagamento: Pix (a vista) e Cartao de Credito (a vista ou 12x)
**And** ao selecionar forma de pagamento, preco e atualizado (a vista vs parcelado)

**Given** o usuario seleciona Pix
**When** `POST /api/v1/checkout/create-payment-intent` e chamado com payment_method=pix
**Then** QR code Pix e exibido para pagamento
**And** pagina aguarda confirmacao via polling ou webhook redirect
**And** timeout de 30 minutos para pagamento Pix

**Given** o usuario seleciona Cartao de Credito
**When** `POST /api/v1/checkout/create-payment-intent` e chamado com payment_method=card
**Then** Stripe Elements renderiza formulario de cartao (PCI compliant)
**And** usuario pode selecionar a vista (1x) ou parcelado (12x)
**And** ao confirmar, Stripe processa pagamento

**Given** pagamento processado com sucesso
**When** webhook payment_intent.succeeded e recebido
**Then** order status atualizado para "paid"
**And** custom claims do usuario atualizados: subscription=active, expires_at=+365 dias
**And** email de boas-vindas disparado via ActiveCampaign
**And** usuario redirecionado para `/[product-slug]/confirmacao`

#### Story 14.4: Pagina de Confirmacao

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

#### Story 14.5: Webhooks Stripe e Provisionamento

As a plataforma,
I want processar webhooks do Stripe automaticamente,
So that acessos sejam provisionados e revogados corretamente.

**Acceptance Criteria:**

**Given** webhook `payment_intent.succeeded` recebido em `POST /api/v1/checkout/webhooks/stripe`
**When** a assinatura do webhook e validada
**Then** order e atualizada para status "paid" com paid_at
**And** custom claims do usuario: `{role: "trader", subscription: "active", subscription_expires_at: +365d}`
**And** perfil do usuario atualizado: subscription_status=active
**And** email de boas-vindas disparado
**And** processamento e idempotente (webhook_events collection previne duplicatas)

**Given** webhook `payment_intent.payment_failed`
**When** recebido e validado
**Then** order atualizada para status "failed"

**Given** webhook `charge.refunded`
**When** recebido e validado
**Then** order atualizada para status "refunded"
**And** custom claims atualizados: subscription=cancelled
**And** perfil atualizado: subscription_status=cancelled

**Given** webhook com assinatura invalida
**When** o endpoint recebe o request
**Then** retorna 401 e nao processa

#### Story 14.6: Integracao Checkout com Catalogo de Produtos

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
**Then** PaymentIntent e criado com preco atual do catalogo (nao hardcoded)
**And** endpoint `GET /api/v1/checkout/products/{slug}` retorna dados atualizados
```

Rationale:
- Modulo completo e independente para checkout
- 6 stories cobrem todo o fluxo: setup, cadastro, pagamento, confirmacao, webhooks, integracao catalogo

### 4.2 PRD

#### PRD - Classification
Section: `Project Classification`

OLD:
```md
| Billing | Hotmart (externo) — webhooks compra/cancelamento/vencimento |
```

NEW:
```md
| Billing | Stripe (checkout proprio) — modulo independente em subdominio, PaymentIntent API, webhooks payment/refund |
```

#### PRD - Executive Summary
Section: `Executive Summary`

OLD:
```md
Modelo B2C com assinatura de R$ 299/mês via Hotmart.
```

NEW:
```md
Modelo B2C com assinatura via checkout proprio (Stripe) em subdominio dedicado. Catalogo de produtos gerenciado no admin.
```

#### PRD - MVP Capabilities #1
Section: `Capabilities do MVP`

OLD:
```md
1. **Plataforma SPA** com autenticação via Firebase Auth + provisionamento via webhooks Hotmart (compra/cancelamento/vencimento)
```

NEW:
```md
1. **Plataforma SPA** com autenticação via Firebase Auth + provisionamento via checkout proprio com Stripe (pagamento/cancelamento/reembolso)
```

#### PRD - Success Criteria
Section: `Technical Success`

OLD:
```md
- **Hotmart:** Webhooks funcionando com < 5min de latência para provisionamento
```

NEW:
```md
- **Stripe:** Webhooks processados com < 1min de latência para provisionamento. Checkout disponível com uptime 99.9%
```

#### PRD - Measurable Outcomes
Section: `Measurable Outcomes`

OLD:
```md
| MRR | R$ 5M | Acelerado | Hotmart + analytics |
```

NEW:
```md
| MRR | R$ 5M | Acelerado | Stripe Dashboard + admin analytics |
```

#### PRD - User Journeys
Section: `Lucas e Carla`

OLD:
```md
Paga R$ 299 no Hotmart.
```

NEW:
```md
Acessa checkout.theopencapital.com.br, escolhe o produto, preenche cadastro e paga via Stripe (Pix ou cartao).
```

#### PRD - FR1
Section: `Functional Requirements / Onboarding`

OLD:
```md
- FR1: Conta criada automaticamente via webhook de compra do Hotmart
```

NEW:
```md
- FR1: Conta criada durante o fluxo de checkout proprio (registro + pagamento via Stripe)
```

#### PRD - FR3
Section: `Functional Requirements / Onboarding`

OLD:
```md
- FR3: Acesso revogado automaticamente via webhook cancelamento/vencimento
```

NEW:
```md
- FR3: Acesso revogado via webhook Stripe charge.refunded ou acao administrativa. Expiracao automatica por subscription_expires_at
```

#### PRD - FR63
Section: `Functional Requirements / Onboarding`

OLD:
```md
- FR63: Email de boas-vindas enviado via ActiveCampaign com credenciais de acesso (email + senha temporária) no momento da criação da conta via webhook Hotmart
```

NEW:
```md
- FR63: Email de boas-vindas enviado via ActiveCampaign com credenciais de acesso apos confirmacao de pagamento via Stripe (webhook payment_intent.succeeded)
```

#### PRD - FR73
Section: `Functional Requirements / Pagina Institucional`

OLD:
```md
- FR73: Página institucional inclui seções informacionais sobre a plataforma, mercados suportados, diferenciais e CTA para aquisição via Hotmart
```

NEW:
```md
- FR73: Pagina institucional inclui secoes informacionais sobre a plataforma, mercados suportados, diferenciais e CTA para checkout proprio (checkout.theopencapital.com.br)
```

#### PRD - New FRs
Section: `Functional Requirements`

NEW:
```md
### Checkout & Billing (Modulo Independente)

- FR80: Vitrine publica de produtos em subdominio dedicado com listagem de produtos ativos
- FR81: Fluxo de checkout em 3 etapas: cadastro, pagamento, confirmacao
- FR82: Registro de usuario no checkout com dados pessoais, endereco e aceite de termos
- FR83: Pagamento via Stripe com suporte a Pix e cartao de credito (a vista ou parcelado)
- FR84: Webhooks Stripe para provisionamento (succeeded), falha (failed) e revogacao (refunded) com idempotencia
- FR85: Catalogo de produtos no Firestore com CRUD administrativo
- FR86: Checkout busca dados do produto dinamicamente do catalogo
- FR87: Order tracking com status pending/paid/failed/refunded
```

#### PRD - Integration Requirements
Section: `Integration Requirements`

OLD:
```md
| Hotmart | Webhooks compra/cancelamento/vencimento → provisionamento e revogação. KYC delegado. Validação de assinatura |
```

NEW:
```md
| ~~Hotmart~~ | ~~DEPRECATED — substituido por Stripe~~ |
| Stripe | Checkout proprio via PaymentIntent API. Pix e cartao (1x/12x). Webhooks: payment_intent.succeeded, payment_intent.payment_failed, charge.refunded. Webhook signing secret para validacao. Stripe Elements para PCI compliance |
```

#### PRD - Security
Section: `Security`

OLD:
```md
- **Webhooks Hotmart:** Validação de assinatura para prevenir falsificação
```

NEW:
```md
- **Webhooks Stripe:** Validacao de webhook signing secret para prevenir falsificacao
```

#### PRD - Risk Analysis
Section: `Technical Risks`

OLD:
```md
| Integração Hotmart (3 webhooks) | Baixa | Alto | Webhooks padrão Hotmart, bem documentados. Retry automático + monitoramento |
```

NEW:
```md
| Integracao Stripe (checkout + webhooks) | Baixa | Alto | Stripe API madura, SDKs oficiais Python/JS. Webhook retry automatico. PCI compliance via Stripe Elements |
```

#### PRD - Compliance
Section: `Compliance`

OLD:
```md
- **Cripto (BC/CVM):** KYC delegado ao Hotmart.
```

NEW:
```md
- **Cripto (BC/CVM):** KYC proprio via formulario de cadastro (CPF, dados pessoais). Plataforma faz recomendacoes apenas — sem custodia de criptoativos
```

### 4.3 Architecture

#### Architecture - Technical Constraints
Section: `Technical Constraints & Dependencies`

OLD:
```md
- **Hotmart:** Billing 100% externo — plataforma depende de webhooks para provisionamento. Sem Hotmart, sem acesso
```

NEW:
```md
- **Stripe:** Billing proprio via checkout em subdominio dedicado. PaymentIntent API para Pix e cartao. Webhooks para lifecycle de pagamento (succeeded, failed, refunded). Stripe Elements para PCI compliance
```

#### Architecture - Starter Template
Section: `Starter Template`

OLD:
```md
Full-stack split (Next.js frontend + FastAPI backend) baseado nos requisitos do projeto
```

NEW:
```md
Full-stack split com 3 frontends: app principal (Next.js, autenticado), checkout (Next.js, publico, subdominio), admin (dentro do app principal). Backend unico (FastAPI) serve todos os frontends. Checkout frontend tem deploy independente no Cloud Run.
```

#### Architecture - Infrastructure
Section: `CI/CD e Cloud Run`

ADD:
```md
- Cloud Run service `checkout-frontend`: Next.js SSR, subdominio checkout.theopencapital.com.br, HTTPS, auto-scaling
- GitHub Action `checkout-ci-cd.yml`: lint, build, Docker build, deploy Cloud Run
- Secrets: STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET no Google Secret Manager
```

### 4.4 UX Design

#### UX - Platform Strategy
Section: `Platform Strategy`

ADD:
```md
| Checkout | Aplicacao publica em subdominio. Mobile-first para conversao. SSR para SEO. Sem auth obrigatorio na vitrine |
```

#### UX - New Flow: Checkout
Section: `New Flow`

ADD:
```md
### Fluxo de Checkout (Publico)

**Vitrine** (`checkout.theopencapital.com.br/`):
- Cards de produtos ativos com imagem, titulo, preco a vista, preco parcelado, CTA "Assinar"
- Design clean, focado em conversao, mobile-first
- SEO otimizado (SSR, meta tags)

**Cadastro** (`/[product-slug]/cadastro`):
- Stepper visual: 1. Cadastro → 2. Pagamento → 3. Confirmacao
- Formulario em duas secoes: dados pessoais + endereco
- Auto-preenchimento CEP via ViaCEP
- Login inline para usuarios existentes
- Validacao client-side em tempo real

**Pagamento** (`/[product-slug]/pagamento`):
- Resumo do produto (nome, imagem, preco)
- Toggle Pix / Cartao
- Pix: QR code + codigo copiavel + countdown
- Cartao: Stripe Elements + selecao 1x ou 12x
- Feedback visual de processamento

**Confirmacao** (`/[product-slug]/confirmacao`):
- Checkmark animado
- Resumo: produto, valor, forma de pagamento, numero do pedido
- CTA "Acessar a Plataforma"
- Info sobre email de boas-vindas
```

### 4.5 Epics Document

#### Epics - Requirements Inventory
Section: `Functional Requirements`

ADD:
```md
**Checkout & Billing (Modulo Independente):**
FR80: Vitrine publica de produtos em subdominio dedicado
FR81: Fluxo de checkout em 3 etapas (cadastro, pagamento, confirmacao)
FR82: Registro de usuario com dados pessoais e endereco
FR83: Pagamento via Stripe (Pix e cartao 1x/12x)
FR84: Webhooks Stripe para lifecycle de pagamento
FR85: Catalogo de produtos com CRUD administrativo
FR86: Checkout busca dados dinamicamente do catalogo
FR87: Order tracking (pending/paid/failed/refunded)
```

MODIFY FR73:
```md
FR73: Secoes informacionais, mercados, diferenciais e CTA checkout proprio
```

#### Epics - NFR13
Section: `NonFunctional Requirements`

OLD:
```md
NFR13: Webhooks Hotmart — validacao de assinatura HMAC
```

NEW:
```md
NFR13: Webhooks Stripe — validacao de webhook signing secret
```

#### Epics - FR Coverage Map
Section: `FR Coverage Map`

ADD:
```md
| FR80 | Epic 14 | Vitrine publica de produtos |
| FR81 | Epic 14 | Fluxo checkout 3 etapas |
| FR82 | Epic 14 | Registro usuario no checkout |
| FR83 | Epic 14 | Pagamento Stripe (Pix + cartao) |
| FR84 | Epic 14 | Webhooks Stripe lifecycle |
| FR85 | Epic 7/14 | Catalogo produtos CRUD admin |
| FR86 | Epic 14 | Checkout dinamico por catalogo |
| FR87 | Epic 14 | Order tracking |
```

MODIFY:
```md
| FR1 | Epic 14 | Conta via checkout Stripe |
| FR3 | Epic 14 | Revogacao via webhook Stripe ou admin |
```

---

## 5. PRD MVP Impact and High-Level Action Plan

### MVP Impact
- `MVP permanece viavel`
- `Escopo funcional AUMENTA` — checkout proprio + catalogo de produtos adicionam funcionalidade
- `Dependencia externa DIMINUI` — nao depende mais de plataforma terceira (Hotmart) para billing
- `Controle de receita AUMENTA` — pricing dinamico, multiplos produtos, analytics proprios

### High-Level Action Plan

1. Atualizar `PRD` com todas as mudancas Hotmart → Stripe (FRs, Integration, Security, Journeys, Classification)
2. Atualizar `Architecture` com modulo checkout, Stripe como dependencia, novo Cloud Run service
3. Atualizar `Epics` com Epic 14, Story 7.4, deprecar Story 1.4, ajustar Story 1.8, atualizar FR Coverage Map
4. Atualizar `UX Design` com fluxo de checkout
5. Atualizar `sprint-status.yaml` com Epic 14 e stories
6. Refatorar backend: tornar precos dinamicos (buscar do catalogo), adicionar endpoint publico de produtos
7. Implementar frontend checkout (workspace `checkout/`)
8. Configurar CI/CD e Cloud Run para checkout
9. Atualizar FAQ "Pagamento e Cobranca"

### Dependencies and Sequencing
Sequencia recomendada:
1. **Story 7.4** (CRUD Produtos) — pre-requisito para checkout dinamico
2. **Story 14.1** (Setup modulo checkout) — fundacao do frontend
3. **Story 14.6** (Integracao catalogo) — backend conecta checkout ao catalogo
4. **Story 14.2** (Cadastro) → **Story 14.3** (Pagamento) → **Story 14.4** (Confirmacao) — fluxo sequencial
5. **Story 14.5** (Webhooks) — pode ser paralelo, backend ja existe
6. Atualizacao de artefatos pode ser paralela a implementacao

---

## 6. Agent Handoff Plan

### Scope Classification
- Classificacao: `Major`

### Handoffs

`Product Manager (John)`
- Atualizar PRD com todas as mudancas documentadas nesta proposta
- Adicionar FRs FR80-FR87

`Architect`
- Atualizar Architecture com modulo checkout, Stripe, 3o workspace
- Definir Cloud Run service spec para checkout

`Scrum Master`
- Atualizar Epics com Epic 14 (6 stories) e Story 7.4
- Deprecar Story 1.4
- Ajustar Story 1.8
- Atualizar sprint-status.yaml
- Atualizar FR Coverage Map e NFRs

`UX Designer`
- Criar fluxo UX completo para checkout (vitrine, cadastro, pagamento, confirmacao)
- Design mobile-first otimizado para conversao

`Development Team`
- Refatorar stripe_service.py para buscar precos do catalogo
- Implementar endpoint publico de produtos
- Criar workspace checkout/ com Next.js
- Configurar CI/CD e Cloud Run para checkout
- Implementar frontend checkout

`QA`
- Cenarios:
  - Cadastro novo usuario + pagamento Pix
  - Cadastro novo usuario + pagamento cartao 1x
  - Cadastro novo usuario + pagamento cartao 12x
  - Login usuario existente + pagamento
  - Produto inativo/inexistente
  - Webhook succeeded/failed/refunded
  - Idempotencia de webhooks
  - Validacao de webhook signing secret

---

## 7. Checklist Status

### Section 1 - Understand the Trigger and Context
- `[x] 1.1` Trigger identificado: decisao estrategica do fundador
- `[x] 1.2` Problema central definido: migracao Hotmart → Stripe com checkout proprio
- `[x] 1.3` Evidencias coletadas: codigo existente na branch checkout + 15+ referencias Hotmart nos artefatos

### Section 2 - Epic Impact Assessment
- `[x] 2.1` Epic 1 avaliada: Story 1.4 deprecated, Story 1.8 ajustada
- `[x] 2.2` Mudancas de epic identificadas: Epic 14 novo, Story 7.4 nova
- `[x] 2.3` Impacto em todos os epicos avaliado
- `[x] 2.4` Nova epic necessaria: Epic 14 (Checkout & Billing)
- `[x] 2.5` Sequenciamento definido

### Section 3 - Artifact Conflict and Impact Analysis
- `[x] 3.1` Conflitos no PRD identificados (15+ referencias)
- `[x] 3.2` Conflitos de arquitetura identificados
- `[x] 3.3` Conflitos de UX identificados
- `[x] 3.4` Artefatos secundarios identificados (CI/CD, FAQ, sprint-status)

### Section 4 - Path Forward Evaluation
- `[x] 4.1` Direct Adjustment avaliado: Viavel
- `[x] 4.2` Rollback avaliado: Nao viavel
- `[x] 4.3` MVP review avaliado: Nao necessario
- `[x] 4.4` Caminho recomendado: Direct Adjustment
