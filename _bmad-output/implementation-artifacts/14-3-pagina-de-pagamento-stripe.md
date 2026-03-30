# Story 14.3: Pagina de Pagamento (Pagar.me)

Status: in-progress (migracao Stripe → Pagar.me)

## Story

As a usuario cadastrado,
I want escolher minha forma de pagamento e concluir a compra,
So that meu acesso a plataforma seja ativado.

## Acceptance Criteria

1. **Given** um usuario em `/[product-slug]/pagamento` **When** a pagina carrega **Then** stepper exibe etapa 2 ativa, resumo do produto visivel na sidebar

2. **Given** a pagina de pagamento **When** renderizada **Then** opcoes de pagamento: Pix (a vista), Cartao de Credito a vista com desconto, Parcelado ate 12x via tabs/toggle

3. **Given** o usuario seleciona Pix **When** `POST /api/v1/checkout/create-order` e chamado com payment_method=pix **Then** QR code Pix e exibido (retornado pela Pagar.me) com codigo copiavel e countdown de 30 minutos

4. **Given** o usuario seleciona Cartao **When** o formulario carrega **Then** formulario proprio de cartao (checkout transparente Pagar.me) renderiza campos de cartao **And** opcao de 1x (com desconto) ou ate 12x disponivel **And** dados tokenizados via Pagar.me encryption key

5. **Given** pagamento processado com sucesso **When** confirmacao recebida **Then** redireciona para `/[product-slug]/confirmacao`

6. **Given** pagamento falha **When** erro recebido **Then** mensagem de erro exibida com opcao de tentar novamente

7. **Given** a pagina **When** renderizada **Then** badges de seguranca, texto "Pagamento processado com seguranca", logos meios de pagamento, design mobile-first

## Tasks / Subtasks

- [x] ~~Task 1: Stripe Provider setup (AC: #4) — CODIGO MORTO~~
  - [x] ~~1.1 `checkout/src/lib/stripe.ts` — mantido como codigo morto~~
  - [x] ~~1.2 `checkout/src/components/StripeProvider.tsx` — mantido como codigo morto~~

- [ ] Task 1B: Pagar.me Provider setup (AC: #4)
  - [ ] 1B.1 Criar `checkout/src/lib/pagarme.ts` — init Pagar.me encryption key (`NEXT_PUBLIC_PAGARME_ENCRYPTION_KEY`)
  - [ ] 1B.2 Criar `checkout/src/components/PagarmeProvider.tsx` — context provider com encryption key

- [ ] Task 2: Componente PixPayment (AC: #3) — atualizar para Pagar.me
  - [ ] 2.1 Atualizar `checkout/src/components/PixPayment.tsx` — QR code retornado pela Pagar.me Orders API (campo `qr_code` e `qr_code_url`)
  - [x] 2.2 Botao "Copiar codigo Pix" com feedback visual (sem mudanca)
  - [x] 2.3 Polling a cada 5s via `GET /api/v1/checkout/order/{orderId}` para verificar status (sem mudanca)
  - [x] 2.4 Ao detectar status "paid" → redirect para confirmacao (sem mudanca)

- [ ] Task 3: Componente CardPayment (AC: #4) — migrar para Pagar.me
  - [ ] 3.1 Atualizar `checkout/src/components/CardPayment.tsx` — formulario proprio de cartao (numero, validade, CVV, nome)
  - [ ] 3.2 Tokenizar dados do cartao via Pagar.me encryption key (client-side)
  - [ ] 3.3 Selecao de parcelas: radio 1x (a vista com desconto), 2x-12x (parcelado), preco atualiza
  - [ ] 3.4 CTA "Finalizar pagamento" com loading state
  - [ ] 3.5 Enviar card_hash + parcelas via `POST /api/v1/checkout/create-order`

- [ ] Task 4: Componente PaymentForm (AC: #1, #2, #5, #6, #7) — atualizar
  - [ ] 4.1 Atualizar `checkout/src/components/PaymentForm.tsx` — tabs Pix/Cartao
  - [ ] 4.2 Ao selecionar tab, chama `POST /api/v1/checkout/create-order` com payment_method correspondente
  - [x] 4.3 Handle erros (ApiError), exibe mensagem + retry (sem mudanca)
  - [x] 4.4 Redirect para `/[slug]/confirmacao` on success (sem mudanca)

- [x] Task 5: Pagina `/[slug]/pagamento` — manter layout (AC: #1, #2, #7)
  - [x] 5.1 Layout: Stepper(2) + ProductSidebar + PaymentForm + SecurityBadges (sem mudanca estrutural)
  - [ ] 5.2 Atualizar texto seguranca: remover "Stripe", usar "Pagamento processado com seguranca"
  - [x] 5.3 Receber `uid` via query param ou state (sem mudanca)

- [x] Task 6: Placeholder `/[slug]/confirmacao` (AC: #5) — sem mudanca
  - [x] 6.1 `checkout/src/app/[slug]/confirmacao/page.tsx` — ja existe

- [ ] Task 7: Testes (AC: #1-#7) — atualizar
  - [ ] 7.1 Teste PaymentForm: tabs switch, payment method selection (atualizar mocks)
  - [x] 7.2 Teste countdown logic (Pix timer) — sem mudanca
  - [ ] 7.3 Teste installment calculation (atualizar para incluir desconto a vista)
  - [ ] 7.4 Teste card tokenization (Pagar.me encryption)

## Dev Notes

### Backend Endpoints

- `POST /api/v1/checkout/create-order` (novo — substitui create-payment-intent)
  - Body: `{ user_uid, product_slug, payment_method: "pix"|"credit_card", installments: 1-12, card_hash?, xpromo? }`
  - Response: `{ order_id, status, amount_cents, payment_method, installments, pix_qr_code?, pix_qr_code_url?, pix_expires_at? }`

- `GET /api/v1/checkout/order/{order_id}`
  - Response: `{ order_id, status: "pending"|"paid"|"canceled"|"refunded", amount_cents, payment_method, installments }`

### Pagar.me Integration

- **Gateway ativo:** Pagar.me (adapter pattern, Stripe mantido como codigo morto)
- `NEXT_PUBLIC_PAGARME_ENCRYPTION_KEY` — encryption key publica, seguro no frontend
- Checkout transparente: formulario proprio de cartao, sem iframe
- Tokenizacao client-side: dados do cartao encriptados com encryption key antes de enviar ao backend
- Backend usa `PAGARME_API_KEY` para criar Orders na Pagar.me API v5
- Webhooks: `order.paid`, `order.canceled`, `charge.refunded` → `POST /api/v1/webhooks/pagarme`

### Pix Flow

A Pagar.me retorna `qr_code` (string copiavel) e `qr_code_url` (imagem do QR code) quando Order e criado com payment_method=pix. O polling verifica status do order no backend. Ao receber webhook `order.paid`, backend atualiza status.

### UX — Etapa 2

- Tabs: "Pix" | "Cartao de Credito"
- Pix: QR code centralizado + codigo copiavel + countdown
- Cartao: formulario proprio + selecao parcelas (1x com desconto / ate 12x)
- Seguranca: icone cadeado, "Pagamento processado com seguranca", logos meios de pagamento
- CTA: verde full-width "Finalizar pagamento"

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 14.3]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Etapa 2 — Pagamento]
- [Source: backend/app/api/v1/checkout_router.py — POST /create-order, GET /order]
- [Source: backend/app/schemas/checkout.py — CreateOrderRequest/Response]
- [Source: backend/app/services/pagarme_service.py — create_order]
- [Source: backend/app/services/stripe_service.py — CODIGO MORTO, mantido para uso futuro]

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
