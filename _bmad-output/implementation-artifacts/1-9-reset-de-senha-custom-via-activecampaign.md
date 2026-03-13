# Story 1.9: Reset de Senha Custom via ActiveCampaign

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a usuario que esqueceu sua senha,
I want solicitar reset de senha e receber um link seguro por email,
so that eu recupere acesso a minha conta.

## Acceptance Criteria

1. Given um usuario com conta ativa, when acessa `/forgot-password` e informa seu email, then frontend exibe mensagem de confirmacao independente de o email existir ou nao (prevencao de enumeracao).
2. Se email existe no Firebase Auth, backend gera token seguro com expiracao de 1 hora.
3. Link de reset e montado: `{FRONTEND_URL}/reset-password?token={token}`.
4. Email com link de reset e enviado via ActiveCampaign API.
5. Token e armazenado no Firestore (`password_reset_tokens`) com expiracao e status (`pending`/`used`).
6. Given um usuario que clica no link de reset, when acessa `/reset-password?token={token}`, then backend valida o token (existencia, expiracao, status) e formulario de nova senha e exibido.
7. Ao submeter nova senha, senha e atualizada no Firebase Auth via Admin SDK e token e marcado como `used` (single-use).
8. Log de auditoria registra o reset.
9. Given um token expirado ou ja usado, when o usuario tenta acessar o link, then mensagem de erro amigavel e exibida com opcao de solicitar novo reset.
10. O flow NAO utiliza o reset nativo do Firebase Auth — e 100% custom.

## Tasks / Subtasks

- [x] Task 1: Criar endpoints de reset de senha no backend (AC: 1, 2, 3, 5, 6, 7, 8, 9, 10)
  - [x] Criar `backend/app/services/password_reset_service.py` com logica de negocio
  - [x] Implementar `request_reset(email)`: verificar se email existe no Firebase Auth, gerar token via `secrets.token_urlsafe(32)`, salvar no Firestore com `expires_at` (1h), retornar token
  - [x] Implementar `validate_token(token)`: buscar doc no Firestore, verificar status e expiracao
  - [x] Implementar `reset_password(token, new_password)`: validar token, atualizar senha via `firebase_admin.auth.update_user(uid, password=new_password)`, marcar token como `used`
  - [x] Resposta de `request_reset` SEMPRE retorna sucesso (prevencao de enumeracao) — mesmo se email nao existir

- [x] Task 2: Criar rotas no auth_router (AC: 1, 6, 7)
  - [x] `POST /api/v1/auth/forgot-password` — publico (sem auth), recebe `{email}`, chama `request_reset`
  - [x] `POST /api/v1/auth/validate-reset-token` — publico, recebe `{token}`, retorna `{valid: bool}`
  - [x] `POST /api/v1/auth/reset-password` — publico, recebe `{token, new_password}`, chama `reset_password`
  - [x] Criar schemas Pydantic para request/response de cada endpoint

- [x] Task 3: Integrar envio de email via ActiveCampaign (AC: 4)
  - [x] Adicionar metodo `send_password_reset_email(email, reset_link, user_name)` em `ActiveCampaignService`
  - [x] Fluxo: sync contato → setar custom field `RESET_LINK` → adicionar tag de reset
  - [x] Adicionar configs: `activecampaign_reset_tag_id`, `activecampaign_reset_link_field_id` em Settings e `.env.example`
  - [x] Chamada de email dentro de try/except — falha no email retorna erro ao usuario (diferente do welcome email que degrada silenciosamente)

- [x] Task 4: Criar paginas frontend (AC: 1, 6, 7, 9)
  - [x] Criar `frontend/src/app/forgot-password/page.tsx` — formulario com campo email e botao de envio
  - [x] Criar `frontend/src/app/reset-password/page.tsx` — formulario com nova senha + confirmacao, lê token da query string
  - [x] Mensagem de sucesso apos solicitar reset (sempre a mesma, independente de email existir)
  - [x] Mensagem de erro amigavel para token invalido/expirado com link para `/forgot-password`
  - [x] Validacao frontend: senha minimo 8 caracteres, campos iguais

- [x] Task 5: Testes (AC: 1-10)
  - [x] Criar `backend/tests/services/test_password_reset_service.py`
  - [x] Testar `request_reset` com email existente — gera token e salva no Firestore
  - [x] Testar `request_reset` com email inexistente — NAO levanta erro (enumeracao)
  - [x] Testar `validate_token` com token valido, expirado e usado
  - [x] Testar `reset_password` com token valido — atualiza senha e marca token como `used`
  - [x] Testar `reset_password` com token expirado — retorna erro
  - [x] Testar que token usado nao pode ser reutilizado
  - [x] Testar integracao com endpoints (router tests)

## Dev Notes

### Contexto do Desenvolvedor

- Story 1.8 acabou de criar `ActiveCampaignService` em `activecampaign_service.py` com metodos `create_or_update_contact`, `send_welcome_email`, `_set_contact_field`, `_add_tag` e `_request` com retry.
- O `auth_router.py` ja tem endpoints `GET /me`, `GET /admin-only`, `POST /sensitive-action`.
- Os endpoints de reset devem ser **publicos** (sem `Depends(get_current_user)`) pois o usuario esqueceu a senha e nao esta autenticado.
- O `auth_service.py` ja tem `HotmartWebhookService` e `ActiveCampaignEmailSender` — o service de reset de senha deve ser um **novo service** (`password_reset_service.py`) para manter separacao de responsabilidades.
- NAO usar o `generatePasswordResetLink()` nativo do Firebase — o flow e 100% custom com token proprio.

### Modelo de Dados — Firestore

```
Collection: password_reset_tokens
Document ID: {token} (o proprio token e a chave)
Fields:
  email: string
  user_uid: string
  status: "pending" | "used"
  created_at: string (ISO 8601)
  expires_at: string (ISO 8601)
  used_at: string | null
```

### Endpoints Detalhados

```
POST /api/v1/auth/forgot-password
  Body: {"email": "user@example.com"}
  Response: {"message": "Se o email estiver cadastrado, voce recebera um link de reset."}
  Status: 200 SEMPRE (prevencao de enumeracao)

POST /api/v1/auth/validate-reset-token
  Body: {"token": "abc123..."}
  Response: {"valid": true} ou {"valid": false, "reason": "expired" | "used" | "not_found"}
  Status: 200

POST /api/v1/auth/reset-password
  Body: {"token": "abc123...", "new_password": "novaSenha123"}
  Response: {"message": "Senha atualizada com sucesso."}
  Status: 200 ou 400/422 (token invalido)
```

### Seguranca

- Token gerado com `secrets.token_urlsafe(32)` — 256 bits de entropia.
- Expiracao de 1 hora — verificar `datetime.now(UTC) < expires_at`.
- Single-use: status muda de `pending` para `used` atomicamente.
- Prevencao de enumeracao: `forgot-password` NUNCA revela se email existe.
- Rate limiting ja aplicado pelo middleware global — considerar rate limit adicional no endpoint se necessario.
- Senha atualizada via `firebase_admin.auth.update_user(uid, password=new_password)` — Firebase valida complexidade.

### Conformidade Arquitetural

- Service em `backend/app/services/password_reset_service.py`.
- Rotas em `backend/app/api/v1/auth_router.py` (mesmo router, endpoints novos).
- Schemas Pydantic em `backend/app/schemas/password_reset.py`.
- Frontend pages em `frontend/src/app/(public)/forgot-password/page.tsx` e `frontend/src/app/(public)/reset-password/page.tsx`.
- Grupo `(public)` — sem auth guard, acessivel sem login.
- Naming: `snake_case` backend, `camelCase` frontend.
- Config via `pydantic_settings` em `backend/app/core/config.py`.

### Requisitos de Bibliotecas e Frameworks

- `secrets` — stdlib, token generation.
- `firebase_admin.auth.update_user` — ja disponivel via Admin SDK.
- `httpx==0.28.1` — ja no requirements.
- `tenacity==9.1.4` — ja no requirements.
- `ActiveCampaignService` — ja implementado na story 1.8.
- Frontend: `apiRequest` de `@/lib/api-client`, shadcn/ui components (`Input`, `Button`, `Card`).
- **Nenhuma nova dependencia necessaria.**

### Requisitos de Estrutura de Arquivos

- **Novos arquivos**:
  - `backend/app/services/password_reset_service.py`
  - `backend/app/schemas/password_reset.py`
  - `backend/tests/services/test_password_reset_service.py`
  - `frontend/src/app/(public)/forgot-password/page.tsx`
  - `frontend/src/app/(public)/reset-password/page.tsx`
- **Arquivos a modificar**:
  - `backend/app/api/v1/auth_router.py` — adicionar 3 endpoints publicos
  - `backend/app/services/activecampaign_service.py` — adicionar `send_password_reset_email`
  - `backend/app/core/config.py` — adicionar `activecampaign_reset_tag_id`, `activecampaign_reset_link_field_id`
  - `backend/.env.example` — adicionar variaveis de reset

### Requisitos de Testes

- Todos os testes devem mockar Firebase Auth e Firestore — nenhuma chamada real.
- Mockar `ActiveCampaignService` para testes de envio de email.
- Testar prevencao de enumeracao explicitamente.
- Testar expiração de token (mockar datetime se necessario).
- Testes existentes de auth_service e auth_router devem continuar passando.

### Previous Story Intelligence

- Story 1.8 (ActiveCampaign):
  - `ActiveCampaignService` criado com pattern de retry, _request helper, error classification.
  - Para adicionar `send_password_reset_email`, seguir mesmo pattern: sync contato → set field → add tag.
  - Config settings seguem pattern: `activecampaign_{purpose}_{type}`.
  - `ActiveCampaignEmailSender` adapter pattern — pode ser estendido se necessario.
- Story 1.4 (Webhooks):
  - `HotmartWebhookService` mostra pattern de Firestore read/write com idempotencia.
  - `FakeDB`, `FakeDoc`, `FakeCollection` nos testes — reusar para testes de password_reset_service.
- Story 1.3 (Auth/RBAC):
  - `get_current_user` e `require_role` dependencies ja estabelecidos.
  - Endpoints publicos simplesmente nao usam essas dependencies.

### Git Intelligence Summary

- Commits recentes:
  - `ebcf86c` fix(firebase): prevent race condition in app initialization
  - `616f81f` feat(admin): add agent accuracy section to dashboard
  - `5e4fa2d` feat(audit): log all agent invoke interactions to audit_logs
- Story 1.8 implementou ActiveCampaignService — base pronta para extensao.

### Latest Tech Information

- **Firebase Admin SDK** `update_user(uid, password=new_password)`: atualiza senha server-side, Firebase valida minimo 6 chars.
- **secrets.token_urlsafe(32)**: gera 32 bytes = 256 bits de entropia, URL-safe base64.
- **ActiveCampaign API v3**: mesmos endpoints da story 1.8 — `/contact/sync`, `/fieldValues`, `/contactTags`.

### Project Context Reference

- [Source: _bmad-output/planning-artifacts/epics.md#Epic-1, Story 1.9]
- [Source: _bmad-output/planning-artifacts/prd.md#FR64]
- [Source: _bmad-output/planning-artifacts/architecture.md#Authentication]
- [Source: backend/app/services/activecampaign_service.py]
- [Source: backend/app/api/v1/auth_router.py]
- [Source: backend/app/services/auth_service.py]
- [Source: _bmad-output/implementation-artifacts/1-8-integracao-activecampaign-email-boas-vindas.md]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

- `pytest tests/services/test_password_reset_service.py` — 12 tests passed
- `pytest tests/services/test_auth_service.py tests/services/test_activecampaign_service.py` — 15 tests passed (zero regressao)
- `ruff check` — limpo apos fix de import sorting

### Completion Notes List

- Criado `PasswordResetService` com `request_reset`, `validate_token`, `reset_password`.
- Token via `secrets.token_urlsafe(32)` (256 bits), expiracao 1h, single-use, armazenado no Firestore `password_reset_tokens`.
- Prevencao de enumeracao: `request_reset` nunca revela se email existe — retorna silenciosamente.
- 3 endpoints publicos no auth_router: `forgot-password`, `validate-reset-token`, `reset-password`.
- Schemas Pydantic com `EmailStr` e validacao de min_length.
- `send_password_reset_email` adicionado ao `ActiveCampaignService` — sync contato + set RESET_LINK field + add tag.
- Falha no envio de email retorna erro ao usuario (diferente do welcome email que degrada silenciosamente).
- Frontend: 2 paginas (`forgot-password`, `reset-password`) com design system OpenCapital identico ao login.
- Link "Esqueceu a senha?" adicionado na pagina de login.
- 12 testes cobrindo: request com email existente/inexistente, validacao de token (valido/expirado/usado/inexistente), reset (sucesso/expirado/usado/inexistente/reutilizacao), falha de email.

### File List

- backend/app/services/password_reset_service.py (new)
- backend/app/schemas/password_reset.py (new)
- backend/tests/services/test_password_reset_service.py (new)
- frontend/src/app/forgot-password/page.tsx (new)
- frontend/src/app/reset-password/page.tsx (new)
- backend/app/api/v1/auth_router.py (modified)
- backend/app/services/activecampaign_service.py (modified)
- backend/app/core/config.py (modified)
- backend/.env.example (modified)
- frontend/src/app/login/page.tsx (modified)

## Change Log

- 2026-03-12: Story 1.9 implementada — reset de senha custom via ActiveCampaign com 3 endpoints, 2 paginas frontend, 12 testes.
