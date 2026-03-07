# Story 1.6: Assessment de Nivel e Configuracao do Ambiente

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a novo trader,
I want completar um assessment que classifique meu nivel,
so that a plataforma se adapte ao meu conhecimento e experiencia.

## Acceptance Criteria

1. Dado um usuario que aceitou os termos mas nao completou o assessment, quando acessa a plataforma, entao e redirecionado para `/onboarding/assessment`.
2. A pagina `/onboarding/assessment` exibe questionario com perguntas sobre experiencia de trading e conhecimento financeiro.
3. Ao finalizar o questionario, o sistema classifica o trader como `iniciante`, `intermediario` ou `avancado`.
4. O resultado e salvo no perfil com `trader_level`, `assessment_completed: true` e `assessment_completed_at: timestamp`.
5. No mesmo fluxo, ambiente e configurado automaticamente com perfil de conteudo/missoes adequado ao nivel.
6. Apos sucesso na confirmacao, usuario e redirecionado para `/dashboard`.
7. Dado usuario que ja completou o assessment, quando acessa a plataforma, entao nao e redirecionado para `/onboarding/assessment`.
8. O nivel do trader pode ser visualizado no perfil de usuario (mesmo que inicialmente seja somente via endpoint/perfil backend para uso por telas futuras).

## Tasks / Subtasks

- [x] Implementar contratos backend de assessment (AC: 3, 4, 5, 6, 8)
- [x] Criar/atualizar `backend/app/api/v1/users_router.py` com:
- [x] `POST /api/v1/users/me/assessment` recebendo respostas obrigatorias e persistindo resultado
- [x] `GET /api/v1/users/me/profile` (ou extensao de endpoint existente) retornando `trader_level`, `assessment_completed`, `assessment_completed_at`
- [x] Garantir resposta padronizada com `success_response` e campo `next_step` apontando para `/dashboard`
- [x] Implementar regras de classificacao e persistencia no service (AC: 3, 4, 5)
- [x] Estender `backend/app/services/user_service.py` com metodo dedicado de assessment
- [x] Definir classificacao deterministica (`iniciante`, `intermediario`, `avancado`) baseada nas respostas
- [x] Persistir campos de configuracao automatica de ambiente (ex: `education_profile_level`, `mission_profile_level`)
- [x] Garantir idempotencia/reprocessamento seguro (reenvio nao quebra estado, nao gera inconsistencias)
- [x] Observabilidade e auditoria de compliance operacional (AC: 4, 5)
- [x] Log estruturado com `request_id`, `user_id`, `trader_level`
- [x] Registrar evento em `audit_logs` para trilha de configuracao de ambiente
- [x] Implementar UX do assessment em wizard (AC: 1, 2, 6, 7)
- [x] Evoluir `frontend/src/app/onboarding/assessment/page.tsx` para questionario real (1 pergunta por tela)
- [x] Usar opcoes em formato de cards selecionaveis, sem opcao de pular pergunta
- [x] Exibir progresso (ex: `passo x/total`) e navegacao `Voltar`/`Proximo`
- [x] Integrar submit final com `POST /api/v1/users/me/assessment` via API REST
- [x] Atualizar guard de onboarding para fluxo completo (AC: 1, 7)
- [x] Ajustar `frontend/src/proxy.ts` para manter bloqueio de usuarios sem assessment em rotas protegidas
- [x] Ajustar `frontend/src/app/(auth)/layout.tsx` para redirecionamentos coerentes com status de assessment
- [x] Garantir que usuario com assessment completo nao volte para `/onboarding/assessment`
- [x] Testes automatizados (AC: 1-8)
- [x] Backend: `backend/tests/api/test_users_assessment.py` cobrindo sucesso, nao autenticado, payload invalido, classificacao e idempotencia
- [x] Frontend: testes de funcoes de wizard/validacao e regras de redirecionamento relacionadas ao assessment

## Dev Notes

### Contexto do Desenvolvedor

- Story 1.5 entregou gate de termos + endpoint de onboarding-status e estabeleceu padroes de persistencia legal, audit logs e guard de rotas.
- Esta story 1.6 completa o onboarding inicial e fecha a sequencia: senha -> termos -> assessment -> dashboard.
- O arquivo `frontend/src/app/onboarding/assessment/page.tsx` ja existe como placeholder e deve ser evoluido para wizard funcional sem quebrar build.

### Requisitos Tecnicos

- Backend continua como unica fonte da verdade para estado de onboarding.
- Persistir no documento do usuario (Firestore, `snake_case`):
- `trader_level` (`iniciante` | `intermediario` | `avancado`)
- `assessment_completed: true`
- `assessment_completed_at: timestamp`
- `assessment_version`
- `assessment_answers` (apenas dados necessarios para reproducao/auditoria, sem excesso sensivel)
- `education_profile_level` e `mission_profile_level` para configuracao automatica de ambiente
- Fluxo de redirect esperado:
- sem termos -> `/onboarding/terms`
- termos aceitos e sem assessment -> `/onboarding/assessment`
- termos aceitos e assessment completo -> `/dashboard`
- O frontend deve consumir API REST para leitura/escrita; nao escrever Firestore diretamente.

### Conformidade Arquitetural

- Manter boundaries definidos em `architecture.md`:
- Router em `backend/app/api/v1/`
- Regra de negocio em `backend/app/services/`
- Firebase Admin SDK somente no backend
- API wrappers padronizados (`success_response` / `error_response`)
- Naming consistency:
- Backend/API/Firestore: `snake_case`
- Frontend TypeScript: `camelCase` com transformacao na borda quando aplicavel
- Proxy no Next 16 deve usar `frontend/src/proxy.ts` (nao reintroduzir `middleware.ts`).

### Requisitos de Bibliotecas e Frameworks

- Next.js 16:
- manter convenção `proxy.ts` para guard de requests antes do render
- usar matcher preciso para evitar impacto em `_next/*`, assets e rotas publicas
- Firebase Admin SDK (Python):
- validar token com `verify_id_token(..., check_revoked=True)`
- custom claims sao para acesso (RBAC), nao para armazenar respostas de assessment
- FastAPI:
- endpoints protegidos com dependency de autenticacao apropriada
- schemas de request/response com validacao forte para evitar payload ambiguo

### Requisitos de Estrutura de Arquivos

- Novos arquivos esperados:
- `backend/tests/api/test_users_assessment.py`
- Ajustes esperados:
- `backend/app/api/v1/users_router.py`
- `backend/app/services/user_service.py`
- `frontend/src/app/onboarding/assessment/page.tsx`
- `frontend/src/proxy.ts`
- `frontend/src/app/(auth)/layout.tsx`
- `frontend/src/lib/onboarding.ts` (helpers de fluxo/classificacao de cliente, se necessario)

### Requisitos de Testes

- Usuario autenticado com termos aceitos e sem assessment:
- acesso a rota protegida -> redireciona para `/onboarding/assessment`.
- Assessment com payload invalido/incompleto:
- backend rejeita com erro de validacao (4xx), sem persistir estado parcial.
- Assessment valido:
- API retorna sucesso, persiste `trader_level`, `assessment_completed`, `assessment_completed_at` e configuracao de ambiente.
- Reenvio/retry de assessment:
- comportamento seguro e deterministico (sem 500 e sem corromper perfil).
- Usuario com assessment completo:
- nao e redirecionado para `/onboarding/assessment`.
- Fluxo de wizard frontend:
- pergunta obrigatoria por passo, sem pulo, submit somente no fim.

### Previous Story Intelligence

- Story 1.5 implementou:
- `users_router` com onboarding-status e terms-consent
- `user_service` com persistencia idempotente e `audit_logs`
- sincronizacao de cookies de onboarding no `use-auth`
- guards no `proxy.ts` e gate server-side no `(auth)/layout.tsx`
- Aprendizados aplicaveis na 1.6:
- manter padrao de service dedicado + logs estruturados
- manter fluxos idempotentes para retries/duplo submit
- manter compatibilidade com Next 16 (`proxy.ts` apenas, sem `middleware.ts`)

### Git Intelligence Summary

- Commits recentes relevantes:
- `7b25616` feat(onboarding): implement terms consent flow and onboarding gate
- `1b16679` fix(frontend): guard firebase init during prerender
- `2d42e30` feat(webhooks): harden hotmart processing and payload tolerance
- Implicacoes:
- Reaproveitar estrutura de onboarding recem-criada evita retrabalho e regressao.
- Evitar alteracoes que regredem inicializacao frontend/SSR e guard de rotas.

### Latest Tech Information

- Next.js `proxy` file convention (doc atualizada em 2025-11-04): `middleware` foi renomeado para `proxy` no v16; usar arquivo e export corretos evita erro de build.
- Next.js Proxy guidance (doc atualizada em 2026-02-11): Proxy deve ser usado para redirect/rewrites com matcher preciso, nao para data fetching pesado.
- Firebase Admin verify ID token: `verify_id_token(..., check_revoked=True)` segue recomendacao para bloquear tokens revogados.
- Firebase custom claims: limite de payload e objetivo de autorizacao; respostas de assessment devem permanecer no Firestore.

### Project Context Reference

- Nenhum arquivo `project-context.md` encontrado no workspace.
- Contexto utilizado:
- `_bmad-output/planning-artifacts/epics.md` (Epic 1 / Story 1.6)
- `_bmad-output/planning-artifacts/architecture.md` (patterns, boundaries, naming)
- `_bmad-output/planning-artifacts/prd.md` (FR6 e onboarding adaptativo)
- `_bmad-output/planning-artifacts/ux-design-specification.md` (wizard: 1 pergunta por tela)
- `_bmad-output/implementation-artifacts/1-5-onboarding-termos-de-uso-e-disclaimer.md` (padroes implementados)
- `https://nextjs.org/docs/app/api-reference/file-conventions/middleware`
- `https://nextjs.org/docs/app/getting-started/proxy`
- `https://nextjs.org/docs/messages/middleware-to-proxy`
- `https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth`
- `https://firebase.google.com/docs/auth/admin/verify-id-tokens`

### Story Completion Status

- Status final da story: `review`.
- Nota de conclusao: Implementacao concluida com backend, frontend wizard, guards e testes automatizados verdes.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-16-Assessment-de-Nivel-e-Configuracao-do-Ambiente]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/architecture.md#Architectural-Boundaries]
- [Source: _bmad-output/planning-artifacts/architecture.md#Requirements-to-Structure-Mapping]
- [Source: _bmad-output/planning-artifacts/prd.md#Functional-Requirements]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Assessment-onboarding]
- [Source: _bmad-output/implementation-artifacts/1-5-onboarding-termos-de-uso-e-disclaimer.md]
- [Source: https://nextjs.org/docs/app/api-reference/file-conventions/middleware]
- [Source: https://nextjs.org/docs/app/getting-started/proxy]
- [Source: https://nextjs.org/docs/messages/middleware-to-proxy]
- [Source: https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth]
- [Source: https://firebase.google.com/docs/auth/admin/verify-id-tokens]

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- Implementacao executada com TDD (RED/GREEN) para backend e frontend.
- Validacoes executadas: `../.venv/bin/pytest -q`, `npm test`, `npm run lint`, `npm run type-check`, `npm run build`.

### Completion Notes List

- Story 1.6 criada com contexto implementavel para assessment completo (backend + frontend + guards + testes).
- Requisitos de UX wizard e conformidade arquitetural foram incorporados para reduzir ambiguidade de implementacao.
- Guardrails de Next.js 16 (`proxy.ts`) e token verification Firebase foram explicitados para evitar regressao.
- Implementados endpoints `POST /api/v1/users/me/assessment` e `GET /api/v1/users/me/profile` com response wrapper padronizado.
- Implementada classificacao deterministica de trader level e persistencia de `assessment_completed`, `assessment_completed_at`, `education_profile_level`, `mission_profile_level`.
- Implementado log estruturado e evento em `audit_logs` para trilha de configuracao de ambiente.
- Pagina `/onboarding/assessment` evoluida para wizard real (1 pergunta por tela, cards, progresso e submit final).
- Guard de rotas atualizado para bloquear acesso a areas protegidas enquanto assessment estiver pendente e evitar retorno ao assessment apos conclusao.

### File List

- _bmad-output/implementation-artifacts/1-6-assessment-de-nivel-e-configuracao-do-ambiente.md
- _bmad-output/implementation-artifacts/sprint-status.yaml
- backend/app/api/v1/users_router.py
- backend/app/services/user_service.py
- backend/tests/api/test_users_assessment.py
- frontend/src/app/onboarding/assessment/page.tsx
- frontend/src/lib/onboarding.ts
- frontend/src/lib/onboarding.test.ts
- frontend/src/lib/route-guards.ts
- frontend/src/lib/route-guards.test.ts

## Change Log

- 2026-03-07: Story 1.6 implementada end-to-end com contratos de assessment, classificacao de nivel, configuracao automatica de ambiente, wizard frontend e guard de onboarding atualizado.
