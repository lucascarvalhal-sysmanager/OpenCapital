# Story 14.2: Pagina de Cadastro do Checkout

Status: review

## Story

As a visitante que escolheu um produto,
I want preencher meus dados pessoais para criar minha conta,
So that eu possa prosseguir para o pagamento.

## Acceptance Criteria

1. **Given** um visitante em `/[product-slug]` **When** a pagina carrega **Then** stepper horizontal fixo exibe 3 etapas: "1. Identificacao" (ativa), "2. Pagamento", "3. Compra realizada"

2. **Given** a pagina de cadastro **When** renderizada **Then** layout split: coluna esquerda com info do produto (imagem, nome, descricao, preco, beneficios), coluna direita com formulario

3. **Given** o formulario de cadastro **When** exibido **Then** campos obrigatorios: nome completo, email, senha, CPF, telefone, data de nascimento, CEP (auto-preenchimento ViaCEP), rua, numero, complemento (opcional), bairro, cidade, estado **And** checkbox termos (obrigatorio) **And** checkbox notificacoes (opcional)

4. **Given** o visitante preenchendo CEP **When** 8 digitos informados **Then** auto-preenchimento via ViaCEP API de rua, bairro, cidade, estado

5. **Given** o visitante submetendo o formulario **When** dados validos **Then** `POST /api/v1/checkout/register` cria usuario **And** redireciona para `/[product-slug]/pagamento`

6. **Given** email ja existente **When** backend retorna 409 CONFLICT **Then** exibe mensagem e oferece opcao de login

7. **Given** a pagina **When** renderizada **Then** badges de seguranca visiveis abaixo do CTA, design mobile-first, inputs font-size >= 16px

## Tasks / Subtasks

- [x] Task 1: Componente CheckoutStepper (AC: #1)
  - [x]1.1 Criar `checkout/src/components/CheckoutStepper.tsx` — stepper horizontal sticky, 3 etapas, etapa ativa em verde, completas com checkmark
  - [x]1.2 Props: `currentStep: 1 | 2 | 3`

- [x] Task 2: Componente ProductSidebar (AC: #2)
  - [x]2.1 Criar `checkout/src/components/ProductSidebar.tsx` — coluna esquerda persistente com imagem, nome, descricao, resumo de preco (a vista e parcelado)
  - [x]2.2 Props: `product: Product`

- [x] Task 3: Componente SecurityBadges (AC: #7)
  - [x]3.1 Criar `checkout/src/components/SecurityBadges.tsx` — 3 badges inline: "Compra Segura", "Conteudo Exclusivo", "Dados Protegidos"

- [x] Task 4: Hook useViaCep (AC: #4)
  - [x]4.1 Criar `checkout/src/hooks/use-viacep.ts` — fetch `https://viacep.com.br/ws/{cep}/json/` quando CEP tem 8 digitos, retorna logradouro, bairro, localidade, uf

- [x] Task 5: Componente RegistrationForm (AC: #3, #4, #5, #6, #7)
  - [x]5.1 Criar `checkout/src/components/RegistrationForm.tsx` — formulario completo com todas as secoes
  - [x]5.2 Secao dados pessoais: nome, email, senha (com indicador de forca), CPF (mascara), telefone (mascara), data nascimento
  - [x]5.3 Secao endereco: CEP (mascara + auto-fill via useViaCep), rua, numero, complemento, bairro, cidade (readonly), estado (readonly)
  - [x]5.4 Aceites: termos (obrigatorio, CTA desabilitado se nao marcado), notificacoes (opcional)
  - [x]5.5 CTA: "Criar minha conta e continuar" — full-width, verde
  - [x]5.6 Submit: `POST /api/v1/checkout/register`, handle 409 (email exists), redirect para `/[slug]/pagamento` on success
  - [x]5.7 Validacao client-side: email valido, CPF 11 digitos, CEP 8 digitos, senha minimo 8 chars, campos obrigatorios

- [x] Task 6: Pagina `/[slug]` — substituir placeholder (AC: #1, #2, #3, #7)
  - [x]6.1 Atualizar `checkout/src/app/[slug]/page.tsx` — layout com CheckoutStepper (step 1) + split (ProductSidebar | RegistrationForm) + SecurityBadges + CheckoutFooter + WhatsAppFAB
  - [x]6.2 Buscar produto por slug via API (server component), passar para client components

- [x] Task 7: Placeholder rota `/[slug]/pagamento` (AC: #5)
  - [x]7.1 Criar `checkout/src/app/[slug]/pagamento/page.tsx` — placeholder para Story 14.3
  - [x]7.2 Exibe "Pagamento em breve" com link para voltar

- [x] Task 8: Testes (AC: #1-#7)
  - [x]8.1 Teste useViaCep: mock fetch, retorno correto, CEP invalido
  - [x]8.2 Teste validacao: CPF, CEP, email, senha
  - [x]8.3 Teste logica de form: campos obrigatorios, termos checkbox

## Dev Notes

### Backend Ja Existente (consumir, NAO modificar)

- `POST /api/v1/checkout/register` — cria usuario Firebase Auth + perfil Firestore
  - Body: `CheckoutUserRegistration` (name, birth_date, cpf, phone, email, password, cep, street, number, complement?, neighborhood, city, state, accepts_terms, accepts_notifications)
  - Response 200: `{ data: { uid, email }, meta: {...} }`
  - Response 409: `{ error: { code: "CONFLICT", detail: "Email already registered" } }`
  - Response 422: validacao Pydantic (CPF 11 digits, CEP 8 digits, terms accepted)

- `POST /api/v1/checkout/login` — busca perfil por email
  - Body: `{ email, password }`
  - Response 200: perfil do usuario
  - Response 404: usuario nao encontrado

### API Client — Estender para POST

O `api-client.ts` atual do checkout so suporta GET. Precisa ser estendido para POST com body JSON. Manter simples (sem auth token — registro e publico).

```typescript
export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  const response = await fetch(`${baseUrl}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  // ... handle response
}
```

### ViaCEP API

```
GET https://viacep.com.br/ws/{cep}/json/
Response: { cep, logradouro, complemento, bairro, localidade, uf, ... }
```
- Se CEP invalido: `{ erro: true }`
- Fetch no client-side (hook React)

### UX Criticas

- **Layout split:** Coluna esquerda (produto) + direita (formulario) em desktop. Empilhado em mobile (produto em cima)
- **Stepper sticky:** Fixo no topo abaixo do header, 3 etapas
- **Badges seguranca:** Abaixo do CTA — "Compra Segura", "Conteudo Exclusivo", "Dados Protegidos"
- **Mascaras:** CPF (000.000.000-00), telefone ((00) 0 0000-0000), CEP (00000-000)
- **Inputs:** font-size >= 16px (evitar zoom iOS)
- **CTA desabilitado** se termos nao aceitos

### Componentes de Story 14.1 disponiveis

- `CheckoutHeader`, `CheckoutFooter`, `WhatsAppFAB`, `ProductCard`
- UI: `Button`, `Card`, `Skeleton`
- Lib: `apiRequest`, `cn`, `fmtBRL`
- Types: `Product`, `ProductsResponse`

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 14.2]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Etapa 1 — Identificacao]
- [Source: backend/app/schemas/checkout.py — CheckoutUserRegistration]
- [Source: backend/app/api/v1/checkout_router.py — POST /register, POST /login]
- [Source: checkout/src/lib/api-client.ts — base API client]
- [Source: checkout/src/components/ — componentes existentes]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6 (1M context)

### Debug Log References

- api-client.ts estendido com apiPost() para suportar POST requests do formulario de registro

### Completion Notes List

- Task 1: CheckoutStepper sticky com 3 etapas, ativa/completa/futura com cores e checkmarks
- Task 2: ProductSidebar com imagem, nome, descricao, resumo de preco (parcelado + a vista)
- Task 3: SecurityBadges — 3 badges inline (Segura, Exclusivo, Protegidos)
- Task 4: useViaCep hook — fetch ViaCEP API, auto-preenche rua/bairro/cidade/estado
- Task 5: RegistrationForm completo — dados pessoais + endereco + aceites. Mascaras CPF/telefone/CEP. Indicador de forca de senha. Submit POST /register, handle 409 CONFLICT
- Task 6: Pagina /[slug] atualizada — Stepper(1) + ProductSidebar + RegistrationForm + SecurityBadges
- Task 7: Placeholder /[slug]/pagamento com Stepper(2) e mensagem "em breve"
- Task 8: 17 novos testes — mascaras CPF/telefone/CEP, ViaCEP mock, validacao form, password strength
- Build OK, 32 testes checkout passando, 0 regressoes

### File List

**Novos:**
- checkout/src/components/CheckoutStepper.tsx
- checkout/src/components/ProductSidebar.tsx
- checkout/src/components/SecurityBadges.tsx
- checkout/src/components/RegistrationForm.tsx
- checkout/src/hooks/use-viacep.ts
- checkout/src/app/[slug]/pagamento/page.tsx
- checkout/src/__tests__/registration.test.ts

**Modificados:**
- checkout/src/app/[slug]/page.tsx (substituido placeholder por layout com Stepper + Sidebar + Form)
- checkout/src/lib/api-client.ts (adicionado apiPost)
- _bmad-output/implementation-artifacts/sprint-status.yaml
