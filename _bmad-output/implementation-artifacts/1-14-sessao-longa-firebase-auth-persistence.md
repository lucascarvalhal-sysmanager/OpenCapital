# Story 1.14: Sessao Longa — Firebase Auth Persistence

Status: ready-for-dev

## Story

As a usuario,
I want permanecer logado na plataforma pelo maximo tempo possivel,
So that eu nao precise fazer login repetidamente.

## Acceptance Criteria

1. **AC1 — browserLocalPersistence configurado:** Firebase Auth no frontend usa `setPersistence(browserLocalPersistence)` antes de qualquer chamada `signInWithEmailAndPassword`. Refresh token persiste no localStorage do navegador (~1 ano de duracao padrao Firebase).
2. **AC2 — Sessao sobrevive browser close/reopen:** Usuario que fecha o navegador e reabre permanece autenticado. `onAuthStateChanged` reconhece o usuario ao recarregar a pagina sem necessidade de novo login.
3. **AC3 — ID token auto-refresh:** Firebase SDK renova o ID token automaticamente a cada ~55 minutos. Nenhuma logica manual de refresh necessaria. O hook `use-auth.ts` continua recebendo updates via `onAuthStateChanged`.
4. **AC4 — Logout explicito limpa tudo:** `signOut(auth)` limpa refresh token do localStorage, limpa cookies de sessao (`auth_token`, `user_role`, `must_change_password`, `terms_accepted`, `assessment_completed`), e redireciona para `/login`.
5. **AC5 — Token revogado pelo backend:** Quando backend revoga refresh tokens (via Firebase Admin SDK — ex: refund, acao admin), o proximo refresh falha. `onAuthStateChanged` detecta usuario como `null` e o frontend redireciona para `/login`.
6. **AC6 — Testes unitarios:** Testes para `firebase.ts` validando que `setPersistence` e chamado com `browserLocalPersistence`. Testes para o fluxo de login em `login/page.tsx` validando a chamada de persistence antes do signIn.
7. **AC7 — Zero regressao:** Login, logout, troca de senha, onboarding flow continuam funcionando. Todos os testes existentes passam.

## Tasks / Subtasks

- [ ] Task 1: Configurar `browserLocalPersistence` no Firebase init (AC: 1, 2, 3)
  - [ ] 1.1: Em `frontend/src/lib/firebase.ts`, importar `browserLocalPersistence` e `setPersistence` de `firebase/auth`
  - [ ] 1.2: Criar funcao exportada `ensurePersistence()` que chama `setPersistence(auth, browserLocalPersistence)` — funcao async que retorna Promise
  - [ ] 1.3: Garantir que `ensurePersistence()` e idempotente (pode ser chamada multiplas vezes sem efeito colateral) usando flag interna `persistenceConfigured`
  - [ ] 1.4: Exportar a Promise de configuracao de persistencia para ser `await`-ada antes do signIn

- [ ] Task 2: Atualizar login page para usar persistence (AC: 1, 2)
  - [ ] 2.1: Em `frontend/src/app/login/page.tsx`, importar `ensurePersistence` de `@/lib/firebase`
  - [ ] 2.2: Na funcao `onSubmit`, chamar `await ensurePersistence()` ANTES de `signInWithEmailAndPassword`
  - [ ] 2.3: Garantir que erro em `ensurePersistence` nao bloqueia o login (wrap em try/catch com console.warn)

- [ ] Task 3: Validar logout limpa persistence corretamente (AC: 4)
  - [ ] 3.1: Em `frontend/src/components/app-header.tsx`, confirmar que `handleLogout` chama `signOut(auth)` (ja existente) — signOut limpa o refresh token do localStorage automaticamente
  - [ ] 3.2: Confirmar que cookies sao limpos apos signOut (ja existente)
  - [ ] 3.3: Nenhuma alteracao necessaria no logout — Firebase `signOut` ja limpa localStorage/IndexedDB automaticamente

- [ ] Task 4: Tratar revogacao de token pelo backend (AC: 5)
  - [ ] 4.1: Em `frontend/src/hooks/use-auth.ts`, no callback de `onAuthStateChanged`, quando `user` e `null`, ja executa `clearAuth()` (existente)
  - [ ] 4.2: Em `frontend/src/lib/api-client.ts`, na funcao `apiRequest`, tratar resposta 401 do backend: se 401, chamar `signOut(auth)` e redirecionar para `/login`
  - [ ] 4.3: Adicionar tratamento de erro `auth/user-token-expired` e `auth/user-disabled` no `onAuthStateChanged` error handler (se aplicavel)

- [ ] Task 5: Testes unitarios (AC: 6, 7)
  - [ ] 5.1: Criar/atualizar teste para `firebase.ts` — validar que `ensurePersistence` chama `setPersistence` com `browserLocalPersistence`
  - [ ] 5.2: Criar/atualizar teste para `login/page.tsx` — validar que `ensurePersistence` e chamado antes de `signInWithEmailAndPassword` no fluxo de submit
  - [ ] 5.3: Rodar todos os testes existentes (`npm test` no frontend) — zero regressao

## Dev Notes

### Contexto da Mudanca

A sessao atual do Firebase Auth usa o comportamento padrao que, na web, ja e `browserLocalPersistence` por default desde Firebase JS SDK v9+. No entanto, o codigo atual em `frontend/src/lib/firebase.ts` NAO configura persistence explicitamente. Esta story garante que a persistence e configurada de forma EXPLICITA e documentada, alinhada com a decisao arquitetural (FR92) de sessao longa.

**IMPORTANTE:** No Firebase JS SDK v9+ (modular), `getAuth()` ja usa `indexedDB` persistence por padrao no browser (equivalente a `browserLocalPersistence`). A mudanca principal desta story e tornar isso EXPLICITO no codigo para:
1. Documentar a decisao arquitetural
2. Proteger contra mudancas de default em versoes futuras
3. Garantir que nenhum outro codigo mude a persistence acidentalmente

### Arquivos a Modificar

| Arquivo | Tipo de Mudanca |
|---------|----------------|
| `frontend/src/lib/firebase.ts` | Adicionar `setPersistence(browserLocalPersistence)` + exportar `ensurePersistence()` |
| `frontend/src/app/login/page.tsx` | Chamar `await ensurePersistence()` antes do `signInWithEmailAndPassword` |
| `frontend/src/lib/api-client.ts` | Adicionar tratamento de 401 com signOut + redirect |

### Arquivos Existentes Relevantes (NAO modificar, apenas consultar)

| Arquivo | O que contem |
|---------|-------------|
| `frontend/src/hooks/use-auth.ts` | Hook `useAuth` com `onAuthStateChanged` — ja trata `user === null` corretamente |
| `frontend/src/stores/auth-store.ts` | Zustand store com `setAuth`, `clearAuth`, `setLoading` |
| `frontend/src/components/auth-bootstrap.tsx` | Componente que invoca `useAuth()` no layout raiz |
| `frontend/src/components/app-header.tsx` | Funcao `handleLogout` — ja chama `signOut(auth)` + limpa cookies |
| `frontend/src/lib/route-guards.ts` | Guards de rota baseados em cookies — nao afetado pela persistence |
| `frontend/src/app/onboarding/password/page.tsx` | Pagina de troca de senha — usa `auth.currentUser`, nao faz signIn |

### Implementacao Detalhada

#### firebase.ts — ensurePersistence

```typescript
import { browserLocalPersistence, getAuth, setPersistence, type Auth } from "firebase/auth";

let persistencePromise: Promise<void> | null = null;

export async function ensurePersistence(): Promise<void> {
  if (!auth) return;
  if (!persistencePromise) {
    persistencePromise = setPersistence(auth, browserLocalPersistence);
  }
  return persistencePromise;
}
```

**Por que uma Promise cacheada?** `setPersistence` e async. Se dois logins forem tentados simultaneamente (improvavel, mas possivel), ambos devem esperar a mesma Promise. O cache evita chamadas duplicadas.

#### login/page.tsx — onSubmit

```typescript
async function onSubmit(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  setError(null);
  setIsSubmitting(true);

  try {
    if (!auth) {
      throw new Error("Firebase nao configurado no frontend.");
    }

    // Garantir persistence LOCAL antes do signIn
    try {
      await ensurePersistence();
    } catch (persistenceError) {
      console.warn("Failed to set persistence, proceeding with default:", persistenceError);
    }

    const credential = await signInWithEmailAndPassword(auth, email, password);
    // ... resto do fluxo existente sem alteracao
  }
}
```

#### api-client.ts — tratamento de 401

```typescript
import { signOut } from "firebase/auth";

// Dentro de apiRequest, apos o fetch:
if (response.status === 401) {
  if (auth) {
    await signOut(auth);
  }
  if (typeof window !== "undefined") {
    window.location.href = "/login";
  }
  throw new ApiError("Sessao expirada", 401, "SESSION_EXPIRED");
}
```

### Como Firebase Auth Persistence Funciona

1. **browserLocalPersistence:** Tokens sao armazenados em IndexedDB (Firebase JS SDK v9+). Persistem entre recarregamentos de pagina, abas e fechamento/abertura do browser.
2. **Refresh Token:** Dura ~1 ano. Firebase SDK usa automaticamente para obter novos ID tokens.
3. **ID Token:** Dura ~1 hora. Firebase SDK renova automaticamente ~5 minutos antes da expiracao. A funcao `getIdToken()` retorna token valido (renovando se necessario).
4. **signOut:** Limpa todos os tokens do IndexedDB automaticamente. Nenhuma limpeza manual de localStorage/IndexedDB necessaria.
5. **Token Revogado no Backend:** Quando o backend chama `auth.revoke_refresh_tokens(uid)` (Firebase Admin SDK), o refresh token do usuario e invalidado. Na proxima tentativa de refresh (~55min ou proximo `getIdToken(true)`), Firebase retorna erro e `onAuthStateChanged` emite `null`.

### Cenarios de Teste Manual

1. **Login + fechar browser + reabrir:** Deve permanecer logado
2. **Login + esperar >1h:** ID token deve renovar automaticamente (verificar via Network tab)
3. **Login + logout:** Deve limpar sessao. Reabrir browser nao deve estar logado
4. **Login em aba anonima:** Ao fechar aba anonima, sessao e perdida (esperado — IndexedDB e limpo)
5. **Dois logins simultaneos (2 abas):** Ambos devem funcionar. `onAuthStateChanged` sincroniza entre abas

### Dependencias

- **Nenhuma dependencia externa.** Esta story e independente e pode ser implementada a qualquer momento.
- **Nao depende de Story 1.10 (SendGrid)**, 1.11 (2FA), 1.12 (Devices) ou 1.13 (Gate assinatura).
- **Firebase JS SDK** ja esta instalado no projeto (`firebase/auth` importado em multiplos arquivos).

### Riscos e Mitigacoes

| Risco | Mitigacao |
|-------|-----------|
| Firebase SDK v9+ ja usa local persistence por default | A mudanca e defensiva/explicita. Nao causa regressao. |
| `setPersistence` falhar em browsers restritivos | Try/catch com fallback ao default. Login nao e bloqueado. |
| Token revogado nao detectado imediatamente | Detectado no proximo refresh (~55min max) ou na proxima chamada API (401). Aceitavel. |

### Estimativa

- **Esforco:** Pequeno (2-4 horas)
- **Complexidade:** Baixa — configuracao de SDK, nao logica de negocio
- **Risco de Regressao:** Muito baixo — nao altera fluxos existentes, apenas explicita comportamento default

### FRs Cobertos

- **FR92:** Sessao permanece ativa pelo maximo tempo possivel (Firebase Auth persistence LOCAL com refresh token ~1 ano)
