# Story 1.2: Provisionamento de Conta via Webhook Hotmart

Status: done

## Story

As a pessoa que comprou a assinatura no Hotmart,
I want minha conta ser criada automaticamente após a compra,
So that eu receba credenciais por email e possa acessar a plataforma imediatamente.

## Acceptance Criteria (BDD)

1. **Given** uma compra é finalizada no Hotmart **When** o webhook de compra (`purchase.approved`) é recebido pelo backend **Then** a assinatura do webhook é validada para prevenir falsificação.
2. **And** uma conta de trader é criada no banco de dados com role `trader` (tabela `users` criada via migration).
3. **And** uma senha temporária segura é gerada.
4. **And** um email com credenciais (login + senha temporária) é enviado ao comprador.
5. **And** os dados financeiros são armazenados com criptografia AES-256 em repouso.
6. **And** o provisionamento ocorre em menos de 5 minutos após o webhook.
7. **And** webhooks duplicados são tratados com idempotência (mesma compra não cria conta duplicada).
8. **And** falhas no processamento são logadas e o webhook é retried automaticamente.

## Tasks / Subtasks

- [x] Task 1: Persistência e migration para onboarding via webhook (AC: 2, 5, 7)
  - [x] 1.1 Criar modelo `User` em `backend/app/models/user.py` com campos mínimos: `id`, `email`, `full_name`, `role`, `password_hash`, `is_active`, `created_at`, `updated_at`.
  - [x] 1.2 Criar modelo de idempotência `WebhookEvent` em `backend/app/models/webhook_event.py` com chave única por evento (ex.: `provider_event_id` ou hash determinístico do payload).
  - [x] 1.3 Criar migration Alembic para `users` e `webhook_events` com índices e constraints (`ix_users_email`, unique em `email`, unique em idempotência).
  - [x] 1.4 Garantir defaults consistentes (`role='trader'`, `is_active=true`) e timestamps auditáveis.

- [x] Task 2: Endpoint público de webhook Hotmart com validação de assinatura (AC: 1, 7, 8)
  - [x] 2.1 Implementar `POST /api/v1/webhooks/hotmart` em `backend/app/api/v1/webhooks_router.py`.
  - [x] 2.2 Implementar validação HMAC da assinatura recebida, usando segredo em `Secret Manager`/env var, com comparação em tempo constante.
  - [x] 2.3 Rejeitar payload inválido com `401`/`400` sem detalhar segredo ou regra interna.
  - [x] 2.4 Persistir chave de idempotência antes do processamento final (ou lock transacional) para evitar duplicidade concorrente.

- [x] Task 3: Serviço de provisionamento com geração de senha temporária (AC: 2, 3, 6, 7, 8)
  - [x] 3.1 Implementar `auth_service.process_hotmart_purchase_approved(payload)` em `backend/app/services/auth_service.py`.
  - [x] 3.2 Gerar senha temporária com `secrets` (mínimo 16+ chars efetivos, aleatoriedade criptográfica), armazenando apenas hash seguro no banco.
  - [x] 3.3 Criar usuário se não existir; se já existir, tratar como idempotente (não recriar conta, não quebrar fluxo).
  - [x] 3.4 Separar erros transitórios (email/provider) de erros permanentes (payload inválido) para política de retry.
  - [x] 3.5 Registrar logs estruturados (`request_id`, event_id, status, tempo de processamento, motivo de falha).

- [x] Task 4: Envio de credenciais por email (AC: 4, 6, 8)
  - [x] 4.1 Criar `backend/app/services/email_service.py` com interface desacoplada do provedor (ex.: `send_credentials_email`).
  - [x] 4.2 Implementar template de email com instruções de primeiro acesso e recomendação de troca de senha no primeiro login.
  - [x] 4.3 Aplicar retry com backoff exponencial e jitter para falhas transitórias de envio.
  - [x] 4.4 Definir comportamento de idempotência para reenvio (não gerar nova senha em duplicidade sem necessidade).

- [x] Task 5: Contratos de API e observabilidade (AC: 1, 6, 8)
  - [x] 5.1 Retornar respostas com wrapper padrão `{data, error, meta}`.
  - [x] 5.2 Expor status sem vazar dados sensíveis (`data.status='accepted'` ou equivalente).
  - [x] 5.3 Criar métricas e logs para SLA de provisionamento (< 5 min) e taxa de falha por etapa.

- [x] Task 6: Testes automatizados backend (AC: 1-8)
  - [x] 6.1 Teste de assinatura válida processa evento com sucesso.
  - [x] 6.2 Teste de assinatura inválida rejeita requisição.
  - [x] 6.3 Teste de idempotência: mesmo evento duas vezes não cria usuário duplicado.
  - [x] 6.4 Teste de geração de senha: nunca persiste senha em texto claro.
  - [x] 6.5 Teste de falha no email: loga erro e aplica política de retry/retorno correto.
  - [x] 6.6 Teste de contrato da resposta no wrapper padrão.

## Dev Notes

### Contexto funcional e de negócio

- Esta story implementa o primeiro elo do onboarding real: compra confirmada no Hotmart -> conta provisionada automaticamente.
- Dependência externa crítica: sem webhook válido do Hotmart, não há provisionamento.
- Restrição de produto: tempo fim-a-fim de provisionamento < 5 minutos.

### Requisitos técnicos obrigatórios (guardrails)

- **Não criar endpoint fora do padrão de versão:** usar `backend/app/api/v1/`.
- **Não quebrar contrato da API:** manter wrapper `{data, error, meta}`.
- **Não salvar senha temporária em texto claro:** apenas hash no banco e envio somente por canal de email.
- **Não ignorar idempotência:** duplicatas são esperadas em integrações webhook.
- **Não acoplar lógica de negócio no router:** router chama service, service concentra regra.
- **Não usar valores hardcoded para secrets:** segredo de assinatura e provider de email via env/secret manager.

### Arquitetura de referência para esta story

- Backend FastAPI com organização em camadas (`api` -> `services` -> `models`/`core`).
- Padrão de naming Python em `snake_case`.
- Idempotência orientada a evento para webhooks.
- Retry com `tenacity` para chamadas externas.
- Logs estruturados com `structlog`.

### Estrutura de arquivos esperada

- Criar:
  - `backend/app/api/v1/webhooks_router.py`
  - `backend/app/models/user.py`
  - `backend/app/models/webhook_event.py`
  - `backend/app/services/auth_service.py`
  - `backend/app/services/email_service.py`
  - `backend/tests/test_webhooks.py`
- Atualizar:
  - `backend/app/main.py` (registro de router)
  - `backend/app/models/__init__.py`
  - `backend/app/services/__init__.py` (se aplicável)
  - `backend/alembic/versions/<revision>_create_users_and_webhook_events.py`

### Segurança e compliance

- Validar assinatura do webhook antes de qualquer efeito colateral.
- Aplicar comparação segura de assinaturas (tempo constante).
- Hash de senha com algoritmo forte recomendado em docs do FastAPI (Argon2 via `pwdlib` no exemplo oficial).
- Garantir trilha de auditoria de processamento de eventos.
- Tratar dados pessoais sob LGPD (mínimo necessário no payload e logs sem PII excessiva).

### Performance e confiabilidade

- Endpoint deve responder rapidamente após aceitar/rejeitar evento.
- Evitar operações bloqueantes longas no caminho crítico quando possível.
- Aplicar retry apenas para falhas transitórias e com limite explícito.
- Medir latência fim-a-fim do provisionamento para validar AC de 5 minutos.

### Testing Requirements

- Testes unitários de serviço (`auth_service`, `email_service`) cobrindo fluxos feliz, duplicidade, falha transitória e falha permanente.
- Testes de integração do endpoint com assinatura válida/inválida.
- Testes de regressão para contrato de resposta `{data,error,meta}`.
- Testes de migration: tabela e índices criados corretamente.

### Previous Story Intelligence (Story 1.1)

- O projeto já estabeleceu:
  - FastAPI scaffold em `backend/app/`.
  - Padrão de resposta centralizado.
  - Logging estruturado e middleware com `request_id`.
  - CORS e saúde do serviço via `/api/v1/health`.
- Aprendizados relevantes da Story 1.1:
  - Manter forte consistência de contrato e testes evita múltiplas rodadas de correção.
  - Ajustes de segurança e observabilidade foram foco de reviews; aplicar desde o início nesta story.
  - Estrutura de pastas/nomes já está consolidada; evitar criar caminhos alternativos.

### Git Intelligence (últimos commits)

- Histórico recente é totalmente focado em estabilização da Story 1.1 (`fix` sucessivos + marcação `done`).
- Sinal claro: a base já foi endurecida por code reviews; priorizar compatibilidade com padrões existentes e cobertura de testes desde o primeiro commit da Story 1.2.

### Latest Tech Information (pesquisa web)

- **FastAPI:** release notes recentes continuam reforçando compatibilidade com versões mais novas de Starlette e migração para ecossistema Pydantic v2. Implicação: evitar padrões legados e manter testes robustos em upgrades.
- **Tenacity:** documentação oficial recomenda estratégias com `stop`, `wait_exponential`/`wait_random_exponential` e `reraise` para retries previsíveis; usar limites explícitos.
- **Python `secrets`:** docs oficiais mantêm recomendação de aleatoriedade criptográfica para tokens/senhas temporárias (usar `secrets`, não `random`).
- **Hotmart Webhook (Help Center):** notificações com erro podem ser reenviadas automaticamente (até 5 vezes, conforme artigo de configuração), reforçando necessidade de idempotência no backend.
- **Inferência aplicada:** como o material público consultado de Hotmart não detalha cabeçalho/algoritmo de assinatura no nível técnico fino, a implementação deve parametrizar e validar contra sandbox oficial antes de produção.

### Project Structure Notes

- Alinhar totalmente com o padrão existente no monorepo.
- Não introduzir nova camada de framework ou novo padrão arquitetural nesta story.
- Manter compatibilidade com deploy atual (Cloud Run + secrets em ambiente).

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 1 / Story 1.2]
- [Source: _bmad-output/planning-artifacts/architecture.md]
- [Source: _bmad-output/planning-artifacts/prd.md]
- [Source: _bmad-output/planning-artifacts/ux-design-specification.md]
- [Source: _bmad-output/implementation-artifacts/1-1-setup-do-monorepo-e-infraestrutura-base.md]
- [Source: FastAPI Release Notes — https://fastapi.tiangolo.com/release-notes/]
- [Source: FastAPI Security JWT tutorial — https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/]
- [Source: Tenacity docs — https://tenacity.readthedocs.io/]
- [Source: Python `secrets` docs — https://docs.python.org/3/library/secrets.html]
- [Source: Hotmart Help (Webhook/retentativas) — https://help.hotmart.com/pt-br/article/360001491352/como-configurar-a-api-do-meu-produto-usando-o-webhook-postback-]

## Dev Agent Record

### Agent Model Used

GPT-5 Codex

### Debug Log References

- RED: criação de testes de modelos/webhook falhando por ausência de implementação.
- GREEN: implementação de modelos, migration, endpoint de webhook, serviços auth/email e integração em `main.py`.
- Regressão: suíte backend executada com venv local (`.venv/bin/python -m pytest -q`) com resultado final `18 passed`.
- Follow-up de code review: correções de concorrência/idempotência, ordem de commit/email, preservação de senha de usuário existente, validação de email, cobertura de `meta` no contrato e hardening de logs.
- Regressão pós-fix: suíte backend executada com venv local (`.venv/bin/python -m pytest -q`) com resultado final `21 passed`.
- Segundo code review (Claude Opus 4.6): correções de email_sent tracking, validação de secrets em produção, deduplicação de canonical_payload, restrição de metrics endpoint, template de email, testes de migration.
- Regressão pós-segundo-review: `.venv/bin/python -m pytest -q` com resultado final `24 passed`.

### Completion Notes List

- Implementado `POST /api/v1/webhooks/hotmart` com validação HMAC por `hmac.compare_digest`.
- Implementado fluxo de provisionamento para `purchase.approved` com idempotência por `webhook_events(provider,event_id)`.
- Implementada geração de senha temporária com `secrets` + hash PBKDF2-SHA256 antes de persistência.
- Implementado envio de credenciais com retry exponencial/jitter via `tenacity`.
- Implementados erros sem vazamento de segredo: `401 WEBHOOK_UNAUTHORIZED`, `400 WEBHOOK_INVALID_PAYLOAD`, `503 WEBHOOK_RETRYABLE_ERROR`.
- Garantido contrato `{data,error,meta}` em respostas do endpoint e cobertura de testes para assinatura, idempotência, hash de senha e falha de email.
- Corrigido race de idempotência com tratamento explícito de `IntegrityError` para retorno idempotente (`duplicate`) em concorrência.
- Ordem de processamento ajustada para `commit` antes de envio de email.
- Corrigido reset indevido de senha: usuário existente não tem `password_hash` sobrescrito no provisionamento.
- AC5 atendido no contexto da story via criptografia AES-256 (AES-GCM com chave de 256 bits) dos dados financeiros do payload em `webhook_events.encrypted_financial_data`.
- Métricas exportáveis de webhook adicionadas com endpoint `GET /api/v1/webhooks/hotmart/metrics`.
- `backend/dev.db` removido do controle de versão e adicionado ao `.gitignore`.
- Adicionado `email_sent` tracking em `WebhookEvent` para retry de email em webhooks duplicados.
- Validação de `hotmart_webhook_secret` e `hotmart_data_encryption_key` adicionada para ambiente de produção.
- `_canonical_payload` consolidada em `core/webhook_utils.py` eliminando duplicação entre router e service.
- Endpoint de métricas restrito a modo debug; bloqueado com 403 em produção.
- Template de email com instruções de primeiro acesso implementado em `email_service.py`.
- `.env.example` atualizado com placeholder seguro para chave de criptografia.

## Change Log

- 2026-03-03: Implementação completa da Story 1.2 (webhook Hotmart, provisionamento, idempotência, envio de email com retry, testes backend).
- 2026-03-03: Correções de code review aplicadas (H1-H5, M1-M5, L1-L2) com regressão completa verde.
- 2026-03-03: Story marcada como done após fechamento dos findings de code review.
- 2026-03-03: Segundo code review (Claude Opus 4.6) — correções H1-H3, M1-M5, L1-L2 aplicadas (24 passed).

### File List

- _bmad-output/implementation-artifacts/1-2-provisionamento-de-conta-via-webhook-hotmart.md (new)
- backend/.env.example (modified)
- .gitignore (modified)
- _bmad-output/implementation-artifacts/sprint-status.yaml (modified)
- backend/app/main.py (modified)
- backend/app/core/config.py (modified)
- backend/app/core/database.py (modified)
- backend/app/core/metrics.py (new)
- backend/app/core/webhook_utils.py (new)
- backend/app/api/v1/webhooks_router.py (new)
- backend/app/models/__init__.py (modified)
- backend/app/models/user.py (new)
- backend/app/models/webhook_event.py (new)
- backend/app/services/__init__.py (modified)
- backend/app/services/auth_service.py (new)
- backend/app/services/email_service.py (new)
- backend/alembic/versions/20260303_190000_create_users_and_webhook_events.py (new)
- backend/tests/test_webhook_models.py (new)
- backend/tests/test_webhooks.py (new)
- backend/dev.db (deleted from version control)
