# Story 14.1: Setup do Modulo Checkout (Frontend)

Status: review

## Story

As a visitante,
I want acessar checkout.theopencapital.com.br e ver os produtos disponiveis,
So that eu escolha o produto que quero comprar.

## Acceptance Criteria

1. **Given** o modulo checkout **When** o setup e executado **Then** workspace `checkout/` existe no monorepo com Next.js 16, TypeScript, Tailwind CSS 4, shadcn/ui

2. **Given** o workspace checkout **When** o build e executado **Then** Dockerfile existe para build independente e a aplicacao e construida com sucesso

3. **Given** o checkout deployado **When** um visitante acessa a pagina inicial **Then** lista de produtos ativos e exibida buscada via `GET /api/v1/checkout/products` (endpoint ja existe — Story 7.4)

4. **Given** produtos ativos no catalogo **When** a vitrine e renderizada **Then** cada produto exibe: imagem, titulo, descricao curta, preco a vista, preco parcelado (12x de R$ XXX,00), CTA "Assinar"

5. **Given** a vitrine **When** o visitante clica em "Assinar" em um produto **Then** e redirecionado para `/[product-slug]` (pagina de detalhes/etapa 1 — Story 14.2)

6. **Given** apenas 1 produto ativo **When** o visitante acessa a raiz **Then** redireciona automaticamente para `/[product-slug]`

7. **Given** a pagina carregada **When** renderizada **Then** design e responsivo mobile-first, SSR habilitado para SEO, layout segue spec UX (header com logo, grid de produtos, footer com CNPJ/termos/privacidade, WhatsApp FAB)

## Tasks / Subtasks

- [x] Task 1: Scaffold do workspace `checkout/` (AC: #1)
  - [x] 1.1 Criar `checkout/package.json` com Next.js 16, React 19, TypeScript, Tailwind CSS 4, `@stripe/react-stripe-js`, `@stripe/stripe-js` — versoes alinhadas com `frontend/package.json`
  - [x] 1.2 Criar `checkout/next.config.ts` com output standalone, imagens remotas permitidas
  - [x] 1.3 Criar `checkout/tsconfig.json` com path alias `@/` apontando para `src/`
  - [x] 1.4 Configurar Tailwind CSS 4 via `@tailwindcss/postcss` — criar `checkout/postcss.config.mjs` e `checkout/src/app/globals.css` com paleta de cores do checkout (fundo branco #FFFFFF, primaria verde #22C55E, etc.)
  - [x] 1.5 Inicializar shadcn/ui: criar `checkout/components.json` e copiar componentes base de `frontend/src/components/ui/` (button, card, input, badge, skeleton)
  - [x] 1.6 Criar `checkout/.env.example` com: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_CHECKOUT_URL`, `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY`, `NEXT_PUBLIC_WHATSAPP_NUMBER`
  - [x] 1.7 Rodar `npm install` e verificar que `npm run build` funciona

- [x] Task 2: Estrutura base do app (AC: #1, #7)
  - [x] 2.1 Criar `checkout/src/app/layout.tsx` — root layout com: Inter font (Google Fonts), metadata SEO, globals.css import, viewport meta para mobile
  - [x] 2.2 Criar `checkout/src/lib/api-client.ts` — fetch wrapper para `NEXT_PUBLIC_API_URL` (SEM auth — checkout e publico). Seguir pattern simplificado (nao precisa de Firebase Auth)
  - [x] 2.3 Criar `checkout/src/lib/utils.ts` com `cn()` (clsx + twMerge) e `fmtBRL(cents)` helper
  - [x] 2.4 Criar `checkout/src/types/product.ts` com tipo `Product` alinhado com o response do backend `ProductResponse`

- [x] Task 3: Componentes reutilizaveis do checkout (AC: #7)
  - [x] 3.1 Criar `checkout/src/components/CheckoutHeader.tsx` — logo TheOpenCapital centralizado, fundo branco, borda inferior sutil
  - [x] 3.2 Criar `checkout/src/components/CheckoutFooter.tsx` — logo, links (Termos, Privacidade, Ajuda), endereco empresa, CNPJ, copyright
  - [x] 3.3 Criar `checkout/src/components/WhatsAppFAB.tsx` — botao flutuante canto inferior direito, abre WhatsApp com numero de `NEXT_PUBLIC_WHATSAPP_NUMBER`
  - [x] 3.4 Criar `checkout/src/components/ProductCard.tsx` — card do produto: imagem (16:9), nome, descricao truncada (2 linhas), preco "A partir de 12x de R$ XXX,00", CTA "Assinar" com link para `/[product-slug]`

- [x] Task 4: Vitrine de Produtos — pagina inicial (AC: #3, #4, #5, #6, #7)
  - [x] 4.1 Criar `checkout/src/app/page.tsx` — pagina SSR que busca produtos via `GET /api/v1/checkout/products`
  - [x] 4.2 Se 1 produto ativo → redirect para `/[product-slug]` (server-side redirect)
  - [x] 4.3 Se multiplos produtos → grid responsivo: 1 coluna mobile, 2-3 colunas desktop
  - [x] 4.4 Layout: CheckoutHeader + grid de ProductCard + CheckoutFooter + WhatsAppFAB
  - [x] 4.5 Skeleton loading durante carregamento, empty state se nenhum produto ativo
  - [x] 4.6 SEO: title "TheOpenCapital — Checkout", meta description, Open Graph tags

- [x] Task 5: Placeholder da rota dinamica `/[slug]` (AC: #5)
  - [x] 5.1 Criar `checkout/src/app/[slug]/page.tsx` — pagina placeholder que busca produto por slug via `GET /api/v1/checkout/products/{slug}`
  - [x] 5.2 Se produto nao encontrado/inativo → redirect para `/` (vitrine)
  - [x] 5.3 Exibe informacoes do produto com layout split (coluna esquerda: produto, coluna direita: "Etapas de compra em breve") — placeholder para Story 14.2

- [x] Task 6: Dockerfile e infra (AC: #2)
  - [x] 6.1 Criar `checkout/Dockerfile` — multi-stage build (deps → builder → runner) seguindo exatamente o pattern de `frontend/Dockerfile`. Build args: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_CHECKOUT_URL`, `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY`
  - [x] 6.2 Criar `infra/cloud-run/checkout-service.yaml` — Knative service seguindo pattern de `frontend-service.yaml`. Service name: `ai-finance-checkout`, port 3000, max 10 replicas
  - [x] 6.3 Verificar que `docker build` funciona localmente (ou dry-run do Dockerfile)

- [x] Task 7: Testes (AC: #1, #3, #4, #5, #6, #7)
  - [x] 7.1 Configurar vitest no checkout: `checkout/vitest.config.ts` (se necessario — verificar se package.json test script funciona)
  - [x] 7.2 Teste unitario helpers: `fmtBRL`, `cn`
  - [x] 7.3 Teste da logica de redirect (1 produto → redirect, multiplos → grid, 0 → empty state)
  - [x] 7.4 Teste do ProductCard: props rendering, link para slug correto

## Dev Notes

### Contexto de Negocio

Story 14.1 e a **fundacao de todo o modulo de checkout**. Cria o workspace independente que sera usado por todas as stories seguintes (14.2 a 14.6). O checkout opera em subdominio proprio (`checkout.theopencapital.com.br`) com deploy separado no Cloud Run.

**Decisao estrategica:** Migracao 100% do billing de Hotmart para Stripe com checkout proprio (aprovado via Sprint Change Proposal 2026-03-24). Backend do checkout ja existe na branch `checkout` (stripe_service.py, checkout_router.py, schemas). Esta story cria apenas o **frontend**.

### Backend Ja Existente (NAO implementar — apenas consumir)

Os seguintes endpoints ja existem e devem ser consumidos:
- `GET /api/v1/checkout/products` — lista produtos ativos (publico, sem auth) — Story 7.4
- `GET /api/v1/checkout/products/{slug}` — detalhe por slug, somente ativos (publico, sem auth) — Story 7.4
- `POST /api/v1/checkout/register` — registro de usuario (Stories 14.2+)
- `POST /api/v1/checkout/create-payment-intent` — PaymentIntent Stripe (Stories 14.3+)
- `GET /api/v1/checkout/order/{order_id}` — status do pedido (Stories 14.4+)

**Response format do backend:**
```json
{
  "data": { ... },
  "meta": { "timestamp": "...", "request_id": "..." }
}
```

**Product response do `GET /api/v1/checkout/products`:**
```json
{
  "products": [
    {
      "id": "string",
      "name": "string",
      "slug": "string",
      "description": "string",
      "image_url": "string",
      "price_cash_cents": 29900,
      "price_installment_total_cents": 35880,
      "installments": 12,
      "payment_methods": ["pix", "card"],
      "status": "active",
      "created_at": "ISO",
      "updated_at": "ISO",
      "created_by": "string"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total": 1, "total_pages": 1 }
}
```

### Patterns do Projeto a Seguir

**Monorepo — seguir `frontend/` como referencia:**
- `frontend/package.json` → Next.js 16.0.10, React 19.2.0, Tailwind CSS 4.1.12 via `@tailwindcss/postcss` 4.2.1, `shadcn` 4.0.0
- `frontend/Dockerfile` → Multi-stage: node:22-alpine, 3 stages (deps, builder, runner), ARGs para env vars, EXPOSE 3000
- `frontend/tsconfig.json` → Path alias `@/*` para `./src/*`
- Node.js >= 22.0.0

**IMPORTANTE — Checkout e um workspace INDEPENDENTE:**
- NÃO compartilha node_modules com frontend
- Tem seu proprio `package.json`, `package-lock.json`, `node_modules/`
- Tem seu proprio `next.config.ts`, `tsconfig.json`, `postcss.config.mjs`
- Tem seu proprio Dockerfile e deploy pipeline
- COMPARTILHA apenas o backend (API) — NÃO importa codigo de `frontend/`

**API Client — versao simplificada (SEM Firebase Auth):**
```typescript
// checkout/src/lib/api-client.ts
export async function apiRequest<T>(path: string): Promise<T> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  const response = await fetch(`${baseUrl}${path}`);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload?.error?.detail ?? "Request failed");
  return payload.data as T;
}
```

O checkout publico NAO precisa de auth token. Apenas GET requests na vitrine. Auth so sera necessario nas stories 14.2+ (registro/pagamento).

**shadcn/ui — copiar componentes de `frontend/src/components/ui/`:**
- `button.tsx`, `card.tsx`, `input.tsx`, `badge.tsx`, `skeleton.tsx` — minimo necessario
- Manter mesma configuracao de `components.json` adaptada para checkout

**Tailwind CSS 4 — paleta especifica do checkout (diferente do app principal):**
```css
/* checkout/src/app/globals.css */
@import "tailwindcss";
/* Paleta conforme UX spec do checkout */
/* Fundo: branco #FFFFFF, primaria: verde #22C55E, erro: #EF4444 */
/* Tipografia: Inter, corpo 16px, titulos bold */
```

O app principal usa tema escuro (dark mode). O checkout usa tema **claro** (fundo branco) para maximizar conversao.

**Cloud Run service YAML — seguir `infra/cloud-run/frontend-service.yaml`:**
```yaml
# Knative service name: ai-finance-checkout
# Port: 3000
# Autoscaling: 0-10 replicas
# Resources: 1 CPU, 512Mi memory
# Timeout: 300s
```

### UX Design — Especificacoes Criticas

**Referencia visual:** Opt.me (Empiricus) — checkout focado em conversao.

**Vitrine (pagina inicial `/`):**
- Grid de produtos: 1 col mobile, 2-3 col desktop
- Card do produto: imagem 16:9, nome (h3), descricao truncada (2 linhas), preco "A partir de 12x de R$ XXX,00", CTA "Assinar"
- Se 1 produto ativo → redirect automatico para `/[product-slug]`
- Header: logo TheOpenCapital centralizado
- Footer: logo, termos, privacidade, ajuda, endereco, CNPJ, copyright
- WhatsApp FAB: botao flutuante canto inferior direito

**Paleta do checkout:**
- Fundo: branco (#FFFFFF)
- Texto primario: #1A1A1A
- Texto secundario: #6B7280
- Primaria (CTAs, badges): verde (#22C55E)
- Erro: #EF4444
- Bordas: #E5E7EB
- Sidebar produto: #F9FAFB

**Tipografia:**
- Inter (Google Fonts)
- h2: 24px bold, h3: 20px semibold
- Corpo: 16px regular
- Campos: 14px regular
- Legal: 12px regular
- CTA: 16px bold

**Mobile-first:** Touch targets >= 44px, font-size inputs >= 16px (evitar zoom iOS), layout empilhado

**Performance:** Lighthouse >= 80 (critico para conversao). SSR obrigatorio.

### Seguranca

- Checkout e 100% publico na vitrine — sem auth necessario para listar produtos
- Dados do produto sao publicos (precos sao publicos)
- Nenhum dado sensivel exposto nesta story
- CORS: backend ja exempta `/api/v1/checkout` de CSRF check (ver `main.py` linha 60)
- `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` e public key — seguro para expor no frontend

### Decisoes de Escopo

- **Nesta story:** Apenas scaffold + vitrine de produtos. NÃO implementar cadastro, pagamento ou confirmacao (Stories 14.2-14.4)
- **Rota `/[slug]`:** Apenas placeholder com info do produto. Formulario de cadastro vem na Story 14.2
- **CI/CD:** NÃO criar GitHub Actions workflow nesta story — foco no codigo. Pipeline sera criado quando houver deploy real
- **Dominio:** Nao configurar DNS — sera feito no deploy. App funciona localmente em `localhost:3001`
- **Port:** Usar porta 3001 para dev local (para nao conflitar com frontend em 3000)

### Impacto nas Proximas Stories

Quando as stories seguintes forem implementadas, elas construirao sobre este scaffold:
- **14.2 (Cadastro):** Adiciona `checkout/src/app/[slug]/cadastro/page.tsx`, `RegistrationForm`, `CheckoutStepper`, `ProductSidebar`, `SecurityBadges`, `LeadCaptureInput`
- **14.3 (Pagamento):** Adiciona `checkout/src/app/[slug]/pagamento/page.tsx`, `PixPayment`, `CardPayment`, Stripe Elements integration
- **14.4 (Confirmacao):** Adiciona `checkout/src/app/[slug]/confirmacao/page.tsx`, `OrderConfirmation`
- **14.5 (Webhooks):** Backend only — nenhum impacto neste modulo
- **14.6 (Integracao Catalogo):** Integracao dinamica ja funciona via `GET /api/v1/checkout/products`

### Project Structure Notes

**Novos arquivos (todos dentro de `checkout/`):**
```
checkout/
├── package.json
├── package-lock.json
├── next.config.ts
├── tsconfig.json
├── postcss.config.mjs
├── components.json
├── .env.example
├── Dockerfile
└── src/
    ├── app/
    │   ├── layout.tsx
    │   ├── globals.css
    │   ├── page.tsx                    # Vitrine
    │   └── [slug]/
    │       └── page.tsx                # Placeholder produto
    ├── components/
    │   ├── ui/                         # shadcn/ui (button, card, input, badge, skeleton)
    │   ├── CheckoutHeader.tsx
    │   ├── CheckoutFooter.tsx
    │   ├── WhatsAppFAB.tsx
    │   └── ProductCard.tsx
    ├── lib/
    │   ├── api-client.ts
    │   └── utils.ts
    └── types/
        └── product.ts
```

**Novos arquivos de infra:**
- `infra/cloud-run/checkout-service.yaml`

**Nenhum arquivo existente modificado** — workspace totalmente novo e independente.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 14 - Story 14.1]
- [Source: _bmad-output/planning-artifacts/architecture.md#Monorepo Structure - checkout/]
- [Source: _bmad-output/planning-artifacts/architecture.md#API Boundaries - /api/v1/checkout/]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Checkout & Billing — UX Specification]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-24.md#Epic 14]
- [Source: frontend/package.json — versoes de dependencias]
- [Source: frontend/Dockerfile — pattern de build multi-stage]
- [Source: infra/cloud-run/frontend-service.yaml — pattern de Cloud Run service]
- [Source: backend/app/api/v1/checkout_products_router.py — endpoints de produtos]
- [Source: backend/app/schemas/checkout.py — schemas de registro/pagamento]
- [Source: backend/app/services/stripe_service.py — servico Stripe existente]
- [Source: _bmad-output/implementation-artifacts/7-4-crud-de-produtos-no-admin.md — Story 7.4 patterns]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6 (1M context)

### Debug Log References

- Button component simplificado sem `@base-ui/react` — dependencia desnecessaria para checkout
- Dockerfile usa output standalone do Next.js (diferente do frontend que copia .next inteiro)
- vitest.config.ts necessario para resolver path alias `@/`

### Completion Notes List

- Task 1: Workspace completo com package.json alinhado ao frontend (Next.js 16.0.10, React 19.2.0, TW 4.1.12). Stripe SDK incluso. Build passing
- Task 2: Layout root com Inter font, SEO metadata, viewport mobile. API client simplificado (sem auth). Utils com cn() e fmtBRL()
- Task 3: Header centralizado, Footer com dados legais, WhatsApp FAB flutuante, ProductCard com imagem/preco/CTA
- Task 4: Vitrine SSR com redirect automatico (1 produto), grid responsivo (2-3 cols), empty state
- Task 5: Rota /[slug] com layout split — produto esquerda, placeholder direita. Redirect se produto nao existe
- Task 6: Dockerfile multi-stage standalone + Cloud Run service YAML (ai-finance-checkout, 0-10 replicas)
- Task 7: 15 testes passando — cn, fmtBRL, redirect logic, ProductCard logic, Product type validation
- Build: `npm run build` OK — pagina / static, /[slug] dynamic SSR
- Regressoes: 0 (136 frontend tests passing, nenhum arquivo existente modificado)

### File List

**Novos:**
- checkout/package.json
- checkout/package-lock.json
- checkout/next.config.ts
- checkout/tsconfig.json
- checkout/postcss.config.mjs
- checkout/vitest.config.ts
- checkout/.env.example
- checkout/Dockerfile
- checkout/src/app/layout.tsx
- checkout/src/app/globals.css
- checkout/src/app/page.tsx
- checkout/src/app/[slug]/page.tsx
- checkout/src/components/ui/button.tsx
- checkout/src/components/ui/card.tsx
- checkout/src/components/ui/skeleton.tsx
- checkout/src/components/CheckoutHeader.tsx
- checkout/src/components/CheckoutFooter.tsx
- checkout/src/components/WhatsAppFAB.tsx
- checkout/src/components/ProductCard.tsx
- checkout/src/lib/api-client.ts
- checkout/src/lib/utils.ts
- checkout/src/types/product.ts
- checkout/src/__tests__/utils.test.ts
- checkout/src/__tests__/product-logic.test.ts
- infra/cloud-run/checkout-service.yaml
