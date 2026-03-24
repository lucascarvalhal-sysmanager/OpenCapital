# Story 14.3: Pagina de Pagamento (Stripe)

Status: review

## Story

As a usuario cadastrado,
I want escolher minha forma de pagamento e concluir a compra,
So that meu acesso a plataforma seja ativado.

## Acceptance Criteria

1. **Given** um usuario em `/[product-slug]/pagamento` **When** a pagina carrega **Then** stepper exibe etapa 2 ativa, resumo do produto visivel na sidebar

2. **Given** a pagina de pagamento **When** renderizada **Then** opcoes de pagamento: Pix (a vista) e Cartao de Credito (a vista ou 12x) via tabs/toggle

3. **Given** o usuario seleciona Pix **When** `POST /api/v1/checkout/create-payment-intent` e chamado com payment_method=pix **Then** QR code Pix e exibido com codigo copiavel e countdown de 30 minutos

4. **Given** o usuario seleciona Cartao **When** o formulario carrega **Then** Stripe Elements renderiza campos de cartao (PCI compliant) **And** opcao de 1x ou 12x disponivel

5. **Given** pagamento processado com sucesso **When** confirmacao recebida **Then** redireciona para `/[product-slug]/confirmacao`

6. **Given** pagamento falha **When** erro recebido **Then** mensagem de erro exibida com opcao de tentar novamente

7. **Given** a pagina **When** renderizada **Then** badges de seguranca, texto "Pagamento processado com seguranca pela Stripe", design mobile-first

## Tasks / Subtasks

- [x] Task 1: Stripe Provider setup (AC: #4)
  - [x] 1.1 Criar `checkout/src/lib/stripe.ts` — inicializar `loadStripe(NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY)`
  - [x] 1.2 Criar `checkout/src/components/StripeProvider.tsx` — wrapper `<Elements>` com Stripe instance

- [x] Task 2: Componente PixPayment (AC: #3)
  - [x] 2.1 Criar `checkout/src/components/PixPayment.tsx` — exibe QR code (imagem gerada via API ou placeholder), codigo copiavel, countdown 30min
  - [x] 2.2 Botao "Copiar codigo Pix" com feedback visual
  - [x] 2.3 Polling a cada 5s via `GET /api/v1/checkout/order/{orderId}` para verificar status
  - [x] 2.4 Ao detectar status "paid" → redirect para confirmacao

- [x] Task 3: Componente CardPayment (AC: #4)
  - [x] 3.1 Criar `checkout/src/components/CardPayment.tsx` — Stripe PaymentElement ou CardElement
  - [x] 3.2 Selecao de parcelas: radio 1x (a vista) ou 12x (parcelado), preco atualiza
  - [x] 3.3 CTA "Finalizar pagamento" com loading state
  - [x] 3.4 Confirma pagamento via `stripe.confirmPayment()`, handle resultado

- [x] Task 4: Componente PaymentForm (AC: #1, #2, #5, #6, #7)
  - [x] 4.1 Criar `checkout/src/components/PaymentForm.tsx` — container com tabs Pix/Cartao
  - [x] 4.2 Ao selecionar tab, chama `POST /api/v1/checkout/create-payment-intent` com payment_method correspondente
  - [x] 4.3 Handle erros (ApiError), exibe mensagem + retry
  - [x] 4.4 Redirect para `/[slug]/confirmacao` on success

- [x] Task 5: Atualizar pagina `/[slug]/pagamento` (AC: #1, #2, #7)
  - [x] 5.1 Substituir placeholder por layout: Stepper(2) + ProductSidebar + PaymentForm + SecurityBadges
  - [x] 5.2 Buscar produto por slug (server component), passar para client components
  - [x] 5.3 Receber `uid` via query param ou state (passado do registro)

- [x] Task 6: Placeholder `/[slug]/confirmacao` (AC: #5)
  - [x] 6.1 Criar `checkout/src/app/[slug]/confirmacao/page.tsx` — placeholder para Story 14.4

- [x] Task 7: Testes (AC: #1-#7)
  - [x] 7.1 Teste PaymentForm: tabs switch, payment method selection
  - [x] 7.2 Teste countdown logic (Pix timer)
  - [x] 7.3 Teste installment calculation

## Dev Notes

### Backend Endpoints (consumir, NAO modificar)

- `POST /api/v1/checkout/create-payment-intent`
  - Body: `{ user_uid, product_slug, payment_method: "pix"|"card", installments: 1|12, xpromo? }`
  - Response: `{ client_secret, payment_intent_id, amount_cents, payment_method, order_id }`

- `GET /api/v1/checkout/order/{order_id}`
  - Response: `{ order_id, status: "pending"|"paid"|"failed"|"refunded", amount_cents, payment_method, installments }`

### Stripe Integration

- `@stripe/react-stripe-js` e `@stripe/stripe-js` ja estao no package.json do checkout
- `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` — public key, seguro no frontend
- `loadStripe()` deve ser chamado uma vez (singleton)
- `<Elements stripe={stripePromise} options={{ clientSecret }}>` — wrapper necessario para Stripe Elements
- `PaymentElement` (recomendado) ou `CardElement` para formulario de cartao
- `stripe.confirmPayment({ elements, confirmParams: { return_url } })` para confirmar

### Pix Flow

O Stripe gera o QR code Pix automaticamente quando o PaymentIntent e criado com `payment_method_types: ["pix"]`. O `client_secret` retornado permite confirmar o pagamento. O polling verifica status do order no backend.

**Nota:** Para MVP, se o Stripe nao retornar QR code diretamente via PaymentElement, usar PaymentElement que ja suporta Pix nativamente no Brasil.

### UX — Etapa 2

- Tabs: "Pix" | "Cartao de Credito"
- Pix: QR code centralizado + codigo copiavel + countdown
- Cartao: Stripe Elements + selecao parcelas (1x/12x)
- Seguranca: icone cadeado, "Pagamento processado com seguranca pela Stripe", logo Stripe
- CTA: verde full-width "Finalizar pagamento"

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 14.3]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Etapa 2 — Pagamento]
- [Source: backend/app/api/v1/checkout_router.py — POST /create-payment-intent, GET /order]
- [Source: backend/app/schemas/checkout.py — CreatePaymentIntentRequest/Response]
- [Source: backend/app/services/stripe_service.py — create_payment_intent]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6 (1M context)

### Debug Log References

- RegistrationForm atualizado para passar uid via query param para pagina de pagamento
- PaymentForm auto-cria PaymentIntent ao montar (sem acao extra do usuario)
- Confirmacao page ja funcional como Story 14.4 placeholder com stepper step 3

### Completion Notes List

- Task 1: Stripe SDK init (loadStripe singleton) + Elements provider com tema claro e locale pt-BR
- Task 2: PixPayment com PaymentElement (Pix nativo do Stripe), countdown 30min, polling status a cada 5s
- Task 3: CardPayment com PaymentElement, selecao parcelas (1x/12x), confirmPayment via Stripe
- Task 4: PaymentForm com tabs Pix/Cartao, cria PaymentIntent via API, renderiza componente correto
- Task 5: Pagina /[slug]/pagamento com Stepper(2) + ProductSidebar + PaymentForm + SecurityBadges. Recebe uid via query param
- Task 6: Pagina /[slug]/confirmacao com Stepper(3), checkmark animado, order ID, CTA "Acessar Plataforma"
- Task 7: 14 novos testes — tabs, countdown, installments, PaymentIntent body, order status polling
- Build OK, 46 testes checkout passando, 0 regressoes

### File List

**Novos:**
- checkout/src/lib/stripe.ts
- checkout/src/components/StripeProvider.tsx
- checkout/src/components/PixPayment.tsx
- checkout/src/components/CardPayment.tsx
- checkout/src/components/PaymentForm.tsx
- checkout/src/app/[slug]/confirmacao/page.tsx
- checkout/src/__tests__/payment.test.ts

**Modificados:**
- checkout/src/app/[slug]/pagamento/page.tsx (substituido placeholder por layout completo)
- checkout/src/components/RegistrationForm.tsx (passa uid no redirect)
- _bmad-output/implementation-artifacts/sprint-status.yaml
