# Story 8.3: LGPD - Consentimento, Exclusão e Portabilidade

Status: review

## Story

As a trader,
I want ter controle sobre meus dados pessoais conforme a LGPD,
So that meus direitos de privacidade sejam respeitados.

## Acceptance Criteria

1. **Given** um trader autenticado em `/profile` **When** o trader acessa a seção de privacidade **Then** status do consentimento LGPD é exibido com data de aceite **And** opção de revogar consentimento está disponível

2. **Given** um trader solicitando exclusão de dados **When** o trader acessa "Solicitar exclusão dos meus dados" **Then** confirmação com aviso de consequências é exibida **And** ao confirmar, API REST `POST /api/v1/users/me/data-deletion` processa a solicitação **And** soft-delete é aplicado: dados marcados para exclusão com período de retenção conforme política **And** após período de retenção, dados são permanentemente removidos **And** conta no Firebase Auth é desativada **And** log de auditoria registra a solicitação

3. **Given** um trader solicitando portabilidade **When** o trader acessa "Exportar meus dados" **Then** API REST `GET /api/v1/users/me/data-export` gera arquivo com todos os dados pessoais **And** arquivo inclui: perfil, histórico de operações, recomendações, feedback, XP, missões completadas **And** formato JSON para download **And** log de auditoria registra a solicitação de exportação

## Tasks / Subtasks

- [x] Task 1: Backend — Endpoint de exportação de dados (AC: #3)
  - [x] 1.1 Criar `DataExportService` em `backend/app/services/data_export_service.py`
  - [x] 1.2 Coletar dados de todas as coleções do usuário: `users/{uid}`, `users/{uid}/subscriptions`, operações, recomendações, audit_logs (somente do user)
  - [x] 1.3 Montar payload JSON estruturado com seções: `profile`, `operations`, `recommendations`, `subscriptions`, `audit_logs`
  - [x] 1.4 Registrar evento `user_data_export_requested` em `audit_logs`
  - [x] 1.5 Adicionar endpoint `GET /api/v1/users/me/data-export` em `users_router.py`
  - [x] 1.6 Testes unitários para `DataExportService`

- [x] Task 2: Backend — Endpoint de exclusão de dados (AC: #2)
  - [x] 2.1 Criar `DataDeletionService` em `backend/app/services/data_deletion_service.py`
  - [x] 2.2 Implementar soft-delete: setar `deletion_requested=True`, `deletion_requested_at=now`, `deletion_scheduled_at=now+30d` no documento do user
  - [x] 2.3 Desativar conta Firebase Auth via Admin SDK (`auth.update_user(uid, disabled=True)`)
  - [x] 2.4 Setar `is_active=False` e `subscription_status="cancelled"` no user doc e nos custom claims
  - [x] 2.5 Registrar evento `user_data_deletion_requested` em `audit_logs` (NUNCA deletar audit_logs)
  - [x] 2.6 Adicionar endpoint `POST /api/v1/users/me/data-deletion` em `users_router.py`
  - [x] 2.7 Testes unitários para `DataDeletionService`

- [x] Task 3: Backend — Endpoint de revogação de consentimento (AC: #1)
  - [x] 3.1 Adicionar método `revoke_lgpd_consent` em `UserService`
  - [x] 3.2 Setar `lgpd_consent=False`, `lgpd_consent_revoked_at=now` no user doc
  - [x] 3.3 Registrar evento `user_lgpd_consent_revoked` em `audit_logs`
  - [x] 3.4 Adicionar endpoint `POST /api/v1/users/me/revoke-consent` em `users_router.py`
  - [x] 3.5 Testes unitários

- [x] Task 4: Frontend — Seção de privacidade no perfil (AC: #1, #2, #3)
  - [x] 4.1 Adicionar seção "Privacidade e Dados" na página `/profile`
  - [x] 4.2 Exibir status do consentimento LGPD com data de aceite (campo `lgpd_consent_at` do perfil)
  - [x] 4.3 Botão "Revogar consentimento" com diálogo de confirmação
  - [x] 4.4 Botão "Exportar meus dados" — chama `GET /api/v1/users/me/data-export` e faz download do JSON
  - [x] 4.5 Botão "Solicitar exclusão dos meus dados" com diálogo de consequências (perda de acesso, período de 30 dias, irreversível após prazo)
  - [x] 4.6 Após confirmar exclusão, redirecionar para `/login` com cookies limpos
  - [x] 4.7 Loading states e error handling para cada ação

## Dev Notes

### Padrões Existentes a Seguir

**Consentimento já implementado:**
- `UserService.record_terms_consent()` em `backend/app/services/user_service.py` — padrão de referência para gravar consentimento + audit log
- Campos existentes no Firestore `users/{uid}`: `terms_accepted`, `terms_accepted_at`, `terms_version`, `lgpd_consent`, `lgpd_consent_at`, `lgpd_consent_version`, `consent_source`
- Padrão de audit log: `event_type`, `user_id`, `timestamp`, `request_id`, `idempotent_retry`

**Admin user management:**
- `AdminUsersService` em `backend/app/services/admin_users_service.py` — referência para desativar conta via Firebase Auth
- `auth.update_user(uid, disabled=True)` e update de custom claims

**API Response format:**
```python
# Success
{"status": "success", "data": {...}, "meta": {"request_id": "..."}}
# Error
{"status": "error", "error": {"code": "...", "message": "..."}, "meta": {"request_id": "..."}}
```

**Frontend API calls:**
- Usar `apiRequest<T>()` de `@/lib/api-client.ts` — retorna `payload.data` diretamente
- Profile page existente em `frontend/src/app/(auth)/profile/page.tsx` — adicionar seção abaixo das existentes

### Decisões Arquiteturais Críticas

1. **Soft-delete, NUNCA hard-delete**: Marcar para exclusão com `deletion_scheduled_at` (30 dias). Dados financeiros têm retenção regulatória.
2. **Audit logs IMUTÁVEIS**: Coleção `audit_logs` é append-only. NUNCA deletar/atualizar registros, mesmo em exclusão de conta.
3. **Firebase Admin SDK**: Todas as escritas via backend. Frontend NUNCA escreve no Firestore diretamente.
4. **Versionamento de políticas**: Manter `lgpd_consent_version` para rastreabilidade de qual versão o user aceitou.
5. **Request ID**: Cada ação LGPD deve registrar `request_id` no audit log para rastreabilidade.
6. **Exportação síncrona**: Para MVP, exportação é síncrona (dados não são grandes o suficiente para async). Retornar JSON diretamente.

### Coleções Firestore para Exportação

O `DataExportService` deve coletar dados de:
- `users/{uid}` — perfil (excluir campos internos como `is_active`)
- `users/{uid}/subscriptions` — histórico de assinatura
- `operations` (filtrar por `userId == uid`) — histórico de operações
- `recommendations` (filtrar por `userId == uid`) — recomendações recebidas
- `audit_logs` (filtrar por `user_id == uid`, somente eventos do próprio user) — histórico de ações
- Gamificação: xp, rank, streak, missões (campos no user doc ou subcoleções)

### Project Structure Notes

- Backend services: `backend/app/services/` — um arquivo por service
- Backend routers: `backend/app/api/v1/` — endpoints agrupados por domínio
- Frontend pages: `frontend/src/app/(auth)/profile/page.tsx` — página de perfil existente
- Security: `backend/app/core/security.py` — `get_current_user()` dependency
- Testes: `backend/tests/api/` e `backend/tests/services/` — seguir padrão de `monkeypatch` para Firebase

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 8, Story 8.3]
- [Source: _bmad-output/planning-artifacts/architecture.md#Security, Data Privacy, Firestore Schema]
- [Source: _bmad-output/planning-artifacts/prd.md#FR51-FR53, NFR12]
- [Source: backend/app/services/user_service.py#record_terms_consent]
- [Source: backend/app/services/admin_users_service.py#update_user_status]
- [Source: backend/app/api/v1/users_router.py#terms-consent endpoint]
- [Source: frontend/src/app/(auth)/profile/page.tsx]
- [Source: frontend/src/app/onboarding/terms/page.tsx#LGPD consent flow]

## Dev Agent Record

### Agent Model Used

### Debug Log References

### Completion Notes List

### File List
