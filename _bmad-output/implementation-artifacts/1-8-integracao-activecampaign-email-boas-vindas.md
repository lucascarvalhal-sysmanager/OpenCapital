# Story 1.8: Integracao ActiveCampaign - Email de Boas-Vindas

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a novo usuario que comprou via Hotmart,
I want receber um email de boas-vindas com minhas credenciais de acesso,
so that eu saiba como acessar a plataforma imediatamente apos a compra.

## Acceptance Criteria

1. Given webhook de compra do Hotmart processado com sucesso (Story 1.4), when a conta do usuario e criada no Firebase Auth, then backend envia email de boas-vindas via ActiveCampaign API com email do usuario e senha temporaria.
2. Service `activecampaign_service.py` encapsula toda comunicacao com a API ActiveCampaign.
3. API key do ActiveCampaign armazenada no Google Secret Manager (ou variavel de ambiente para dev local).
4. Template do email configurado no ActiveCampaign (nao hardcoded no backend).
5. Falha no envio do email NAO bloqueia a criacao da conta (degradacao graciosa).
6. Log de auditoria registra tentativa e resultado do envio.
7. Retry automatico em caso de falha temporaria da API ActiveCampaign (max 3 tentativas com backoff exponencial).
8. Given a API do ActiveCampaign indisponivel, when todas as tentativas de retry falham, then log de erro e registrado com detalhes para investigacao e conta do usuario permanece criada e funcional.

## Tasks / Subtasks

- [x] Task 1: Criar `ActiveCampaignService` (AC: 2, 3, 4, 7)
  - [x] Criar `backend/app/services/activecampaign_service.py`
  - [x] Implementar inicializacao com `api_url` e `api_key` vindos de `Settings`
  - [x] Implementar metodo `send_welcome_email(email, temporary_password, user_name)` que chama a API de transactional email do ActiveCampaign
  - [x] Usar `httpx.Client` (sincrono) para chamadas HTTP com timeout de 10s
  - [x] Aplicar retry com `tenacity`: max 3 tentativas, backoff exponencial (1s, 2s, 4s), retry apenas em erros 5xx e timeouts
  - [x] Metodo deve levantar excecao apenas apos esgotar retries (para o caller tratar)

- [x] Task 2: Adicionar configuracao ao Settings (AC: 3)
  - [x] Adicionar campos em `backend/app/core/config.py`: `activecampaign_api_url`, `activecampaign_api_key`, `activecampaign_welcome_tag_id`, `activecampaign_temp_password_field_id`
  - [x] Adicionar variaveis correspondentes no `.env.example`

- [x] Task 3: Integrar no fluxo de webhook Hotmart (AC: 1, 5, 6, 8)
  - [x] Substituir `StubEmailSender` em `auth_service.py` por `ActiveCampaignEmailSender`
  - [x] No `_handle_purchase()`, chamar `email_sender.send_initial_credentials()` dentro de try/except
  - [x] Em caso de falha, logar erro estruturado mas NAO propagar excecao (conta ja criada)
  - [x] Log estruturado via structlog com `welcome_email_sent` / `welcome_email_failed`

- [x] Task 4: Criar contato no ActiveCampaign (AC: 2)
  - [x] Implementar `create_or_update_contact(email, first_name)` no service
  - [x] Chamar antes do envio de email (ActiveCampaign requer contato existente para email transacional)

- [x] Task 5: Testes unitarios (AC: 1-8)
  - [x] Criar `backend/tests/services/test_activecampaign_service.py`
  - [x] Testar `send_welcome_email` com resposta 200 (sucesso)
  - [x] Testar retry em erro 500 seguido de sucesso
  - [x] Testar falha apos 3 retries esgotados
  - [x] Testar que erros 4xx NAO fazem retry
  - [x] Testar integracao com `auth_service._handle_purchase()` — email falha mas conta permanece criada
  - [x] Mockar `httpx.Client` para todos os testes

## Dev Notes

### Contexto do Desenvolvedor

- Story 1.4 ja implementou o fluxo completo de webhook Hotmart com `HotmartWebhookService` em `auth_service.py`.
- O `StubEmailSender` (linha 15 de `auth_service.py`) e o ponto de integracao — ele tem o metodo `send_initial_credentials(email, temporary_password, request_id)` que e chamado na linha 126.
- A substituicao deve manter a mesma interface para nao quebrar o construtor de `HotmartWebhookService.__init__()` que aceita `email_sender` como parametro.
- O config `initial_credentials_email_provider` (linha 19 de `config.py`) ja existe com valor default `"stub"` — usar esse campo para alternar entre stub e activecampaign.

### Ponto de Integracao Exato

```python
# auth_service.py linhas 125-130 — onde o email e disparado:
if temporary_password:
    self.email_sender.send_initial_credentials(
        email=event.email,
        temporary_password=temporary_password,
        request_id=request_id,
    )
```

A abordagem recomendada: criar `ActiveCampaignEmailSender` que implementa o mesmo contrato (`send_initial_credentials(email, temporary_password, request_id)`) e substituir o `StubEmailSender` como default quando `initial_credentials_email_provider == "activecampaign"`.

### Requisitos Tecnicos

- **ActiveCampaign API v3**: Endpoint base `https://{account}.api-us1.com/api/3/`
  - Autenticacao: Header `Api-Token: {api_key}`
  - Criar/atualizar contato: `POST /api/3/contact/sync` com body `{"contact": {"email": "...", "firstName": "..."}}`
  - Enviar email transacional: Usar a API de Automations ou Direct Mail. O template deve estar pre-configurado no painel ActiveCampaign — backend envia apenas os dados variaveis.
  - Alternativa para transactional email: ActiveCampaign Postmark integration ou a API de Deals/Custom Objects para trigger de automacao.
- **Observacao**: ActiveCampaign nao tem uma API de "transactional email" pura como SendGrid. A abordagem mais comum e:
  1. Criar contato via `POST /api/3/contact/sync`
  2. Adicionar tag ou custom field ao contato via `POST /api/3/contactTags`
  3. Uma automacao no ActiveCampaign, triggerada pela tag, envia o email com template.
  4. OU usar o endpoint `POST /api/3/campaigns/{id}/send` se for uma campanha one-off.
- **Campos custom para senha temporaria**: Criar um custom field no ActiveCampaign (via painel admin) para `TEMP_PASSWORD` e popular via API antes de triggerar a automacao.

### API ActiveCampaign — Endpoints Relevantes

```
# Criar/atualizar contato
POST /api/3/contact/sync
Headers: Api-Token: {key}
Body: {"contact": {"email": "user@ex.com", "firstName": "Nome"}}

# Adicionar tag ao contato (trigger de automacao)
POST /api/3/contactTags
Body: {"contactTag": {"contact": "{contact_id}", "tag": "{tag_id}"}}

# Atualizar custom field do contato
PUT /api/3/fieldValues
Body: {"fieldValue": {"contact": "{contact_id}", "field": "{field_id}", "value": "senha123"}}
```

### Conformidade Arquitetural

- Service em `backend/app/services/activecampaign_service.py` — segue padrao de outros services (`agent_service.py`, `auth_service.py`).
- Naming `snake_case` para funcoes/variaveis, `PascalCase` para classes.
- Router NAO necessario — integracao e interna via service-to-service.
- Config via `pydantic_settings` em `backend/app/core/config.py`.
- Nao usar Secret Manager client nesta story — usar variavel de ambiente via `Settings` (mesma abordagem de `hotmart_webhook_secret`). Secret Manager pode ser configurado no deploy do Cloud Run para injetar env vars.
- Manter resposta de webhook inalterada — degradacao graciosa significa silenciar falha de email.

### Requisitos de Bibliotecas e Frameworks

- `httpx==0.28.1` — ja no `requirements.txt`, usar para chamadas HTTP sincronas ao ActiveCampaign.
- `tenacity==9.1.4` — ja no `requirements.txt`, usar para retry com backoff exponencial.
- `pydantic-settings` — ja em uso para config.
- **Nenhuma nova dependencia necessaria.**

### Requisitos de Estrutura de Arquivos

- **Novos arquivos**:
  - `backend/app/services/activecampaign_service.py`
  - `backend/tests/services/test_activecampaign_service.py`
- **Arquivos a modificar**:
  - `backend/app/core/config.py` — adicionar campos ActiveCampaign
  - `backend/app/services/auth_service.py` — substituir `StubEmailSender` por `ActiveCampaignEmailSender`
  - `backend/.env.example` — adicionar variaveis ActiveCampaign

### Requisitos de Testes

- Todos os testes devem mockar `httpx.Client` — nenhuma chamada real a API ActiveCampaign.
- Usar `unittest.mock.patch` ou `pytest-mock` para injetar respostas HTTP.
- Garantir que falha no envio de email NAO faz o teste de webhook falhar (degradacao graciosa).
- Testes existentes em `backend/tests/services/test_auth_service.py` devem continuar passando — o `StubEmailSender` deve permanecer como fallback quando `initial_credentials_email_provider == "stub"`.

### Previous Story Intelligence

- Story 1.4 (auth_service.py):
  - O `email_sender` e injetado via construtor com default `StubEmailSender()`.
  - O contrato e: `send_initial_credentials(email=str, temporary_password=str, request_id=str) -> None`.
  - O envio de email ja esta dentro de `_handle_purchase()` apos criacao de usuario — ponto de integracao correto.
  - Testes de webhook existentes passam `email_sender=StubEmailSender()` explicitamente — nao serao afetados.
- Story 1.7 (perfil):
  - Aprendizado: interceptor `camelCase` <-> `snake_case` funciona automaticamente.
  - Padrao de hook com `useCallback`, `useState`, `useEffect`.
- Padroes gerais:
  - Services sao instanciados com `Settings` injetado opcionalmente para testabilidade.
  - Logging estruturado com `structlog` (verificar uso no projeto).
  - Audit logging via `AuditService.log_flow_execution()`.

### Git Intelligence Summary

- Commits recentes:
  - `616f81f` feat(admin): add agent accuracy section to dashboard
  - `62c8774` feat(admin): add audit-logs metrics dashboard with charts and filters
  - `5e4fa2d` feat(audit): log all agent invoke interactions to audit_logs
- Implicacoes:
  - Audit logging esta bem estabelecido no projeto — usar mesmo padrao para registrar envio de email.
  - Nenhuma alteracao recente em `auth_service.py` — baixo risco de conflito.

### Latest Tech Information

- **ActiveCampaign API v3**: Autenticacao via header `Api-Token`. Documentacao em `https://developers.activecampaign.com/reference/overview`.
- **httpx 0.28.1**: Client sincrono com `httpx.Client()`, suporta timeout via `httpx.Timeout(10.0)`.
- **tenacity 9.1.4**: Decorador `@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=4), retry=retry_if_exception_type(...))`.

### Project Context Reference

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-1, Story 1.8]
- [Source: _bmad-output/planning-artifacts/prd.md#FR63]
- [Source: _bmad-output/planning-artifacts/architecture.md#Error-Handling-Retry]
- [Source: backend/app/services/auth_service.py#StubEmailSender]
- [Source: backend/app/core/config.py#initial_credentials_email_provider]
- [Source: _bmad-output/implementation-artifacts/1-4-webhooks-hotmart-provisionamento-e-revogacao.md]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- `pytest tests/services/test_activecampaign_service.py` — 9 tests passed
- `pytest tests/services/test_auth_service.py` — 6 tests passed (zero regressao)
- `ruff check` — limpo apos fix de import sorting

### Completion Notes List

- Criado `ActiveCampaignService` com metodos `create_or_update_contact`, `send_welcome_email`, `_set_contact_field`, `_add_tag`.
- Retry com tenacity (3 tentativas, backoff exponencial 1-4s) em todas as chamadas HTTP — apenas em 5xx e timeouts.
- Erros 4xx levantam `ActiveCampaignError` sem retry.
- Criado `ActiveCampaignEmailSender` adapter que implementa contrato `send_initial_credentials()` de `StubEmailSender`.
- Factory `_build_email_sender()` alterna entre stub/activecampaign baseado em `initial_credentials_email_provider`.
- `_handle_purchase()` agora envolve envio de email em try/except com logging estruturado — degradacao graciosa.
- Config: `activecampaign_api_url`, `activecampaign_api_key`, `activecampaign_welcome_tag_id`, `activecampaign_temp_password_field_id`.
- 9 testes novos cobrindo: sucesso, retry 500, retry esgotado, 4xx sem retry, timeout com retry, degradacao graciosa no webhook.
- Testes existentes de auth_service inalterados e passando.

### File List

- backend/app/services/activecampaign_service.py (new)
- backend/tests/services/test_activecampaign_service.py (new)
- backend/app/core/config.py (modified)
- backend/app/services/auth_service.py (modified)
- backend/.env.example (modified)

## Change Log

- 2026-03-12: Story 1.8 implementada — ActiveCampaignService com retry, adapter para webhook Hotmart, degradacao graciosa, 9 testes.
