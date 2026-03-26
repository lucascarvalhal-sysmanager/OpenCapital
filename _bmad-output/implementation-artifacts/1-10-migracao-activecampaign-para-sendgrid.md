# Story 1.10: Migracao Email Provider — ActiveCampaign para SendGrid

Status: review

## Story

As a plataforma,
I want enviar emails transacionais via SendGrid,
So that tenhamos controle total sobre templates, deliverability e suporte a WhatsApp.

## Acceptance Criteria

1. **AC1 — SendGrid Service criado:** `sendgrid_service.py` substitui `activecampaign_service.py` como unica camada de comunicacao com email provider. Usa SendGrid API v3 (Python SDK `sendgrid`). Suporta envio de 6 tipos de email via Dynamic Templates + WhatsApp messaging fallback.
2. **AC2 — 6 Dynamic Templates configurados:** Template IDs referenciados via config (nao hardcoded). Tipos: boas-vindas, reset de senha, confirmacao de pagamento, codigo de login (5 digitos), aviso de novo dispositivo, codigo de login via WhatsApp (fallback).
3. **AC3 — Adapter atualizado em auth_service.py:** `SendGridEmailSender` substitui `ActiveCampaignEmailSender`. Factory `_build_email_sender` atualizada para instanciar SendGrid.
4. **AC4 — password_reset_service.py atualizado:** Usa `sendgrid_service` em vez de `activecampaign_service` para envio de email de reset.
5. **AC5 — stripe_service.py continua usando adapter:** Welcome email via `email_sender.send_initial_credentials()` — sem mudanca na interface. Adicionar envio de email de confirmacao de pagamento via SendGrid.
6. **AC6 — config.py atualizado:** Settings ActiveCampaign removidos. Settings SendGrid adicionados: `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_WELCOME_TEMPLATE_ID`, `SENDGRID_RESET_TEMPLATE_ID`, `SENDGRID_PAYMENT_CONFIRMATION_TEMPLATE_ID`, `SENDGRID_LOGIN_CODE_TEMPLATE_ID`, `SENDGRID_DEVICE_ALERT_TEMPLATE_ID`, `SENDGRID_WHATSAPP_FROM`.
7. **AC7 — activecampaign_service.py removido:** Arquivo deletado do projeto. Nenhuma referencia restante no codigo.
8. **AC8 — Todos os testes atualizados:** Testes de `activecampaign_service` substituidos por testes de `sendgrid_service`. Testes de `password_reset_service`, `auth_service` e `stripe_service` atualizados. Zero regressao.
9. **AC9 — Retry com backoff:** 3 tentativas em caso de falha transiente (5xx, timeout). Backoff exponencial.
10. **AC10 — Degradacao graciosa:** Falha no envio de email NAO bloqueia operacao principal (exceto password reset, que deve retornar erro ao usuario).
11. **AC11 — CI/CD atualizado:** Variaveis ActiveCampaign removidas de `backend-ci-cd.yml`. Variaveis SendGrid adicionadas (env vars + secrets no Google Secret Manager).
12. **AC12 — .env.example atualizado:** Variaveis ActiveCampaign removidas, variaveis SendGrid adicionadas.

## Tasks / Subtasks

- [x] Task 1: Criar `sendgrid_service.py` (AC: 1, 2, 9, 10)
  - [x] 1.1: Instalar dependencia `sendgrid` no `requirements.txt`
  - [x] 1.2: Criar classe `SendGridService` com metodo privado `_send_email(to_email, template_id, dynamic_data)` usando SendGrid Python SDK
  - [x] 1.3: Implementar retry com `tenacity` (3 tentativas, backoff exponencial, retry apenas em erros transientes 5xx/timeout)
  - [x] 1.4: Implementar `send_welcome_email(email, user_name)` — usa template ID de config
  - [x] 1.5: Implementar `send_password_reset_email(email, reset_link, user_name)` — usa template ID de config
  - [x] 1.6: Implementar `send_payment_confirmation_email(email, user_name, product_name, amount)` — usa template ID de config
  - [x] 1.7: Implementar `send_login_code_email(email, code)` — usa template ID de config (preparacao para Story 1.11)
  - [x] 1.8: Implementar `send_device_alert_email(email, device_name, user_name)` — usa template ID de config (preparacao para Story 1.12)
  - [x] 1.9: Implementar `send_login_code_whatsapp(phone, code)` — usa SendGrid WhatsApp Messaging API (preparacao para Story 1.11)
  - [x] 1.10: Escrever testes unitarios para `SendGridService` — cobertura completa de todos os metodos, retry, erros transientes vs permanentes, degradacao graciosa

- [x] Task 2: Atualizar `config.py` e `.env.example` (AC: 6, 12)
  - [x] 2.1: Remover settings ActiveCampaign de `config.py`
  - [x] 2.2: Adicionar settings SendGrid em `config.py`
  - [x] 2.3: Atualizar `.env.example` — remover vars AC, adicionar vars SendGrid
  - [x] 2.4: Atualizar `initial_credentials_email_provider` de "activecampaign" para "sendgrid" como opcao

- [x] Task 3: Atualizar `auth_service.py` — adapter pattern (AC: 3)
  - [x] 3.1: Remover `ActiveCampaignEmailSender` class
  - [x] 3.2: Criar `SendGridEmailSender` class que wrapa `SendGridService.send_welcome_email()`
  - [x] 3.3: Atualizar factory `_build_email_sender` — instanciar `SendGridEmailSender` quando provider = "sendgrid"
  - [x] 3.4: Atualizar testes de `auth_service` — mockar SendGrid em vez de AC

- [x] Task 4: Atualizar `password_reset_service.py` (AC: 4)
  - [x] 4.1: Trocar injecao de `ActiveCampaignService` por `SendGridService`
  - [x] 4.2: Trocar chamada `activecampaign_service.send_password_reset_email()` por `sendgrid_service.send_password_reset_email()`
  - [x] 4.3: Manter comportamento: falha no envio retorna erro ao usuario (diferente da degradacao graciosa de outros emails)
  - [x] 4.4: Atualizar `test_password_reset_service.py` — mockar SendGrid

- [x] Task 5: Atualizar `stripe_service.py` — confirmacao de pagamento (AC: 5)
  - [x] 5.1: Adicionar envio de email de confirmacao de pagamento em `_handle_payment_succeeded()` via `sendgrid_service.send_payment_confirmation_email()`
  - [x] 5.2: Manter welcome email via adapter `email_sender.send_initial_credentials()` (sem mudanca na interface)
  - [x] 5.3: Degradacao graciosa para ambos emails — log erro mas nao propagar
  - [x] 5.4: Atualizar testes de `stripe_service` — mockar SendGrid para payment confirmation

- [x] Task 6: Remover ActiveCampaign completamente (AC: 7)
  - [x] 6.1: Deletar `backend/app/services/activecampaign_service.py`
  - [x] 6.2: Deletar `backend/tests/services/test_activecampaign_service.py`
  - [x] 6.3: Remover imports de ActiveCampaign em todos os arquivos
  - [x] 6.4: Buscar e eliminar QUALQUER referencia restante a "activecampaign" ou "active_campaign" no codigo

- [x] Task 7: Atualizar CI/CD (AC: 11)
  - [x] 7.1: Em `backend-ci-cd.yml`, remover env vars ActiveCampaign (DEV e PROD)
  - [x] 7.2: Em `backend-ci-cd.yml`, remover secret `ACTIVECAMPAIGN_API_KEY` do Google Secret Manager reference
  - [x] 7.3: Adicionar env vars SendGrid (DEV e PROD)
  - [x] 7.4: Adicionar secret `SENDGRID_API_KEY` via Google Secret Manager reference
  - [x] 7.5: Atualizar validacao de required variables no CI/CD

- [x] Task 8: Validacao final e regressao (AC: 8)
  - [x] 8.1: Rodar `ruff check` — zero erros
  - [x] 8.2: Rodar `pytest` completo — 568 passed, zero falhas, zero regressao
  - [x] 8.3: Grep por "activecampaign" (case insensitive) em todo o backend — zero matches
  - [x] 8.4: Verificar que `httpx` e `tenacity` continuam como dependencias

## Dev Notes

### Contexto Critico — O Que Existe Hoje (ActiveCampaign)

**Arquivos que serao MODIFICADOS:**
- `backend/app/core/config.py` (linhas 21-28) — settings AC a remover, SendGrid a adicionar
- `backend/app/services/auth_service.py` (33 linhas) — `ActiveCampaignEmailSender` → `SendGridEmailSender`
- `backend/app/services/password_reset_service.py` (134 linhas) — injecao de AC → SendGrid
- `backend/app/services/stripe_service.py` (linhas 296-308) — adicionar payment confirmation email
- `backend/.env.example` (linhas 13-20) — vars AC → SendGrid
- `.github/workflows/backend-ci-cd.yml` — env vars AC → SendGrid (DEV linhas 68-72, PROD linhas 283-287, secrets linhas 135/350, validacao linhas 84-90/300-306)

**Arquivos que serao DELETADOS:**
- `backend/app/services/activecampaign_service.py` (200 linhas)
- `backend/tests/services/test_activecampaign_service.py` (234 linhas)

**Arquivos que serao CRIADOS:**
- `backend/app/services/sendgrid_service.py` — novo service SendGrid
- `backend/tests/services/test_sendgrid_service.py` — testes do novo service

### Padroes de Codigo a Seguir

**Naming (Python):**
- Funcoes/variaveis: `snake_case`
- Classes: `PascalCase` (ex: `SendGridService`, `SendGridEmailSender`)
- Constantes: `UPPER_SNAKE_CASE`
- Arquivos: `snake_case` (ex: `sendgrid_service.py`)

**Service Pattern (seguir padrao do activecampaign_service.py):**
- Classe com `__init__(self, settings)` recebendo config
- Metodos publicos por tipo de email
- Metodo privado `_send_email()` encapsulando chamada SDK
- Exceptions customizadas: `SendGridError` (permanente), `SendGridTransientError` (retryable)
- Retry via `tenacity`: `@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=4), retry=retry_if_exception_type(SendGridTransientError))`
- Logging via `structlog`

**Adapter Pattern (auth_service.py):**
- Interface: `send_initial_credentials(email, temporary_password, request_id)`
- Factory: `_build_email_sender(settings)` retorna sender baseado em `settings.initial_credentials_email_provider`

**Test Pattern:**
- pytest + httpx (async test client)
- Mockar SendGrid SDK — nenhuma chamada real a API
- Fixtures em `conftest.py`: firebase mock, client, auth
- Testes em `backend/tests/services/test_sendgrid_service.py`
- Testar: happy path, retry em erros transientes, falha permanente, degradacao graciosa

### API Response Wrapper (obrigatorio)

```python
# Sucesso
{"data": {...}, "meta": {"timestamp": "...", "request_id": "..."}}

# Erro
{"error": {"code": "...", "detail": "..."}, "meta": {"timestamp": "...", "request_id": "..."}}
```

### SendGrid Python SDK — Referencia Tecnica

**Instalacao:** `pip install sendgrid`

**Envio com Dynamic Template:**
```python
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

message = Mail(
    from_email=from_email,
    to_emails=to_email,
)
message.template_id = template_id
message.dynamic_template_data = {"name": user_name, "code": "12345"}

sg = SendGridAPIClient(api_key)
response = sg.send(message)
# response.status_code, response.body, response.headers
```

**Classificacao de erros:**
- 2xx: sucesso
- 4xx: erro permanente (bad request, unauthorized) — NAO retry
- 5xx: erro transiente — retry com backoff
- Timeout: transiente — retry

**WhatsApp via SendGrid:**
- Endpoint diferente — usar Twilio/SendGrid WhatsApp Messaging API
- Requer `SENDGRID_WHATSAPP_FROM` (sender number aprovado)

### Config Settings SendGrid (adicionar em config.py)

```python
# SendGrid
sendgrid_api_key: str | None = None
sendgrid_from_email: str | None = None
sendgrid_welcome_template_id: str | None = None
sendgrid_reset_template_id: str | None = None
sendgrid_payment_confirmation_template_id: str | None = None
sendgrid_login_code_template_id: str | None = None
sendgrid_device_alert_template_id: str | None = None
sendgrid_whatsapp_from: str | None = None
```

### Inteligencia da Story Anterior (1.9 — Reset de Senha)

- `PasswordResetService` injeta `ActiveCampaignService` — trocar por `SendGridService`
- Chamada: `activecampaign_service.send_password_reset_email(email, reset_link, user_name)`
- Novo: `sendgrid_service.send_password_reset_email(email, reset_link, user_name)`
- Falha no envio de reset email RETORNA ERRO ao usuario (diferente de welcome email que degrada silenciosamente)
- Testes mockam `ActiveCampaignService` — trocar mock para `SendGridService`
- `ruff check` limpo apos fix de import sorting

### Dependencias Entre Stories

```
Story 1.10 (esta) ← PRE-REQUISITO de:
  - Story 1.11 (2FA codigo login) — usara send_login_code_email e send_login_code_whatsapp
  - Story 1.12 (Device management) — usara send_device_alert_email
  - Story 14.5 ajuste — usara SendGrid
```

Os metodos `send_login_code_email`, `send_device_alert_email` e `send_login_code_whatsapp` devem ser criados NESTA story para que 1.11 e 1.12 possam usa-los diretamente. Nao precisam de testes de integracao com 2FA/devices — apenas testes unitarios do service.

### Project Structure Notes

- Backend: `backend/app/services/` — services layer
- Config: `backend/app/core/config.py` — pydantic-settings
- Tests: `backend/tests/services/` — pytest
- CI/CD: `.github/workflows/backend-ci-cd.yml`
- Secrets: Google Secret Manager (GCP)

### References

- [Source: _bmad-output/planning-artifacts/epics.md — Epic 1, Story 1.10]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-25.md — Secao SendGrid, Dependencias]
- [Source: _bmad-output/planning-artifacts/architecture.md — Service boundaries, auth flow, retry patterns]
- [Source: _bmad-output/planning-artifacts/prd.md — FR88-FR95, Integration Requirements]
- [Source: _bmad-output/implementation-artifacts/1-9-reset-de-senha-custom-via-activecampaign.md — Dev Notes, Patterns]
- [Source: backend/app/services/activecampaign_service.py — Codigo existente a ser substituido]
- [Source: backend/app/services/auth_service.py — Adapter pattern existente]
- [Source: backend/app/services/password_reset_service.py — Injecao de dependencia AC]
- [Source: backend/app/core/config.py — Settings existentes]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Criado `SendGridService` com 6 metodos de email + 1 WhatsApp, retry via tenacity (3 tentativas, backoff exponencial)
- 17 testes unitarios cobrindo: happy path, skip sem template, retry em 5xx, falha em 4xx (sem retry), connection error retry, degradacao graciosa
- `ActiveCampaignEmailSender` substituido por `SendGridEmailSender` em `auth_service.py`
- `PasswordResetService` atualizado: injeta `SendGridService` em vez de `ActiveCampaignService`
- `StripePaymentService` atualizado: adicionado envio de email de confirmacao de pagamento via SendGrid com degradacao graciosa
- `activecampaign_service.py` e `test_activecampaign_service.py` deletados
- `config.py` atualizado: 6 settings AC removidos, 8 settings SendGrid adicionados
- `.env.example` atualizado: vars AC removidas, vars SendGrid adicionadas
- `backend-ci-cd.yml` atualizado: env vars e secrets AC→SendGrid em DEV e PROD
- 568 testes passando, zero regressao
- `ruff check` limpo
- Zero referencias a "activecampaign" no backend

### Change Log

- 2026-03-26: Story 1.10 implementada — migracao completa ActiveCampaign → SendGrid

### File List

**Novos:**
- `backend/app/services/sendgrid_service.py`
- `backend/tests/services/test_sendgrid_service.py`

**Modificados:**
- `backend/app/core/config.py`
- `backend/app/services/auth_service.py`
- `backend/app/services/password_reset_service.py`
- `backend/app/services/stripe_service.py`
- `backend/tests/services/test_password_reset_service.py`
- `backend/requirements.txt`
- `backend/.env.example`
- `.github/workflows/backend-ci-cd.yml`

**Deletados:**
- `backend/app/services/activecampaign_service.py`
- `backend/tests/services/test_activecampaign_service.py`
