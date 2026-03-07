# Story 1.5: Onboarding - Termos de Uso e Disclaimer

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a novo usuario,
I want aceitar os termos de uso e disclaimer de risco antes de acessar a plataforma,
so that eu esteja ciente dos riscos e a plataforma tenha conformidade legal.

## Acceptance Criteria

1. Dado um usuario autenticado que ainda nao aceitou os termos, quando tenta acessar qualquer rota protegida, entao e redirecionado para `/onboarding/terms`.
2. A pagina `/onboarding/terms` exibe termos de uso completos e disclaimer de risco financeiro.
3. A pagina possui checkbox de aceite obrigatorio e botao de confirmar desabilitado ate o aceite.
4. Ao confirmar, a API salva no usuario `termsAccepted: true` e `termsAcceptedAt: timestamp`.
5. No mesmo fluxo de confirmacao, consentimento LGPD e registrado.
6. Apos confirmacao bem-sucedida, usuario e redirecionado para o proximo passo do onboarding (assessment) ou dashboard quando assessment ja estiver completo.
7. Dado usuario que ja aceitou os termos, quando acessa a plataforma, entao nao e redirecionado para `/onboarding/terms`.

## Tasks / Subtasks

- [x] Implementar contratos backend de onboarding (AC: 4, 5, 6, 7)
- [x] Criar `backend/app/api/v1/users_router.py` com:
- [x] `GET /api/v1/users/me/onboarding-status` retornando `terms_accepted`, `terms_accepted_at`, `assessment_completed`
- [x] `POST /api/v1/users/me/terms-consent` persistindo aceite e consentimento
- [x] Registrar router em `backend/app/main.py` sem quebrar rotas existentes
- [x] Implementar service dedicado para perfil/onboarding (AC: 4, 5)
- [x] Criar `backend/app/services/user_service.py` (ou modulo equivalente) para encapsular Firestore Admin SDK
- [x] Persistir campos com escrita idempotente (aceite repetido nao cria estado invalido)
- [x] Salvar metadados legais minimos: `terms_version`, `lgpd_consent_version`, `consent_source`
- [x] Implementar guard de rotas protegidas no frontend (AC: 1, 7)
- [x] Adicionar `frontend/src/proxy.ts` (matcher para rotas autenticadas) para bloquear usuario sem sessao e impedir acesso indevido
- [x] No layout autenticado (`frontend/src/app/(auth)/layout.tsx`), adicionar gate de onboarding (consulta onboarding-status e redireciona para `/onboarding/terms` quando necessario)
- [x] Construir pagina de termos (AC: 2, 3, 6)
- [x] Criar `frontend/src/app/onboarding/terms/page.tsx` com texto legal, checkbox obrigatorio, estado de submit e tratamento de erro
- [x] Integrar confirmacao com API REST (nunca escrita direta no Firestore)
- [x] Garantir redirecionamento para `/onboarding/assessment` ou `/dashboard` conforme status
- [x] Observabilidade e conformidade (AC: 4, 5)
- [x] Log estruturado de aceite com `request_id`, `user_id`, `terms_version` (sem dados sensiveis desnecessarios)
- [x] Criar evento de auditoria para trilha legal (colecao de audit logs ou trilha equivalente definida pela arquitetura)
- [x] Testes automatizados (AC: 1-7)
- [x] Backend: `backend/tests/api/test_users_onboarding.py` cobrindo sucesso, nao autenticado, payload invalido e idempotencia
- [x] Frontend: testes de UI para checkbox/botao e fluxo de redirecionamento basico

## Dev Notes

### Contexto do Desenvolvedor

- Esta story fecha o gap legal/compliance antes do uso do produto por novos traders.
- O repositorio ja possui autenticacao base (Story 1.3) e webhook de provisionamento (Story 1.4); agora o foco e gate de onboarding por aceite legal.
- No estado atual do frontend, ha rota `/onboarding/password`, mas ainda nao existe `/onboarding/terms`. Esta entrega cria esse passo e aplica bloqueio real de acesso.

### Requisitos Tecnicos

- O backend deve ser a unica fonte da verdade para status de aceite de termos.
- Persistir no documento do usuario:
- `terms_accepted: true`
- `terms_accepted_at: server timestamp`
- `terms_version`
- `lgpd_consent: true`
- `lgpd_consent_at: server timestamp`
- `lgpd_consent_version`
- O frontend deve consumir API REST para leitura/escrita de onboarding; nao escrever Firestore direto.
- Fluxo de redirecionamento:
- sem termos -> `/onboarding/terms`
- termos aceitos e assessment pendente -> `/onboarding/assessment`
- termos aceitos e assessment completo -> `/dashboard`
- Garantir comportamento idempotente em reenvio da confirmacao (ex: duplo clique, retry de rede).

### Conformidade Arquitetural

- Seguir boundaries do `architecture.md`:
- Router em `backend/app/api/v1/`
- Regra de negocio em `backend/app/services/`
- Uso de Firebase Admin SDK apenas no backend
- Manter API response wrapper padronizado (`success_response` / `error_response`).
- Manter naming conventions:
- Python/JSON backend: `snake_case`
- TypeScript frontend: `camelCase` com transformacoes de camada quando necessario.

### Requisitos de Bibliotecas e Frameworks

- Firebase Admin SDK (Python):
- `set_custom_user_claims` sobrescreve claims existentes; esta story nao deve depender de custom claim para estado de termos.
- Claims sao para RBAC/acesso, nao para armazenar dados extensos de perfil/consentimento.
- Limite de payload de custom claims: 1000 bytes (nao usar para texto de termos/consentimento).
- Next.js App Router:
- route groups `(auth)` sao organizacionais e nao entram na URL final.
- redirecionamentos podem ser feitos via middleware (`NextResponse.redirect`) e via `redirect()` em renderizacao server-side.
- FastAPI:
- manter dependencies de autenticacao (`Depends`) para proteger endpoints de onboarding.
- testes com `fastapi.testclient.TestClient` + `pytest`.

### Requisitos de Estrutura de Arquivos

- Novos arquivos esperados:
- `backend/app/api/v1/users_router.py`
- `backend/app/services/user_service.py`
- `backend/tests/api/test_users_onboarding.py`
- `frontend/src/app/onboarding/terms/page.tsx`
- `frontend/src/proxy.ts`
- Ajustes esperados:
- `backend/app/main.py` para incluir `users_router`
- `frontend/src/app/(auth)/layout.tsx` para gate de onboarding
- `frontend/src/hooks/use-auth.ts` ou hook especifico de onboarding para sincronizar estado e cookies necessarios

### Requisitos de Testes

- Usuario autenticado sem `terms_accepted`:
- tentativa de acesso a rota protegida redireciona para `/onboarding/terms`.
- Submit de termos sem checkbox:
- botao desabilitado no frontend e backend rejeita payload invalido.
- Submit valido:
- API retorna sucesso, persiste timestamps e versoes, registra consentimento LGPD.
- Reenvio do mesmo consentimento:
- comportamento idempotente (sem erro 500, sem corrupcao de estado).
- Usuario com termos aceitos:
- nao sofre redirecionamento para `/onboarding/terms`.

### Previous Story Intelligence

- Story 1.4 consolidou padrao de:
- service layer dedicada para logica critica
- idempotencia para fluxos com retries
- logs estruturados com `request_id`
- wrappers padronizados de API
- Esta story deve reaplicar os mesmos padroes para aceite legal (especialmente idempotencia + trilha auditavel).
- Story 1.3 definiu RBAC e protecao de rotas por role; onboarding de termos deve funcionar como camada adicional de gate sem quebrar RBAC.

### Git Intelligence Summary

- Commits recentes:
- `9b584a6` feat(auth): implement story 1.3 firebase auth and rbac
- `15e1c1b` feat(ci): finalize story 1.2 and remove local deploy scripts
- `b0dc663` fix(backend): bind uvicorn to Cloud Run PORT env
- `b3ef080` chore(ci): split runtime SA vars for frontend and backend
- `157a8d0` chore(ci): unify runtime SA variable by environment
- Implicacao:
- manter padroes recentes de auth sem regressao
- evitar alteracoes que afetem deploy/runtime Cloud Run
- manter mudanças focadas em onboarding + compliance.

### Latest Tech Information

- Firebase custom claims:
- sao apropriadas para controle de acesso e propagam no ID token em novo login/refresh
- atualizacao de claims sobrescreve objeto de claims; merge manual e obrigatorio quando necessario
- payload de claims limitado (1000 bytes), reforcando que consentimento/termos deve ficar no Firestore
- Firebase token validation:
- backend deve validar token e pode verificar revogacao com `verify_id_token(..., check_revoked=True)` quando aplicavel
- Next.js App Router (2026 docs):
- route groups continuam apenas organizacionais
- middleware/proxy deve usar matcher preciso para evitar impacto em rotas estaticas/_next
- FastAPI:
- `TestClient` (baseado em HTTPX) segue caminho oficial para testes de rotas.

### Project Context Reference

- Nenhum arquivo `project-context.md` foi encontrado no workspace.
- Contexto utilizado:
- `_bmad-output/planning-artifacts/epics.md` (Epic 1 / Story 1.5)
- `_bmad-output/planning-artifacts/architecture.md` (boundaries, naming, wrappers, estrutura)
- `_bmad-output/planning-artifacts/prd.md` (FR4, FR51)
- `_bmad-output/planning-artifacts/ux-design-specification.md` (onboarding e UX de formularios/acessibilidade)
- `_bmad-output/implementation-artifacts/1-4-webhooks-hotmart-provisionamento-e-revogacao.md` (padroes reutilizaveis)

### Story Completion Status

- Status final da story: `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-15-Onboarding---Termos-de-Uso-e-Disclaimer]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Form-Patterns]
- [Source: _bmad-output/implementation-artifacts/1-4-webhooks-hotmart-provisionamento-e-revogacao.md]
- [Source: https://firebase.google.com/docs/auth/admin/custom-claims]
- [Source: https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth]
- [Source: https://nextjs.org/docs/app/api-reference/file-conventions/route-groups]
- [Source: https://nextjs.org/docs/14/pages/building-your-application/routing/redirecting]
- [Source: https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-in-path-operation-decorators/]
- [Source: https://fastapi.tiangolo.com/tutorial/testing/]

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- Implementacao executada com TDD: testes falhando primeiro em `backend/tests/api/test_users_onboarding.py` e `frontend/src/lib/route-guards.test.ts`.
- Validacoes executadas: `../.venv/bin/pytest -q` (backend), `npm test`, `npm run lint`, `npm run type-check` (frontend).

### Completion Notes List

- Story 1.5 criada com guardrails de compliance, redirecionamento de onboarding e persistencia legal idempotente.
- Contexto de codigo atual incorporado (rotas/layouts existentes) para reduzir ambiguidade de implementacao.
- Incluidas referencias tecnicas atuais para evitar uso incorreto de custom claims e middleware.
- Implementados endpoints de onboarding com autenticação e resposta padronizada: `GET /api/v1/users/me/onboarding-status` e `POST /api/v1/users/me/terms-consent`.
- Implementado `UserService` com persistencia idempotente de aceite de termos/LGPD e metadados legais (`terms_version`, `lgpd_consent_version`, `consent_source`).
- Adicionado log estruturado de consentimento com `request_id`, `user_id`, `terms_version` e trilha de auditoria em `audit_logs`.
- Frontend atualizado com gate de onboarding em layout autenticado, middleware dedicado e página `/onboarding/terms` com checkbox obrigatório e submit controlado.
- Redirecionamento pós-aceite implementado para `/onboarding/assessment` ou `/dashboard` conforme `assessment_completed`.

### File List

- _bmad-output/implementation-artifacts/1-5-onboarding-termos-de-uso-e-disclaimer.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/app/api/v1/users_router.py
- backend/app/main.py
- backend/app/services/user_service.py
- backend/tests/api/test_users_onboarding.py
- frontend/src/app/(auth)/layout.tsx
- frontend/src/app/onboarding/assessment/page.tsx
- frontend/src/app/onboarding/terms/page.tsx
- frontend/src/hooks/use-auth.ts
- frontend/src/lib/onboarding.test.ts
- frontend/src/lib/onboarding.ts
- frontend/src/lib/route-guards.test.ts
- frontend/src/lib/route-guards.ts
- frontend/src/proxy.ts

## Change Log

- 2026-03-07: Story 1.5 implementada end-to-end com contratos backend de onboarding, persistencia legal idempotente, trilha de auditoria, guard de rotas no frontend, página de termos e suíte de testes automatizados.
