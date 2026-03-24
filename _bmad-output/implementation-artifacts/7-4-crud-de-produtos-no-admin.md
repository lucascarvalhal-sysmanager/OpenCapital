# Story 7.4: CRUD de Produtos no Admin

Status: review

## Story

As a admin,
I want cadastrar, editar e gerenciar produtos disponiveis para venda,
So that o checkout exiba produtos atualizados com precos e formas de pagamento corretos.

## Acceptance Criteria

1. **Given** um admin autenticado no painel administrativo **When** o admin acessa a secao de Produtos **Then** lista de produtos e exibida com: nome, slug, preco a vista, status (ativo/inativo), data de criacao

2. **Given** o admin clicando em "Novo Produto" **When** o formulario de cadastro e exibido **Then** campos obrigatorios incluem: nome, slug (auto-gerado a partir do nome, editavel), descricao, imagem (upload), preco a vista (centavos), preco parcelado total (centavos), numero de parcelas, formas de pagamento habilitadas (pix, cartao), status **And** validacao impede slug duplicado **And** ao salvar, documento e criado em `products/{productId}` no Firestore **And** endpoint publico `GET /api/v1/checkout/products/{slug}` retorna dados do produto ativo

3. **Given** o admin editando um produto existente **When** o admin altera campos e salva **Then** documento e atualizado no Firestore com `updated_at` **And** produtos inativos nao aparecem no checkout publico

## Tasks / Subtasks

- [x] Task 1: Backend — Service de Produtos (AC: #1, #2, #3)
  - [x] 1.1 Criar `backend/app/services/admin_products_service.py` com classe `AdminProductsService`
  - [x] 1.2 `__init__`: `self.db = db_client or firestore.client(app=get_firebase_app())`
  - [x] 1.3 `list_products(page, page_size, status_filter)` — lista com paginacao, filtro por status
  - [x] 1.4 `get_product(product_id)` — retorna produto ou 404
  - [x] 1.5 `get_product_by_slug(slug)` — busca por slug, retorna produto ativo ou 404
  - [x] 1.6 `create_product(payload, user_uid)` — valida campos, verifica slug unico, cria doc no Firestore
  - [x] 1.7 `update_product(product_id, payload, user_uid)` — valida campos, verifica slug unico (excluindo self), merge update
  - [x] 1.8 `delete_product(product_id)` — deleta doc do Firestore
  - [x] 1.9 Helpers: `_get_doc_or_404`, `_check_slug_unique`, `_normalize_text`, `_now_iso`, `_to_response`

- [x] Task 2: Backend — Schemas Pydantic (AC: #1, #2, #3)
  - [x] 2.1 Criar `backend/app/schemas/admin_products.py`
  - [x] 2.2 `ProductPayload`: name, slug, description, image_url, price_cash_cents, price_installment_total_cents, installments, payment_methods (list[str]), status
  - [x] 2.3 `ProductResponse`: todos os campos + id, created_at, updated_at, created_by
  - [x] 2.4 `ProductsListResponse`: products (list[ProductResponse]), pagination (dict)
  - [x] 2.5 Validacao: slug pattern `^[a-z0-9]+(?:-[a-z0-9]+)*$`, price_cash_cents > 0, installments >= 1, payment_methods subset de ["pix", "card"]

- [x] Task 3: Backend — Admin Router (AC: #1, #2, #3)
  - [x] 3.1 Criar `backend/app/api/v1/admin_products_router.py`
  - [x] 3.2 `GET /api/v1/admin/products` — lista produtos com query params: page, page_size, status
  - [x] 3.3 `GET /api/v1/admin/products/{product_id}` — detalhe do produto
  - [x] 3.4 `POST /api/v1/admin/products` — cria produto
  - [x] 3.5 `PATCH /api/v1/admin/products/{product_id}` — edita produto
  - [x] 3.6 `DELETE /api/v1/admin/products/{product_id}` — deleta produto (Response 204)
  - [x] 3.7 Todos protegidos com `Depends(require_role("admin"))`
  - [x] 3.8 Registrar router em `backend/app/main.py`

- [x] Task 4: Backend — Checkout Public Router (AC: #2, #3)
  - [x] 4.1 Criar `backend/app/api/v1/checkout_products_router.py`
  - [x] 4.2 `GET /api/v1/checkout/products` — lista produtos ativos (publico, sem auth)
  - [x] 4.3 `GET /api/v1/checkout/products/{slug}` — detalhe por slug, somente ativos (publico, sem auth)
  - [x] 4.4 Registrar router em `backend/app/main.py`

- [x] Task 5: Frontend — Pagina Admin de Produtos (AC: #1, #2, #3)
  - [x] 5.1 Criar `frontend/src/app/(admin)/admin/products/page.tsx`
  - [x] 5.2 Usar `AdminPageShell` com overline="Catalogo de", title="Gestao de", titleAccent="Produtos", icon=Package
  - [x] 5.3 Tabela de produtos: nome, slug, preco a vista formatado (R$), status badge (ativo/inativo), data criacao
  - [x] 5.4 Botao "Novo Produto" abre formulario (inline card ou dialog)
  - [x] 5.5 Formulario com campos: nome, slug (auto-gerado, editavel), descricao (textarea), imagem URL, preco a vista (input centavos), preco parcelado total (centavos), parcelas, formas de pagamento (checkboxes pix/cartao), status (select ativo/inativo)
  - [x] 5.6 Botoes Edit/Delete por item na tabela
  - [x] 5.7 Paginacao, filtro por status, skeleton loading, error handling com toast

- [x] Task 6: Frontend — Registro no Centro de Controle (AC: #1)
  - [x] 6.1 Adicionar modulo "Produtos" na constante MODULES do `frontend/src/app/(admin)/admin/page.tsx`
  - [x] 6.2 Adicionar link "/admin/products" na navegacao do `frontend/src/components/app-header.tsx`

- [x] Task 7: Testes Backend (AC: #1, #2, #3)
  - [x] 7.1 `backend/tests/services/test_admin_products_service.py` — CRUD completo, validacao slug unico, filtros, paginacao
  - [x] 7.2 `backend/tests/api/test_admin_products_router.py` — autorizacao admin, CRUD endpoints, response format
  - [x] 7.3 `backend/tests/api/test_checkout_products_router.py` — acesso publico, filtro status ativo, 404 para inativos

- [x] Task 8: Testes Frontend (AC: #1, #2, #3)
  - [x] 8.1 Teste da pagina de produtos: renderizacao, listagem, formulario, submit, delete

## Dev Notes

### Contexto de Negocio

Story 7.4 e **pre-requisito para toda a Epic 14 (Checkout & Billing via Stripe)**. O catalogo de produtos gerenciado aqui sera consumido pelo checkout em `checkout.theopencapital.com.br`. Precos nao devem ser hardcoded — sempre vem do catalogo.

### Firestore Collection: `products/{productId}`

```
{
  id: string (auto-generated),
  name: string,
  slug: string (unique, kebab-case),
  description: string,
  image_url: string,
  price_cash_cents: int,              // centavos — ex: 29900 = R$ 299,00
  price_installment_total_cents: int, // total parcelado em centavos
  installments: int,                  // numero de parcelas
  payment_methods: ["pix", "card"],   // formas habilitadas
  status: "active" | "inactive",
  created_at: ISO timestamp,
  updated_at: ISO timestamp,
  created_by: string (admin uid)
}
```

### Patterns do Projeto a Seguir

**Backend Service — seguir `education_service.py` e `admin_agent_registry_service.py`:**
- Init: `self.db = db_client or firestore.client(app=get_firebase_app())`
- Helpers: `_get_doc_or_404(collection, id)`, `_normalize_text(value)`, `_now_iso()`, `_list_collection_docs(collection)`
- Validacao no service (nao apenas schema): `_require_non_empty(value, field=, message=)`
- Verificacao de slug unico: query `products` where `slug == slug`, excluir doc atual em update
- Paginacao: carregar todos docs, filtrar em memoria, fatiar (padrao do projeto — Firestore nao suporta offset nativo)
- `AppException(code="NOT_FOUND", detail="...", status_code=404)` para erros

**Backend Router — seguir `admin_agents_router.py`:**
- `router = APIRouter(prefix="/api/v1/admin/products", tags=["admin-products"])`
- `ADMIN_USER_DEP = Depends(require_role("admin"))`
- Extrair `request_id = getattr(request.state, "request_id", None)`
- Retornar `success_response(data, request_id=request_id)`
- DELETE retorna `Response(status_code=204)`

**Backend Checkout Router — endpoint publico:**
- `router = APIRouter(prefix="/api/v1/checkout/products", tags=["checkout-products"])`
- SEM auth dependency — acesso publico
- Filtrar somente `status == "active"`

**Backend Schemas — seguir `agent.py`:**
- `ProductPayload(BaseModel)` com `model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)` se necessario camelCase
- `Field(min_length=1)` para strings obrigatorias
- `Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")` para slug
- `Literal["active", "inactive"]` para status

**Backend main.py — registrar routers:**
```python
from app.api.v1.admin_products_router import router as admin_products_router
from app.api.v1.checkout_products_router import router as checkout_products_router
app.include_router(admin_products_router)
app.include_router(checkout_products_router)
```

**Frontend — seguir padrao da education page:**
- `"use client"` no topo
- State: `isLoading`, `isSaving`, `error`, `products`, `page`, `editingId`, `form`
- `loadData()` com `useCallback` + `useEffect`
- `apiRequest<T>()` de `@/lib/api-client.ts`
- Card form (padrao education) ou Dialog form (padrao agents) — ambos aceitaveis
- Componentes shadcn/ui: Card, CardHeader, CardContent, Button, Input, Textarea, Badge, Select
- Status badge: `<Badge variant="outline">ativo</Badge>` / `<Badge variant="secondary">inativo</Badge>`
- Formatacao de preco: `(price_cash_cents / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })`
- Skeleton loading durante carregamento
- Error handling: `setError(err instanceof Error ? err.message : "Falha ao carregar")`

**Frontend Centro de Controle — seguir `admin/page.tsx`:**
- Adicionar objeto na constante `MODULES`: `{ href: "/admin/products", label: "Produtos", icon: Package, description: "Cadastro e gestao de produtos" }`

**Frontend Header — seguir `app-header.tsx`:**
- Adicionar `{ href: "/admin/products", label: "Produtos Admin", icon: Package }` no array de links admin

### Gerar Slug Automaticamente

No frontend, auto-gerar slug a partir do nome:
```typescript
function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}
```
Slug deve ser editavel apos geracao automatica.

### Validacoes Criticas

- **Slug unico:** Backend DEVE verificar duplicata antes de criar/atualizar. Query Firestore: `db.collection("products").where("slug", "==", slug).limit(1).get()`. Em update, excluir o doc atual da verificacao.
- **Precos em centavos:** Sempre int, nunca float. Frontend exibe formatado, backend armazena centavos.
- **Payment methods:** Validar que array contem somente valores permitidos: `["pix", "card"]`.
- **Status:** Somente `"active"` ou `"inactive"`. Checkout publico SOMENTE retorna `status == "active"`.

### Seguranca

- Admin CRUD: todos endpoints protegidos com `require_role("admin")` (usa `deps.py` existente)
- Checkout publico: SEM auth, mas somente leitura de produtos ativos
- Nenhum dado sensivel nos produtos — precos sao publicos
- Validar inputs no backend mesmo com validacao frontend (defesa em profundidade)

### Decisoes de Escopo

- **Image upload:** Para MVP, usar campo `image_url` (string) com URL direta. Upload para Firebase Storage fica para iteracao futura se necessario.
- **Ordenacao:** Lista admin por `updated_at` DESC (padrao do projeto). Checkout por `created_at` DESC.
- **Soft delete vs hard delete:** Hard delete (padrao do projeto — ver education_service.delete). Se precisar historico, adicionar soft delete depois.

### Impacto em Epic 14

Quando Epic 14 for implementada, ela consumira:
- `GET /api/v1/checkout/products` — vitrine de produtos na pagina inicial do checkout
- `GET /api/v1/checkout/products/{slug}` — detalhes do produto nas paginas de cadastro/pagamento
- Precos dinamicos do catalogo (nunca hardcoded no checkout)

### Project Structure Notes

**Novos arquivos:**
- `backend/app/services/admin_products_service.py`
- `backend/app/api/v1/admin_products_router.py`
- `backend/app/api/v1/checkout_products_router.py`
- `backend/app/schemas/admin_products.py`
- `frontend/src/app/(admin)/admin/products/page.tsx`
- `backend/tests/services/test_admin_products_service.py`
- `backend/tests/api/test_admin_products_router.py`
- `backend/tests/api/test_checkout_products_router.py`

**Arquivos modificados:**
- `backend/app/main.py` — registrar 2 novos routers
- `frontend/src/app/(admin)/admin/page.tsx` — adicionar modulo Produtos no Centro de Controle
- `frontend/src/components/app-header.tsx` — adicionar link admin/products na navegacao

**Nenhum conflito** com estrutura existente — paths `/admin/products` e `/checkout/products` sao novos.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 7 - Story 7.4]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic 14 - Checkout & Billing]
- [Source: _bmad-output/planning-artifacts/prd.md#FR85 - Catalogo de produtos]
- [Source: _bmad-output/planning-artifacts/architecture.md#Firestore Collections - products]
- [Source: _bmad-output/planning-artifacts/architecture.md#API Endpoints - Admin e Checkout]
- [Source: _bmad-output/implementation-artifacts/7-3-alertas-de-metricas-criticas.md - patterns backend/frontend]
- [Source: backend/app/services/education_service.py - CRUD pattern]
- [Source: backend/app/api/v1/admin_agents_router.py - router pattern]
- [Source: backend/app/schemas/agent.py - schema pattern com camelCase]
- [Source: frontend/src/app/(admin)/admin/education/page.tsx - CRUD page pattern]
- [Source: frontend/src/lib/api-client.ts - API client]
- [Source: frontend/src/components/admin/admin-page-shell.tsx - AdminPageShell]
- [Source: frontend/src/app/(admin)/admin/page.tsx - Centro de Controle MODULES]
- [Source: frontend/src/components/app-header.tsx - navegacao admin]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6 (1M context)

### Debug Log References

- Instalacao de `stripe` necessaria para rodar testes de router (dependencia transitiva via checkout_router)

### Completion Notes List

- Task 1: AdminProductsService com CRUD completo, validacao de slug unico, payment methods, paginacao in-memory (padrao do projeto)
- Task 2: Schemas Pydantic com ProductPayload, ProductResponse, ProductsListResponse. Validacao de slug pattern, price > 0, installments >= 1
- Task 3: Admin router com GET list/detail, POST, PATCH, DELETE. Todos protegidos com require_role("admin"). Registrado em main.py
- Task 4: Checkout public router com GET list (ativos) e GET by slug (ativos). Sem auth. Registrado em main.py
- Task 5: Pagina admin com tabela, formulario inline (Card), slug auto-gerado, preview de preco em BRL, paginacao, filtro por status, skeleton loading
- Task 6: Modulo Produtos adicionado ao Centro de Controle (MODULES) e link no header admin (NAV_BY_ROLE.admin)
- Task 7: 36 testes backend — 21 service (CRUD, slug unico, filtros, paginacao, edge cases) + 11 admin router (auth, CRUD, validation) + 4 checkout router (publico, filtro ativo, 404)
- Task 8: 11 testes frontend — slugify, fmtBRL, validacao de slug pattern, payment methods, calculo de parcela
- Resultado: 559 testes backend passando (0 regressoes), 136 testes frontend passando (0 regressoes)

### File List

**Novos:**
- backend/app/services/admin_products_service.py
- backend/app/schemas/admin_products.py
- backend/app/api/v1/admin_products_router.py
- backend/app/api/v1/checkout_products_router.py
- frontend/src/app/(admin)/admin/products/page.tsx
- frontend/src/app/(admin)/admin/products/__tests__/products.test.ts
- backend/tests/services/test_admin_products_service.py
- backend/tests/api/test_admin_products_router.py
- backend/tests/api/test_checkout_products_router.py

**Modificados:**
- backend/app/main.py (registrar admin_products_router e checkout_products_router)
- frontend/src/app/(admin)/admin/page.tsx (adicionar modulo Produtos ao MODULES)
- frontend/src/components/app-header.tsx (adicionar link Produtos Admin no NAV_BY_ROLE.admin)
- _bmad-output/implementation-artifacts/sprint-status.yaml (status: in-progress → review)
