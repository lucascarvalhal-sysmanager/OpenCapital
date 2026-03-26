# Story 1.13: Gate de Assinatura Ativa e Pagina de Renovacao

Status: ready-for-dev

## Story

As a plataforma,
I want que usuarios sem assinatura ativa nao acessem funcionalidades,
So that apenas assinantes tenham acesso ao produto.

## Acceptance Criteria

1. **AC1 — Frontend middleware verifica subscription:** `route-guards.ts` verifica cookie `subscription_status`. Se `subscription_status` != "active", redireciona para `/renovacao`. Rotas permitidas sem subscription: `/renovacao`, `/profile`, `/logout`, `/login`, `/onboarding/*`, `/forgot-password`, `/reset-password`, `/`, `/faq`, `/artigo`.
2. **AC2 — Cookie subscription_status sincronizado:** `use-auth.ts` extrai custom claim `subscription` do ID token via `getIdTokenResult()` e seta cookie `subscription_status` a cada `onAuthStateChanged`. Limpa cookie no logout.
3. **AC3 — Auth store inclui subscription:** `auth-store.ts` inclui campo `subscription: string | null` no estado. `setAuth` recebe e armazena subscription. `clearAuth` limpa.
4. **AC4 — Backend dependency injection require_active_subscription:** Nova funcao `require_active_subscription` em `deps.py`. Verifica `user.subscription == "active"`. Se nao, retorna 403 `{code: "SUBSCRIPTION_REQUIRED", detail: "Active subscription required"}`. Usada como `Depends()` nos routers protegidos.
5. **AC5 — Backend security.py retorna 403 com codigo semantico:** `verify_access_token` ja rejeita subscription cancelled/expired com 403. Ajustar para usar codigo `SUBSCRIPTION_REQUIRED` (em vez de generico FORBIDDEN) quando o motivo e subscription.
6. **AC6 — Endpoints checkout sao publicos:** Routers `checkout_router.py`, `checkout_products_router.py`, `webhooks_router.py` e `health_router.py` NAO usam `require_active_subscription`. Permanecem acessiveis sem subscription ativa.
7. **AC7 — Pagina /renovacao criada:** Nova rota `/renovacao` no frontend. Layout fullscreen sem sidebar nem navegacao principal (layout group dedicado, fora do `(auth)` group). Mensagem clara: "Sua assinatura expirou" ou "Renove para continuar acessando". Exibe produto(s) disponivel(is) com preco. CTA "Renovar Assinatura" redireciona para `checkout.theopencapital.com.br/[product-slug]`. Link "Sair" para logout.
8. **AC8 — Pagina /renovacao busca produtos via API:** Usa endpoint existente `GET /api/v1/checkout/products` (publico) para listar produtos ativos. Exibe card de produto com nome, descricao e preco.
9. **AC9 — Redirect automatico apos renovacao:** Quando webhook Stripe atualiza custom claims para `subscription=active`, proximo `onAuthStateChanged` detecta mudanca, atualiza cookie `subscription_status`, e middleware permite acesso ao dashboard normalmente.
10. **AC10 — Auth layout verifica subscription:** `(auth)/layout.tsx` verifica subscription status. Se nao ativa, redireciona para `/renovacao` (defense in depth alem do middleware).
11. **AC11 — Testes backend:** Testes unitarios para `require_active_subscription`. Testes para `verify_access_token` com codigo `SUBSCRIPTION_REQUIRED`. Teste de integracao: endpoint protegido retorna 403 para usuario sem subscription.
12. **AC12 — Testes frontend:** Testes para `getRedirectPath` com cenarios de subscription. Testes para pagina `/renovacao` (renderizacao, CTA, logout).

## Tasks / Subtasks

- [ ] Task 1: Backend — Adicionar `require_active_subscription` em `deps.py` (AC: 4)
  - [ ] 1.1: Criar funcao `require_active_subscription(user: UserContext = CURRENT_USER_DEP) -> UserContext` que verifica `user.subscription == "active"`. Se nao, raise `AppException(code="SUBSCRIPTION_REQUIRED", detail="Active subscription required", status_code=403)`
  - [ ] 1.2: Criar `ACTIVE_SUBSCRIPTION_DEP = Depends(require_active_subscription)`
  - [ ] 1.3: Escrever testes unitarios em `tests/test_deps.py` (ou adicionar ao existente): usuario active passa, usuario pending/expired/cancelled/None retorna 403 com code SUBSCRIPTION_REQUIRED

- [ ] Task 2: Backend — Ajustar `security.py` codigo semantico (AC: 5)
  - [ ] 2.1: Em `verify_access_token`, quando subscription == "cancelled", alterar AppException para `code="SUBSCRIPTION_REQUIRED"` (em vez de "FORBIDDEN")
  - [ ] 2.2: Em `verify_access_token`, quando subscription expirou (expires_at < now), alterar AppException para `code="SUBSCRIPTION_REQUIRED"`
  - [ ] 2.3: Atualizar testes em `test_security.py` — verificar que o code retornado e "SUBSCRIPTION_REQUIRED"

- [ ] Task 3: Backend — Proteger routers com `require_active_subscription` (AC: 4, 6)
  - [ ] 3.1: Listar todos os routers que usam `CURRENT_USER_DEP` ou `require_role()`:
    - `agents_router.py` — adicionar `require_active_subscription`
    - `agent_runtime_router.py` — adicionar
    - `agent_flow_router.py` — adicionar
    - `agents_ws_router.py` — adicionar
    - `dashboard_router.py` — adicionar
    - `education_router.py` — adicionar
    - `gamification_router.py` — adicionar
    - `news_router.py` — adicionar
    - `pluggy_router.py` — adicionar
    - `flow_results_router.py` — adicionar
    - `futures_signals_router.py` — adicionar
    - `signals_router.py` — adicionar
  - [ ] 3.2: NAO adicionar em routers publicos: `checkout_router.py`, `checkout_products_router.py`, `webhooks_router.py`, `health_router.py`
  - [ ] 3.3: NAO adicionar em routers admin: `admin_*.py` — admins nao sao traders, nao precisam de subscription gate
  - [ ] 3.4: NAO adicionar em `users_router.py` — endpoint `/me/onboarding-status` e `/me/profile` devem funcionar sem subscription ativa (necessarios para /profile e /renovacao)
  - [ ] 3.5: NAO adicionar em `auth_router.py` — autenticacao deve funcionar independente de subscription
  - [ ] 3.6: Atualizar testes dos routers afetados — adicionar cenario de usuario sem subscription que recebe 403

- [ ] Task 4: Frontend — Adicionar subscription ao auth store (AC: 3)
  - [ ] 4.1: Em `auth-store.ts`, adicionar campo `subscription: string | null` ao `AuthState`
  - [ ] 4.2: Atualizar `initialState`: `subscription: null`
  - [ ] 4.3: Atualizar `setAuth` para receber e setar `subscription`
  - [ ] 4.4: Atualizar `clearAuth` para limpar `subscription`

- [ ] Task 5: Frontend — Sincronizar cookie subscription_status em `use-auth.ts` (AC: 2)
  - [ ] 5.1: Em `onAuthStateChanged`, apos `getIdTokenResult()`, extrair `tokenResult.claims.subscription as string | undefined`
  - [ ] 5.2: `setCookie("subscription_status", subscription ?? "none")`
  - [ ] 5.3: Passar `subscription` no payload de `setAuth()`
  - [ ] 5.4: No bloco de logout (user === null), adicionar `clearCookie("subscription_status")`

- [ ] Task 6: Frontend — Atualizar `route-guards.ts` para verificar subscription (AC: 1)
  - [ ] 6.1: Adicionar `subscriptionStatus?: string` ao tipo `GuardCookies`
  - [ ] 6.2: Apos a verificacao de onboarding (terms + assessment), antes de retornar null para rotas protegidas de trader, verificar: se `subscriptionStatus` existe E `subscriptionStatus !== "active"` E pathname nao esta na whitelist → retornar `/renovacao`
  - [ ] 6.3: Whitelist de rotas sem subscription: `/renovacao`, `/profile`, `/login`, `/onboarding/password`, `/onboarding/terms`, `/onboarding/assessment`, `/logout`, `/forgot-password`, `/reset-password`, `/`, `/faq`, `/artigo`
  - [ ] 6.4: Atualizar `proxy.ts` para ler cookie `subscription_status` e passar para `getRedirectPath`
  - [ ] 6.5: Atualizar testes em `route-guards.test.ts`:
    - Trader com subscription active acessa /dashboard normalmente
    - Trader com subscription pending/expired/cancelled redireciona para /renovacao
    - Trader sem subscription acessa /renovacao sem redirect
    - Trader sem subscription acessa /profile sem redirect
    - Admin/operador ignoram subscription gate (nao sao traders)
    - Trader na /renovacao com subscription active redireciona para /dashboard

- [ ] Task 7: Frontend — Criar pagina `/renovacao` (AC: 7, 8)
  - [ ] 7.1: Criar diretorio `frontend/src/app/renovacao/` (fora dos layout groups `(auth)`, `(admin)`, `(operator)`)
  - [ ] 7.2: Criar `frontend/src/app/renovacao/page.tsx`:
    - Layout fullscreen (sem AppHeader, sem sidebar)
    - Container centralizado com max-w-md
    - Icone ou ilustracao (usar icone Lucide: `ShieldAlert` ou `CalendarX2`)
    - Titulo: "Sua assinatura expirou"
    - Subtitulo: "Renove para continuar acessando a plataforma"
    - Fetch produtos via `GET {NEXT_PUBLIC_API_URL}/api/v1/checkout/products` com auth header
    - Card de produto: nome, descricao, preco formatado BRL
    - CTA botao primario: "Renovar Assinatura" — link para `https://checkout.theopencapital.com.br/[product-slug]`
    - Link discreto "Sair da conta" que chama `signOut(auth)` e redireciona para `/login`
  - [ ] 7.3: Criar `frontend/src/app/renovacao/layout.tsx`: layout minimo sem sidebar, sem header. Apenas children centrado.
  - [ ] 7.4: Escrever testes para pagina de renovacao

- [ ] Task 8: Frontend — Auth layout defense in depth (AC: 10)
  - [ ] 8.1: Em `(auth)/layout.tsx`, apos verificacao de onboarding, adicionar verificacao de subscription:
    - Ler cookie `subscription_status` via `cookieStore.get("subscription_status")?.value`
    - Se trader e subscription_status != "active" e subscription_status existe → `redirect("/renovacao")`
  - [ ] 8.2: Garantir que esta verificacao ocorre APOS verificacao de onboarding (password > terms > assessment > subscription)

- [ ] Task 9: Validacao final (AC: 11, 12)
  - [ ] 9.1: Rodar `ruff check` no backend — zero erros
  - [ ] 9.2: Rodar `pytest` no backend — zero falhas
  - [ ] 9.3: Rodar testes frontend (vitest) — zero falhas
  - [ ] 9.4: Verificar manualmente: fluxo completo de usuario com subscription expired → /renovacao → checkout → webhook → acesso restaurado

## Dev Notes

### Contexto do codebase existente

**Backend — `security.py` (`backend/app/core/security.py`):**
- `UserContext` dataclass ja contem campos `subscription: str | None` e `subscription_expires_at: str | None`
- `verify_access_token()` ja rejeita subscription cancelled (403) e subscription expired (403 + best-effort update de custom claim para "expired")
- O que falta: usar codigo semantico `SUBSCRIPTION_REQUIRED` em vez de generico `FORBIDDEN`, e uma dependency injection dedicada para routers

**Backend — `deps.py` (`backend/app/api/deps.py`):**
- Ja tem `get_current_user` → `CURRENT_USER_DEP`, `require_role()` como pattern
- A nova `require_active_subscription` segue o mesmo pattern: recebe `UserContext`, valida, retorna ou raise
- IMPORTANTE: `require_active_subscription` deve depender de `CURRENT_USER_DEP` (chaining de depends), nao duplicar logica de autenticacao

**Backend — Pattern de `require_active_subscription`:**
```python
def require_active_subscription(user: UserContext = CURRENT_USER_DEP) -> UserContext:
    if user.subscription != "active":
        raise AppException(
            code="SUBSCRIPTION_REQUIRED",
            detail="Active subscription required",
            status_code=403,
        )
    return user

ACTIVE_SUBSCRIPTION_DEP = Depends(require_active_subscription)
```

**Backend — Quais routers proteger:**
- PROTEGER (funcionalidades de trader): `agents_router`, `agent_runtime_router`, `agent_flow_router`, `agents_ws_router`, `dashboard_router`, `education_router`, `gamification_router`, `news_router`, `pluggy_router`, `flow_results_router`, `futures_signals_router`, `signals_router`
- NAO PROTEGER (publicos/admin/checkout): `checkout_router`, `checkout_products_router`, `webhooks_router`, `health_router`, `admin_*_router`, `users_router`, `auth_router`
- DECISAO: Adicionar `require_active_subscription` como dependency no ROUTER level (nao endpoint level) quando possivel, ou em cada endpoint individualmente. Abordagem recomendada: adicionar como parametro extra nos endpoints que ja usam `CURRENT_USER_DEP`, substituindo-o por `ACTIVE_SUBSCRIPTION_DEP` (ja inclui autenticacao via chaining)

**Frontend — `route-guards.ts` (`frontend/src/lib/route-guards.ts`):**
- Funcao pura `getRedirectPath(pathname, cookies, searchParams?)` — facil de testar
- Ja verifica: auth → mustChangePassword → terms → assessment → role-based routing
- A verificacao de subscription deve entrar APOS assessment e ANTES da verificacao de role-based routing (para traders)
- IMPORTANTE: Nao aplicar subscription gate para admin/operador — eles nao sao assinantes
- IMPORTANTE: Verificar subscription APENAS quando `subscriptionStatus` existe no cookie (evitar bloquear usuarios antes do cookie ser setado pelo `onAuthStateChanged`)

**Frontend — `proxy.ts` (`frontend/src/proxy.ts`):**
- Middleware Next.js que le cookies e chama `getRedirectPath`
- Adicionar leitura de `subscription_status` cookie e passar no objeto `GuardCookies`

**Frontend — `use-auth.ts` (`frontend/src/hooks/use-auth.ts`):**
- `onAuthStateChanged` ja faz `getIdTokenResult()` e extrai claims
- Ja seta cookies: `auth_token`, `user_role`, `must_change_password`
- Adicionar: extrair `subscription` de claims, setar cookie `subscription_status`, limpar no logout

**Frontend — `auth-store.ts` (`frontend/src/stores/auth-store.ts`):**
- Zustand store com `uid`, `email`, `role`, `isAuthenticated`, `isLoading`, `mustChangePassword`
- Adicionar `subscription: string | null` seguindo o mesmo pattern

**Frontend — Layout groups:**
- `(auth)` — rotas protegidas de trader (dashboard, agents, education, etc.)
- `(admin)` — rotas de admin
- `(operator)` — rotas de operador
- Pagina `/renovacao` deve ficar FORA desses groups (nao herdar AppHeader/sidebar)
- Criar como `frontend/src/app/renovacao/page.tsx` (top-level, ao lado de `/login`, `/forgot-password`)

**Frontend — Pagina /renovacao:**
- Deve buscar produtos via API: `GET /api/v1/checkout/products` — esse endpoint ja existe e e publico
- CTA de renovacao aponta para `checkout.theopencapital.com.br/[product-slug]` — o checkout e um app separado (workspace `checkout/`)
- O checkout ao processar pagamento via Stripe, o webhook atualiza custom claims para `subscription=active`
- O refresh do token no frontend (automatico ~55min ou manual via `getIdToken(true)`) vai trazer os claims atualizados
- OPCAO: apos clicar no CTA, mostrar mensagem "Apos o pagamento, atualize a pagina" ou implementar polling

### Fluxo de subscription gate (defense in depth)

```
Camada 1: Middleware Next.js (route-guards.ts via proxy.ts)
  → Le cookie subscription_status
  → Se != "active" para trader → redirect /renovacao
  → Rapido, client-side, sem request ao backend

Camada 2: Auth Layout ((auth)/layout.tsx)
  → Server component, le cookie subscription_status
  → Se trader sem subscription ativa → redirect /renovacao
  → Segundo nivel de protecao

Camada 3: Backend (require_active_subscription em deps.py)
  → Verifica custom claims no ID token via Firebase Admin SDK
  → Se subscription != "active" → 403 SUBSCRIPTION_REQUIRED
  → Protecao definitiva, impossivel bypassar
```

### Custom claims lifecycle

```
1. Checkout: usuario paga → webhook Stripe → backend seta custom claims {subscription: "active", subscription_expires_at: +365d}
2. Uso normal: verify_access_token verifica claims a cada request. Frontend le claims via getIdTokenResult()
3. Expiracao: verify_access_token detecta expires_at < now → seta claim {subscription: "expired"} (best-effort) → 403
4. Reembolso: webhook charge.refunded → backend seta {subscription: "cancelled"} + revoga refresh tokens
5. Renovacao: usuario paga novamente → webhook → backend seta {subscription: "active", subscription_expires_at: +365d}
6. Frontend: onAuthStateChanged → getIdTokenResult() → extrai subscription → seta cookie → middleware redireciona
```

### Cuidados com a implementacao

1. **Avoid redirect loops:** Se usuario sem subscription esta em `/renovacao`, NAO redirecionar para `/renovacao` novamente. A whitelist deve incluir `/renovacao`.
2. **Cookie timing:** O cookie `subscription_status` e setado pelo `onAuthStateChanged` no client. Na primeira carga (SSR), o cookie pode nao existir ainda. NAO bloquear quando cookie nao existe — tratar ausencia como "ainda carregando", nao como "sem subscription".
3. **Admin/operador:** Esses roles nao tem subscription — nao aplicar gate para eles. Verificar `isTrader` antes de checar subscription.
4. **Onboarding ordering:** A sequencia de verificacoes no middleware deve ser: auth → mustChangePassword → terms → assessment → subscription → role routing. Subscription gate vem APOS onboarding completo.
5. **ID token refresh:** Custom claims sao propagados no ID token. Apos webhook atualizar claims, o proximo token refresh (~55min) trara os novos claims. Para experiencia imediata apos pagamento, considerar `getIdToken(true)` (force refresh) na pagina de renovacao com polling ou apos redirect de volta do checkout.
6. **Backend: nao duplicar logica:** `require_active_subscription` deve depender de `CURRENT_USER_DEP`, nao reimplementar verificacao de token. O chaining de Depends cuida disso.
7. **Testes de routers:** Ao adicionar `ACTIVE_SUBSCRIPTION_DEP` nos routers, os testes existentes que mockam `get_current_user` com subscription="active" devem continuar passando. Verificar que o mock retorna UserContext com subscription="active".

### Resposta de erro padrao (backend)

Seguir o wrapper pattern existente em `response.py`. O middleware de erro em `main.py` converte `AppException` para o formato padrao. O frontend deve interpretar `error.code === "SUBSCRIPTION_REQUIRED"` para redirecionar para `/renovacao`.

```json
{
  "error": {
    "code": "SUBSCRIPTION_REQUIRED",
    "detail": "Active subscription required"
  },
  "meta": {
    "timestamp": "2026-03-26T...",
    "request_id": "uuid"
  }
}
```

### Arquivos a criar

- `frontend/src/app/renovacao/page.tsx` — pagina de renovacao
- `frontend/src/app/renovacao/layout.tsx` — layout minimo (sem header/sidebar)

### Arquivos a modificar

**Backend:**
- `backend/app/api/deps.py` — adicionar `require_active_subscription`, `ACTIVE_SUBSCRIPTION_DEP`
- `backend/app/core/security.py` — alterar codigo de erro para `SUBSCRIPTION_REQUIRED`
- `backend/app/api/v1/agents_router.py` — substituir `CURRENT_USER_DEP` por `ACTIVE_SUBSCRIPTION_DEP` nos endpoints de trader
- `backend/app/api/v1/agent_runtime_router.py` — idem
- `backend/app/api/v1/agent_flow_router.py` — idem
- `backend/app/api/v1/agents_ws_router.py` — idem
- `backend/app/api/v1/dashboard_router.py` — idem
- `backend/app/api/v1/education_router.py` — idem
- `backend/app/api/v1/gamification_router.py` — idem
- `backend/app/api/v1/news_router.py` — idem
- `backend/app/api/v1/pluggy_router.py` — idem
- `backend/app/api/v1/flow_results_router.py` — idem
- `backend/app/api/v1/futures_signals_router.py` — idem
- `backend/app/api/v1/signals_router.py` — idem
- `backend/tests/test_security.py` — atualizar assertions de codigo de erro
- `backend/tests/` — atualizar testes dos routers afetados (mock UserContext com subscription)

**Frontend:**
- `frontend/src/stores/auth-store.ts` — adicionar campo subscription
- `frontend/src/hooks/use-auth.ts` — extrair e setar subscription cookie
- `frontend/src/lib/route-guards.ts` — adicionar verificacao de subscription
- `frontend/src/lib/route-guards.test.ts` — adicionar cenarios de subscription
- `frontend/src/proxy.ts` — ler cookie subscription_status
- `frontend/src/app/(auth)/layout.tsx` — verificacao de subscription (defense in depth)
