# Story 1.3: Autenticacao Firebase e RBAC

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a usuario da plataforma,
I want fazer login com minhas credenciais e ter acesso baseado no meu role,
so that eu acesse apenas as funcionalidades permitidas para meu perfil.

## Acceptance Criteria

1. Dado um usuario com conta criada no Firebase Auth, quando acessa `/login`, entao o formulario aceita email e senha e autentica via Firebase JS SDK.
2. `onAuthStateChanged` mantem estado sincronizado no frontend, e o auth store (Zustand) armazena `user`, `role` e status de sessao.
3. O frontend obtem ID token e envia no header `Authorization: Bearer <token>` para todo endpoint protegido do backend.
4. Rotas protegidas no frontend aplicam controle por role usando `proxy.ts` (Next.js 16) + layouts de segmento:
   - `(auth)` para usuario autenticado
   - `(operator)` apenas role `operador`
   - `(admin)` apenas role `admin`
5. Backend implementa `get_current_user` e `require_role` (em `backend/app/api/deps.py`) com verificacao de token Firebase Admin SDK.
6. Todo endpoint protegido valida token e aplica RBAC por custom claims (`trader`, `operador`, `admin`, `suporte`).
7. Se `subscription` estiver `cancelled` (custom claim), backend retorna `403` para recursos protegidos.
8. Fluxo de troca de senha obrigatoria no primeiro login existe em `/onboarding/password` e bloqueia progresso ate conclusao.
9. Rate limiting por IP + usuario esta ativo no backend para endpoints de auth e endpoints sensiveis.
10. Protecoes de seguranca HTTP continuam ativas e ampliadas (headers, CSRF strategy para rotas state-changing, validacao de origem/cookies conforme arquitetura).

## Tasks / Subtasks

- [x] Frontend auth foundation (AC: 1, 2, 3)
- [x] Instalar e configurar Firebase JS SDK no frontend (`src/lib/firebase.ts`)
  - [x] Configurar `getAuth` e inicializacao unica do app Firebase
  - [x] Criar hook/store de auth (`use-auth.ts` + store Zustand)
  - [x] Implementar login page em `src/app/login/page.tsx`
- [x] Proteger rotas com convencao Next.js 16 (AC: 4)
  - [x] Criar `frontend/src/proxy.ts` (nao `middleware.ts`)
  - [x] Implementar redirects para `/login` quando sem sessao
  - [x] Implementar guardas por role para segmentos `(operator)` e `(admin)`
- [x] Backend token verification + RBAC (AC: 5, 6, 7)
  - [x] Criar `backend/app/core/security.py` para parse/verificacao de Bearer token
  - [x] Criar `backend/app/api/deps.py` com `get_current_user` e `require_role`
  - [x] Integrar verificacao nos routers protegidos existentes/futuros
  - [x] Garantir retorno `401/403` padronizado com wrapper de erro atual
- [x] Password onboarding flow (AC: 8)
  - [x] Criar pagina `src/app/onboarding/password/page.tsx`
  - [x] Definir flag de primeiro acesso no documento `users/{uid}` e/ou custom claim
  - [x] Redirecionar usuario autenticado para troca de senha quando obrigatorio
- [x] Hardening de seguranca (AC: 9, 10)
  - [x] Adicionar estrategia de rate limiting para FastAPI (por IP e por UID)
  - [x] Revisar CSRF para chamadas mutaveis (cookie/token strategy ou header anti-CSRF)
  - [x] Preservar/estender headers de seguranca ja existentes no backend
- [x] Testes automatizados (AC: 1-10)
  - [x] Backend: testes de `verify_id_token`, `require_role`, `subscription=cancelled`, `401/403`
  - [x] Backend: teste de rate limiting e de headers de seguranca
  - [x] Frontend: testes de redirect/protecao de rota por role (unit/integration)

## Dev Notes

### Contexto do Desenvolvedor

- Esta story inaugura a camada de autenticacao/autorizacao do produto e e pre-requisito para os fluxos de onboarding e para todos os epicos seguintes.
- A arquitetura define Firebase Auth + custom claims como fonte unica de identidade e RBAC.
- O backend atual ainda nao possui `deps.py`, `security.py` ou routers de dominio completos; esta story deve criar os blocos reutilizaveis para os proximos endpoints.

### Requisitos Tecnicos

- Frontend
  - Stack atual: Next.js `16.0.10`, React `19.2.0`, TypeScript `5.9.2`.
  - Adicionar dependencias necessarias: `firebase` (client SDK) e `zustand`.
  - `onAuthStateChanged` deve ser a fonte de verdade de sessao no cliente.
  - `getIdToken()` deve alimentar `Authorization` no `api-client`.
- Backend
  - Stack atual: FastAPI `0.135.0`, firebase-admin `7.1.0`.
  - `verify_id_token` deve validar assinatura, expiracao e projeto.
  - RBAC por claims deve bloquear acesso antes de executar regra de negocio.

### Conformidade Arquitetural

- Seguir estrutura prevista em `architecture.md`:
  - `backend/app/core/security.py`
  - `backend/app/api/deps.py`
  - `frontend/src/lib/firebase.ts`
  - `frontend/src/hooks/use-auth.ts`
  - rotas em `frontend/src/app/login` e `frontend/src/app/onboarding/password`
- Frontend nao escreve direto no Firestore para dados sensiveis de auth/perfil sem passar por API backend.
- Toda resposta de erro backend deve continuar no wrapper padrao (`error + meta`).

### Requisitos de Bibliotecas e Frameworks

- Next.js 16: usar `proxy.ts` (file convention atual) para protecao de rotas na borda.
- Firebase Web SDK: usar `onAuthStateChanged` para observacao de sessao e `getIdToken` para backend auth.
- Firebase Admin SDK Python: usar `verify_id_token(..., check_revoked=True)` nos caminhos que exigem revogacao.

### Requisitos de Estrutura de Arquivos

- Frontend (novos/esperados)
  - `frontend/src/proxy.ts`
  - `frontend/src/lib/firebase.ts`
  - `frontend/src/hooks/use-auth.ts`
  - `frontend/src/stores/auth-store.ts` (se separar estado)
  - `frontend/src/app/login/page.tsx`
  - `frontend/src/app/onboarding/password/page.tsx`
- Backend (novos/esperados)
  - `backend/app/core/security.py`
  - `backend/app/api/deps.py`
  - `backend/tests/test_auth_security.py` (novo)

### Requisitos de Testes

- Backend
  - `verify_id_token` invalido/expirado/revogado -> `401`.
  - Role insuficiente -> `403`.
  - `subscription=cancelled` -> `403`.
  - Rate limiting em endpoint de auth -> `429`.
- Frontend
  - Usuario sem sessao em rota protegida -> redirect `/login`.
  - Usuario `trader` tentando rota `(admin)` -> redirect/forbidden UX.
  - Usuario autenticado com `must_change_password=true` -> redirect `/onboarding/password`.

### Previous Story Intelligence

- Story 1.2 deixou padrao de pipelines, deploy e separacao DEV/PROD; manter variaveis de ambiente de auth por ambiente e sem placeholders.
- Story 1.1 estabeleceu baseline de seguranca (`X-Content-Type-Options`, `X-Frame-Options`, CORS restritivo em producao) e isso nao pode regredir.

### Git Intelligence Summary

- Commits recentes indicam foco em Cloud Run/CI e consolidacao de runtime SA; nao reintroduzir stack legada (JWT proprio, DB relacional) no auth.
- O repositorio esta no ponto ideal para introduzir auth modular antes da expansao de routers de negocio.

### Latest Tech Information

- Next.js 16 (docs oficiais) depreca `middleware.ts` e renomeia para `proxy.ts`; implementar guardas com a convencao nova para evitar debt imediato.
- Firebase recomenda enviar ID token via HTTPS para backend e validar com Admin SDK (`verify_id_token`) antes de autorizar acesso.
- Custom claims no Firebase Admin SDK sao o mecanismo oficial para RBAC e propagam via ID token apos refresh/sign-in.

### Project Context Reference

- Nenhum `project-context.md` foi encontrado no workspace atual.
- Contexto consolidado desta story:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 1 / Story 1.3)
  - `_bmad-output/planning-artifacts/architecture.md` (Auth, RBAC, structure patterns)
  - `_bmad-output/planning-artifacts/prd.md` (FR2, FR50, NFR de seguranca)
  - `_bmad-output/planning-artifacts/ux-design-specification.md` (onboarding e controle de acesso)

### Story Completion Status

- Status final da story: `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-13-Autenticacao-Firebase-e-RBAC]
- [Source: _bmad-output/planning-artifacts/architecture.md#Authentication--Security]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/prd.md#MVP--Plataforma--Infraestrutura-de-Agentes-Phase-1]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Onboarding]
- [Source: https://nextjs.org/docs/app/api-reference/file-conventions/middleware]
- [Source: https://nextjs.org/docs/messages/middleware-to-proxy]
- [Source: https://firebase.google.com/docs/auth/admin/verify-id-tokens]
- [Source: https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth]
- [Source: https://firebase.google.com/docs/auth/web/manage-users]
- [Source: https://www.starlette.io/middleware/]

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- `/Users/agoncalves/Dev/repos/suriel/ia-finance-app/.venv/bin/python -m pytest -q` (12 passed)
- `/Users/agoncalves/Dev/repos/suriel/ia-finance-app/.venv/bin/python -m ruff check .` (all checks passed)
- `npm run lint` (frontend ok)
- `npm run type-check` (frontend ok)
- `npm test` (frontend vitest: 6 passed)

### Completion Notes List

- Story 1.3 criada com guardrails completos para Firebase Auth + RBAC.
- Incluida orientacao especifica para Next.js 16 (`proxy.ts`) e validacao backend com Firebase Admin SDK.
- Incluidos requisitos de testes para evitar regressao de seguranca e autorizacao.
- Implementada camada de auth no frontend com Firebase SDK, Zustand e listener `onAuthStateChanged`.
- Implementado `proxy.ts` com guardas de autenticacao, role (`admin`/`operador`) e redirecionamento de troca de senha obrigatoria.
- Implementado backend de seguranca com `security.py`, `deps.py`, `auth_router.py`, rate limiting e estrategia CSRF por Origin/header.
- Criada suite `backend/tests/test_auth_security.py` cobrindo 401/403, role guard, subscription cancelada e 429 por rate limit.
- Criado `frontend/src/lib/route-guards.test.ts` com Vitest cobrindo redirects de auth, role e `must_change_password`.

### File List

- _bmad-output/implementation-artifacts/1-3-autenticacao-firebase-e-rbac.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/.env.example
- backend/app/api/deps.py
- backend/app/api/v1/auth_router.py
- backend/app/core/config.py
- backend/app/core/firebase.py
- backend/app/core/rate_limit.py
- backend/app/core/security.py
- backend/app/main.py
- backend/tests/test_auth_security.py
- frontend/package-lock.json
- frontend/package.json
- frontend/src/app/(admin)/admin/page.tsx
- frontend/src/app/(auth)/dashboard/page.tsx
- frontend/src/app/(auth)/layout.tsx
- frontend/src/app/(operator)/operator/page.tsx
- frontend/src/app/layout.tsx
- frontend/src/app/login/page.tsx
- frontend/src/app/onboarding/password/page.tsx
- frontend/src/components/auth-bootstrap.tsx
- frontend/src/hooks/use-auth.ts
- frontend/src/lib/api-client.ts
- frontend/src/lib/firebase.ts
- frontend/src/lib/route-guards.test.ts
- frontend/src/lib/route-guards.ts
- frontend/src/proxy.ts
