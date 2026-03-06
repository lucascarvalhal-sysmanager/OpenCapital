# Story 1.1: Setup do Projeto e Infraestrutura Base

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a desenvolvedor,  
I want inicializar o monorepo com frontend (Next.js 16 + shadcn/ui) e backend (FastAPI + Firebase Admin SDK) com toda a configuracao base,  
so that a equipe tenha a fundacao tecnica pronta para desenvolvimento de todas as features.

## Acceptance Criteria

1. Dado o repositorio vazio, quando o setup e executado, entao o frontend Next.js 16 com App Router, TypeScript, Tailwind CSS 4 e shadcn/ui esta inicializado em `frontend/`.
2. Dado o repositorio vazio, quando o setup e executado, entao o backend FastAPI com Firebase Admin SDK esta inicializado em `backend/`.
3. Firebase project esta configurado com Auth, Firestore e Storage habilitados, com artefatos locais versionados (`firebase.json`, `firestore.rules`, `storage.rules`, `firestore.indexes.json`) e instrucoes de setup/execucao documentadas.
4. `firebase/firestore.rules` existe com regras basicas de isolamento (usuario le apenas seus dados).
5. `firebase/storage.rules` existe com regras basicas de acesso.
6. `.env.example` existe em `frontend/` e `backend/` com variaveis necessarias para bootstrap local e cloud.
7. Dockerfiles existem para `frontend/` e `backend/`.
8. Endpoint `GET /api/v1/health` retorna HTTP 200 com timestamp no wrapper padrao.
9. FastAPI `CORSMiddleware` esta configurado com origin do frontend.
10. Middleware de `request_id` e logging estruturado em JSON esta configurado.
11. Wrapper de resposta da API padronizado: sucesso `{data, meta}` e erro `{error, meta}`.
12. Pydantic v2 esta configurado para schemas de request/response.
13. `firebase/firestore.indexes.json` existe (vazio, pronto para indices compostos).
14. Firebase Emulators (Auth + Firestore + Storage) estao configurados para ambiente local com comando unico reproduzivel e portas documentadas.
15. Configuracao de seguranca baseline aplicada: CORS sem wildcard em producao, sem segredos em repositorio, logging sem PII sensivel e headers de seguranca HTTP basicos no backend.
16. Qualidade tecnica baseline aplicada: lint, type-check e testes iniciais executaveis por comando documentado.

## Tasks / Subtasks

- [x] Inicializar monorepo e estrutura de pastas base (AC: 1, 2, 6, 7, 13)
- [x] Criar workspace `frontend/` com Next.js 16 + TypeScript + App Router + Tailwind 4
  - [x] Configurar `components.json` e bootstrap de shadcn/ui
  - [x] Criar `.env.example` do frontend com chaves Firebase client e URL da API
  - [x] Garantir `Dockerfile` de frontend com build/release para Cloud Run
- [x] Criar workspace `backend/` com FastAPI + Pydantic v2 + Firebase Admin SDK (AC: 2, 8, 9, 10, 11, 12)
  - [x] Criar estrutura `app/main.py`, `app/api/v1`, `app/core`, `app/schemas`, `app/services`
  - [x] Implementar `GET /api/v1/health` com wrapper padrao e timestamp
  - [x] Configurar `CORSMiddleware` com `FRONTEND_URL`
  - [x] Implementar middleware de `request_id` e logging JSON
  - [x] Implementar helpers de resposta padrao em `app/core/response.py`
  - [x] Criar `.env.example` do backend com variaveis Firebase/Admin e CORS
  - [x] Garantir `Dockerfile` de backend com uvicorn em modo producao
- [x] Configurar base Firebase local/projeto (AC: 3, 4, 5, 13, 14)
  - [x] Criar pasta `firebase/` com `firestore.rules`, `storage.rules`, `firestore.indexes.json`
  - [x] Adicionar `firebase.json` com emuladores Auth/Firestore/Storage
  - [x] Definir script/comando unico de inicializacao dos emuladores para dev local (`auth,firestore,storage`)
  - [x] Documentar portas dos emuladores e pre-requisitos no README
- [x] Criar saneamento inicial de qualidade (AC: 8, 10, 11, 12)
  - [x] Backend: testes iniciais para `/api/v1/health` e wrapper de resposta
  - [x] Backend: validar tipagem/schemas no fluxo de health check
  - [x] Frontend: comando de lint/type-check funcional para CI futuro
  - [x] Backend: comando de lint/test funcional para CI futuro
- [x] Aplicar baseline de seguranca no setup (AC: 15)
  - [x] Proibir `*` no CORS em configuracao de producao
  - [x] Garantir `.env` e credenciais sensiveis no `.gitignore`; manter apenas `.env.example` versionado
  - [x] Definir mascaramento/minimizacao de dados sensiveis no logging estruturado
  - [x] Adicionar headers HTTP basicos de seguranca no backend (ex.: `X-Content-Type-Options`, `X-Frame-Options`)
- [x] Definir baseline de capacidade tecnica (AC: 16)
  - [x] Fixar versoes minimas de dependencias criticas no bootstrap
  - [x] Documentar comandos padrao de verificacao tecnica (lint, type-check, test)
  - [x] Garantir que o health endpoint e wrapper tenham testes automatizados reproduziveis

## Dev Notes

### Contexto do Desenvolvedor

- Esta story estabelece a base de todo o projeto; as decisoes aqui viram padrao para os epicos seguintes.
- O projeto adota monorepo com 2 workspaces (`frontend/`, `backend/`) e pasta compartilhada `firebase/` para rules e indexes.
- Backend e responsavel por escrita em Firestore via Admin SDK; frontend nao deve fazer write direto no Firestore.
- Esta story nao entrega regra de negocio de dominio; entrega infraestrutura, convencoes e contratos tecnicos obrigatorios.

### Requisitos Tecnicos

- Backend:
  - Python 3.12+, FastAPI 0.135+, Pydantic v2.
  - Estrutura minima: `app/main.py`, `app/api/v1/`, `app/core/`, `app/schemas/`, `app/services/`.
  - Endpoint de saude: `GET /api/v1/health` com wrapper padrao e timestamp ISO 8601.
  - Middleware obrigatorio: `request_id` + logging JSON estruturado.
  - CORS com `FRONTEND_URL` configuravel por ambiente e bloqueio de wildcard em producao.
  - Headers de seguranca HTTP basicos aplicados globalmente.
- Frontend:
  - Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS 4, shadcn/ui.
  - Estrutura minima em `src/`: `app/`, `components/`, `lib/`, `hooks/`, `stores/`, `types/`.
- Firebase:
  - Auth + Firestore + Storage habilitados.
  - `firebase/firestore.rules` e `firebase/storage.rules` versionados.
  - `firebase/firestore.indexes.json` presente (inicialmente vazio).
  - Emuladores locais para Auth/Firestore/Storage configurados.
  - Comando unico de bootstrap local dos emuladores documentado e reproduzivel.

### Conformidade Arquitetural

- Seguir naming conventions definidas:
  - Python: `snake_case` em funcoes/variaveis/arquivos.
  - TypeScript: `camelCase` (funcoes/vars), `PascalCase` (componentes/types), pastas `kebab-case`.
  - API JSON e query params em `snake_case`.
- Seguir wrapper de resposta da API em todos endpoints:
  - Sucesso: `{ "data": ..., "meta": { "timestamp": "...", "request_id": "..." } }`
  - Erro: `{ "error": ..., "meta": { "timestamp": "...", "request_id": "..." } }`
- Nao introduzir stack paralela (ORM/DB relacional/JWT custom) nesta fase; stack definida e Firebase Auth + Firestore.
- Estrutura de diretorios deve permanecer alinhada ao mapeamento arquitetural para evitar refactor estrutural precoce.
- Nao logar tokens, credenciais, email completo ou payload sensivel sem mascaramento.

### Requisitos de Bibliotecas e Frameworks

- Frontend: `next@16`, `react@19`, `tailwindcss@4`, `typescript@5`, `shadcn/ui` (conforme template oficial).
- Backend: `fastapi` (>=0.135), `uvicorn`, `pydantic` v2, `firebase-admin`.
- Infra/dev:
  - `firebase-tools` para emuladores e deploy de rules.
  - Dockerfiles separados para frontend e backend, preparados para Cloud Run.
- Evitar dependencias desnecessarias no bootstrap inicial; manter baseline enxuta para reduzir superficie de falha.
- Fixar versoes minimas explicitamente para reduzir drift entre ambientes.

### Requisitos de Estrutura de Arquivos

- Estrutura alvo obrigatoria:
  - `frontend/` com `.env.example`, `Dockerfile`, `package.json`, `src/...`
  - `backend/` com `.env.example`, `Dockerfile`, `requirements.txt`, `app/...`, `tests/...`
  - `firebase/` com `firestore.rules`, `storage.rules`, `firestore.indexes.json`
  - `infra/cloud-run/` e `infra/scripts/` serao usados nas historias seguintes (nao bloquear esta story por ausencia de conteudo final desses artefatos).
- Criar arquivos com nomes e locais previstos para evitar divergencia com CI/CD e historias de deploy.

### Requisitos de Testes

- Backend deve incluir testes iniciais em `backend/tests/`:
  - `test_health` cobrindo HTTP 200 e formato do wrapper (`data/meta` + `timestamp` + `request_id`).
  - teste de contrato de erro em endpoint de erro controlado (ou via handler global), validando `{error, meta}`.
- Critico: nao avancar historias de negocio sem garantir que health check e padrao de resposta estao estabilizados.
- Definir comandos de verificacao obrigatorios antes de merge: lint, type-check e testes.

### Referencia de Contexto do Projeto

- Nenhum `project-context.md` foi encontrado no workspace atual.
- Contexto consolidado utilizado nesta story veio de:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 1 / Story 1.1)
  - `_bmad-output/planning-artifacts/architecture.md`
  - `_bmad-output/planning-artifacts/prd.md`
  - `_bmad-output/planning-artifacts/ux-design-specification.md`

### Status de Conclusao da Story

- Story pronta para implementacao por agente DEV.
- Status definido: `ready-for-dev`.
- Nota de conclusao: analise de contexto e guardrails tecnicos consolidados para minimizar erro de implementacao.
- Gate de seguranca e capacidade tecnica definido para o bootstrap inicial.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-1-Fundacao-Autenticacao--Onboarding]
- [Source: _bmad-output/planning-artifacts/epics.md#Story-11-Setup-do-Projeto-e-Infraestrutura-Base]
- [Source: _bmad-output/planning-artifacts/architecture.md#Implementation-Patterns--Consistency-Rules]
- [Source: _bmad-output/planning-artifacts/architecture.md#Project-Structure--Boundaries]
- [Source: _bmad-output/planning-artifacts/prd.md#MVP--Plataforma--Infraestrutura-de-Agentes-Phase-1]

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- Implementacao executada via workflow `bmad-bmm-dev-story`
- Backend tests: `3 passed in 0.19s` (`pytest -q`)
- Frontend checks: `npm run lint`, `npm run type-check`, `npm run build` (Next.js 16.0.10)

### Completion Notes List

- Story base criada para setup estrutural do produto.
- Guardrails de arquitetura e padroes de resposta centralizados nesta especificacao.
- Monorepo base implementado com `frontend/`, `backend/` e `firebase/`.
- Endpoint `GET /api/v1/health` implementado com wrapper `{data, meta}` e `request_id`.
- Contrato de erro `{error, meta}` implementado com endpoint controlado `/api/v1/error-test`.
- Middleware de logging JSON com sanitizacao de headers sensiveis implementado.
- CORS restrito por `FRONTEND_URL` e bloqueio de wildcard em producao implementado.
- Headers HTTP de seguranca aplicados globalmente.
- Regras Firebase e emuladores configurados com comando unico reproducivel.
- Dependencia `next` atualizada para `16.0.10` por advisory de seguranca da linha 16.x.

### File List

- _bmad-output/implementation-artifacts/1-1-setup-do-projeto-e-infraestrutura-base.md
- README.md
- docker-compose.yml
- frontend/package.json
- frontend/tsconfig.json
- frontend/next.config.ts
- frontend/next-env.d.ts
- frontend/eslint.config.mjs
- frontend/src/app/globals.css
- frontend/src/app/layout.tsx
- frontend/src/app/page.tsx
- frontend/components.json
- frontend/.env.example
- frontend/Dockerfile
- frontend/public/.gitkeep
- backend/requirements.txt
- backend/.env.example
- backend/Dockerfile
- backend/app/__init__.py
- backend/app/main.py
- backend/app/api/__init__.py
- backend/app/api/v1/__init__.py
- backend/app/api/v1/health_router.py
- backend/app/core/config.py
- backend/app/core/response.py
- backend/app/core/exceptions.py
- backend/app/core/middleware.py
- backend/app/schemas/common.py
- backend/tests/conftest.py
- backend/tests/test_health.py
- backend/tests/test_security.py
- firebase/firebase.json
- firebase/firestore.rules
- firebase/storage.rules
- firebase/firestore.indexes.json
- firebase/.firebaserc.example
- firebase/start-emulators.sh

### Change Log

- 2026-03-06: Implementada Story 1.1 com baseline de seguranca (CORS sem wildcard em producao, sanitizacao de logs, headers HTTP), setup monorepo 2 workspaces, Firebase local (rules/indexes/emuladores), health endpoint padronizado, testes iniciais e comandos de qualidade tecnica.
