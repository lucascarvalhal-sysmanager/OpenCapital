# Story 1.4: Webhooks Hotmart - Provisionamento e Revogacao

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a comprador no Hotmart,
I want que minha conta seja criada automaticamente ao comprar e revogada ao cancelar,
so that eu tenha acesso imediato apos pagamento e perca acesso ao cancelar.

## Acceptance Criteria

1. Dado webhook de compra recebido em `POST /api/v1/webhooks/hotmart`, quando a assinatura HMAC e valida, entao o backend cria usuario no Firebase Auth com senha temporaria e seta custom claims `{role: "trader", subscription: "active"}`.
2. No mesmo fluxo de compra valida, o backend cria `users/{user_id}` no Firestore e `users/{user_id}/subscriptions/{subscription_id}` com dados da assinatura.
3. Dado webhook de cancelamento/vencimento valido, o backend atualiza custom claims para `{subscription: "cancelled"}` (preservando role) e atualiza status da subscription no Firestore.
4. Dado assinatura HMAC invalida, o endpoint retorna `401` e nao executa nenhum side effect em Auth/Firestore.
5. Dado webhook duplicado (mesmo `request_id` ou identificador transacional equivalente), o processamento e idempotente: nao cria usuario duplicado, nao duplica subscription e retorna resposta consistente.
6. O endpoint registra logs estruturados com `request_id` e resultado da validacao/processamento para rastreabilidade operacional.
7. O fluxo dispara envio de email de credenciais iniciais ao usuario no evento de compra aprovada.

## Tasks / Subtasks

- [x] Criar endpoint publico de webhook Hotmart (AC: 1, 3, 4, 5, 6)
- [x] Implementar `backend/app/api/v1/webhooks_router.py` com `POST /api/v1/webhooks/hotmart`
- [x] Validar assinatura HMAC no router/service usando segredo em Secret Manager (`HOTMART_WEBHOOK_SECRET`)
- [x] Retornar `401` imediato para assinatura invalida, com error wrapper padrao
- [x] Garantir idempotencia por `request_id` (ou campo oficial equivalente do payload)
- [x] Implementar service de provisionamento/revogacao (AC: 1, 2, 3, 5, 7)
- [x] Criar `backend/app/services/auth_service.py` como unica camada para Firebase Auth + logica de webhook
- [x] Criar usuario no Firebase Auth (compra) e setar custom claims via Admin SDK
- [x] Atualizar claims para cancelamento/vencimento preservando campos nao relacionados
- [x] Persistir perfil e subscription no Firestore via Admin SDK com escrita idempotente
- [x] Integrar envio de email de credenciais (stub com interface clara + provider configuravel)
- [x] Integracao com app principal e contratos de payload (AC: 1-7)
- [x] Registrar router em `backend/app/main.py` sem quebrar `health_router`
- [x] Definir schemas Pydantic para payload minimo esperado e validacao defensiva
- [x] Mapear eventos relevantes Hotmart (compra aprovada, cancelamento, vencimento)
- [x] Testes automatizados (AC: 1-7)
- [x] Criar `backend/tests/api/test_webhooks.py` para casos de assinatura valida/invalida
- [x] Criar `backend/tests/services/test_auth_service.py` para idempotencia e claims
- [x] Validar no teste que side effects nao ocorrem com HMAC invalido
- [x] Validar que duplicate request nao duplica usuario/subscription

## Dev Notes

### Contexto do Desenvolvedor

- Esta story desbloqueia onboarding automatico desde a compra no Hotmart e conecta billing externo ao controle de acesso via Firebase.
- O estado atual do backend ainda esta basico (`health_router`, middleware e response wrapper). Esta entrega deve fundar o padrao para webhooks de producao.
- A Story 1.3 ja definiu o contrato de RBAC via custom claims; 1.4 deve escrever claims de forma compativel para o frontend/backends futuros.

### Requisitos Tecnicos

- Endpoint: `POST /api/v1/webhooks/hotmart` publico, sem auth de usuario, com validacao HMAC obrigatoria.
- Segredo do webhook deve vir de ambiente/secret manager; nunca hardcode.
- Comparacao de assinatura deve usar comparacao em tempo constante (`hmac.compare_digest`).
- Idempotencia obrigatoria por `request_id` ou id unico do evento; persistir registro de processamento para bloquear replay funcional.
- Escritas no Firestore devem ser deterministicas e seguras para repeticao (upsert e transacao quando houver risco de corrida).
- Claims Firebase:
  - compra aprovada: definir `role=trader`, `subscription=active`
  - cancelamento/vencimento: atualizar `subscription=cancelled` mantendo `role`
- Mantem padrao de resposta da aplicacao (`success_response` / `error_response`) e `X-Request-Id`.

### Conformidade Arquitetural

- Seguir boundaries do `architecture.md`:
  - Router de webhooks em `backend/app/api/v1/webhooks_router.py`
  - Logica de Firebase Auth/Webhook concentrada em `backend/app/services/auth_service.py`
  - Inicializacao Firebase Admin em `backend/app/core/firebase.py`
- Nao colocar regra de negocio de provisionamento direto no router.
- Nao permitir escrita sensivel pelo frontend; fluxo e 100% backend/admin SDK.
- Preservar padroes de naming `snake_case` e base path `/api/v1/`.

### Requisitos de Bibliotecas e Frameworks

- Backend alvo: Python 3.12+, FastAPI 0.135+ (conforme arquitetura).
- Firebase Admin SDK Python:
  - `set_custom_user_claims` para RBAC/subscription
  - `verify_id_token(..., check_revoked=True)` permanece referencia para story de auth (nao para webhook publico).
- Firestore Admin SDK: usar transacao/batch para consistencia em writes correlacionadas.
- Modulo `hmac` da stdlib Python para validacao da assinatura (com `compare_digest`).

### Requisitos de Estrutura de Arquivos

- Novos arquivos esperados:
  - `backend/app/api/v1/webhooks_router.py`
  - `backend/app/services/auth_service.py`
  - `backend/app/core/firebase.py` (se ainda inexistente na branch)
  - `backend/app/schemas/webhook.py` (ou equivalente para payloads)
  - `backend/tests/api/test_webhooks.py`
  - `backend/tests/services/test_auth_service.py`
- Ajustes esperados:
  - `backend/app/main.py` para incluir router de webhook
  - `backend/app/core/config.py` para variaveis `HOTMART_WEBHOOK_SECRET` e configs de email

### Requisitos de Testes

- Assinatura invalida -> `401`, sem chamadas de create/update em Firebase Auth e Firestore.
- Compra valida -> cria usuario + claims + documentos `users` e `subscriptions`.
- Cancelamento/vencimento valido -> atualiza claims/subscription status.
- Reprocessamento do mesmo evento -> comportamento idempotente (sem duplicacao).
- Payload malformado/sem campos obrigatorios -> `400` com erro padronizado.
- Logs/telemetria incluem `request_id` e tipo de evento processado.

### Previous Story Intelligence

- Story 1.3 consolidou que RBAC depende de custom claims Firebase (`trader`, `operador`, `admin`, `suporte`) e bloqueio por `subscription=cancelled`. Esta story precisa alimentar exatamente esses claims.
- Story 1.3 reforcou uso de wrapper de erro/sucesso e separacao `core/security` + `deps`; 1.4 deve seguir o mesmo padrao de modularidade.
- Evitar regressao: claims nao devem apagar permissao `role` ao atualizar status de assinatura.

### Git Intelligence Summary

- Commits recentes focaram em CI/CD e deploy Cloud Run (`feat(ci)...`, `fix(backend): bind uvicorn to Cloud Run PORT env`).
- Implicacao pratica: manter implementacao de webhook sem alterar contrato de execucao Cloud Run (porta, entrypoint, pipelines).
- Evitar introduzir dependencias desnecessarias para fila/mensagem neste momento; MVP aceita processamento sincrono com idempotencia.

### Latest Tech Information

- Firebase Admin (Python) confirma `set_custom_user_claims` para RBAC e limite de payload de claims em 1000 bytes.
- Firebase docs reforcam envio de ID token via HTTPS e verificacao server-side para rotas autenticadas (referencia para consistencia com Story 1.3).
- Python docs recomendam `hmac.compare_digest` para comparacao resistente a timing attacks.
- Hotmart Help Center documenta retries automaticos (ate 5 tentativas) para posts com erro; endpoint precisa ser idempotente e resiliente.

### Project Context Reference

- Nenhum arquivo `project-context.md` foi encontrado no workspace.
- Contexto usado para esta story:
  - `_bmad-output/planning-artifacts/epics.md` (Epic 1 / Story 1.4)
  - `_bmad-output/planning-artifacts/architecture.md` (boundaries de webhook, services, estrutura de pastas)
  - `_bmad-output/planning-artifacts/prd.md` (FR1, FR3, NFR de validacao de webhook)
  - `_bmad-output/planning-artifacts/ux-design-specification.md` (jornada de onboarding apos compra)
  - `_bmad-output/implementation-artifacts/1-3-autenticacao-firebase-e-rbac.md` (learnings de auth/RBAC)

### Story Completion Status

- Status final da story: `ready-for-dev`.
- Nota de conclusao: Ultimate context engine analysis completed - comprehensive developer guide created.

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story-14-Webhooks-Hotmart---Provisionamento-e-Revogacao]
- [Source: _bmad-output/planning-artifacts/architecture.md#Architectural-Boundaries]
- [Source: _bmad-output/planning-artifacts/architecture.md#Requirements-to-Structure-Mapping]
- [Source: _bmad-output/planning-artifacts/prd.md#MVP--Plataforma--Infraestrutura-de-Agentes-Phase-1]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md#Trigger-Compra-no-Hotmart--webhook-cria-conta--email-com-credenciais]
- [Source: https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth]
- [Source: https://firebase.google.com/docs/auth/admin/custom-claims]
- [Source: https://firebase.google.com/docs/auth/admin/verify-id-tokens]
- [Source: https://docs.python.org/3/library/hmac.html]
- [Source: https://help.hotmart.com/en/article/360001491352/how-to-set-up-your-api-through-webhook-postback-]

## Dev Agent Record

### Agent Model Used

gpt-5-codex

### Debug Log References

- Story criada via workflow `bmad-bmm-create-story`
- Execucao de testes: `/Users/agoncalves/Dev/repos/suriel/ia-finance-app/.venv/bin/pytest -q`
- Qualidade de codigo: `/Users/agoncalves/Dev/repos/suriel/ia-finance-app/.venv/bin/ruff check .`

### Implementation Plan

- Router dedicado (`backend/app/api/v1/webhooks_router.py`) para validacao HMAC, parsing defensivo e resposta padrao.
- Service unico (`backend/app/services/auth_service.py`) para idempotencia por `request_id`, provisioning/revogacao em Firebase Auth e persistencia Firestore.
- Schema (`backend/app/schemas/webhook.py`) com normalizacao de payload Hotmart e mapeamento de eventos relevantes.
- Testes separados por camada: API (`test_webhooks.py`) e service (`test_auth_service.py`).

### Completion Notes List

- Story 1.4 criada com guardrails para webhook Hotmart, idempotencia e sincronizacao de claims Firebase.
- Incluida orientacao explicita para estrutura de arquivos, boundaries de service e cobertura de testes.
- Incluidas referencias tecnicas atuais para evitar implementacao desatualizada.
- Endpoint `POST /api/v1/webhooks/hotmart` implementado com validacao HMAC por `hmac.compare_digest` e retorno `401` em assinatura invalida.
- Fluxo de compra implementa criacao de usuario (quando inexistente), claims `{role, subscription}` e persistencia idempotente de `users` + `subscriptions`.
- Fluxo de cancelamento/vencimento preserva claims existentes e atualiza apenas `subscription=cancelled`.
- Idempotencia funcional implementada via registro de evento em `webhook_events/{request_id}` com resposta consistente para duplicatas.
- Envio de credenciais iniciais implementado como `StubEmailSender` com interface explicita para provider futuro.
- Suite backend validada com sucesso: `17 passed`; lint `ruff` sem erros.

### File List

- _bmad-output/implementation-artifacts/1-4-webhooks-hotmart-provisionamento-e-revogacao.md
- backend/app/api/v1/webhooks_router.py
- backend/app/services/auth_service.py
- backend/app/schemas/webhook.py
- backend/app/core/config.py
- backend/app/main.py
- backend/tests/api/test_webhooks.py
- backend/tests/services/test_auth_service.py
- _bmad-output/implementation-artifacts/sprint-status.yaml

### Change Log

- 2026-03-06: Implementado webhook Hotmart com validacao HMAC, idempotencia por `request_id`, provisioning/revogacao em Firebase e cobertura de testes API/service.
