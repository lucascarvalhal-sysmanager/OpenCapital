# Story 1.11: Codigo de Verificacao no Login (2FA Email + WhatsApp)

Status: ready-for-dev

## Story

As a usuario,
I want receber um codigo de verificacao ao fazer login,
So that minha conta esteja protegida contra acesso nao autorizado.

## Acceptance Criteria

1. **AC1 — Geracao de codigo:** Backend gera codigo numerico de 5 digitos (00000-99999) ao receber request de verificacao de login. Codigo gerado via `secrets.randbelow(100000)` (crypto-safe).
2. **AC2 — Armazenamento Firestore:** Codigo armazenado em `login_verification_codes/{codeId}` com campos: `userId`, `email`, `code`, `method` (email/whatsapp), `status` (pending/verified/expired/exhausted), `attempts` (int, default 0), `maxAttempts` (3), `createdAt`, `expiresAt` (TTL 10 minutos).
3. **AC3 — Envio por email:** Codigo enviado por email via `sendgrid_service.send_login_code_email(email, code)` usando Dynamic Template configurado em `SENDGRID_LOGIN_CODE_TEMPLATE_ID`.
4. **AC4 — Fallback WhatsApp:** Link "Enviar por WhatsApp" dispara `sendgrid_service.send_login_code_whatsapp(phone, code)` via SendGrid WhatsApp API. Gera novo codigo (invalida o anterior).
5. **AC5 — Tela de input frontend:** Frontend exibe tela de verificacao com 5 campos individuais (1 digito cada), auto-focus, auto-advance entre campos, auto-submit ao completar 5 digitos.
6. **AC6 — Timer de expiracao:** Frontend exibe countdown "Codigo expira em X:XX" (10 minutos). Ao expirar, exibe "Codigo expirado" + botao para reenviar.
7. **AC7 — Reenvio com rate limit:** Link "Reenviar codigo" habilitado apos 60 segundos do ultimo envio. Rate limit no backend: max 5 codigos por hora por email. Apos limite, retorna erro "Muitas tentativas. Aguarde antes de solicitar novo codigo."
8. **AC8 — Tentativas erradas:** Apos 3 tentativas erradas no mesmo codigo, status muda para `exhausted`, novo codigo e gerado e enviado automaticamente. Frontend exibe: "Codigo invalidado. Novo codigo enviado para seu email."
9. **AC9 — Verificacao bem-sucedida:** Apos codigo correto, status muda para `verified`, backend retorna `{verified: true}`. Frontend configura `setPersistence(browserLocalPersistence)` e cria sessao.
10. **AC10 — Codigo expirado:** Quando usuario tenta usar codigo com `expiresAt < now`, backend retorna erro "Codigo expirado" + `expired: true`. Frontend exibe mensagem + botao para reenviar.
11. **AC11 — Redirect pos-verificacao:** Apos verificacao bem-sucedida, se subscription != "active", frontend redireciona para `/renovacao` (gate de assinatura — Story 1.13). Caso contrario, segue fluxo normal (onboarding checks, then dashboard).
12. **AC12 — Endpoints REST:** Tres novos endpoints publicos no `auth_router.py`:
    - `POST /api/v1/auth/verify-login` — recebe Firebase ID token, gera codigo, envia email, retorna `{codeSent: true, email: "masked"}`
    - `POST /api/v1/auth/verify-code` — recebe `codeId` + `code`, valida, retorna `{verified: true}` ou erro
    - `POST /api/v1/auth/resend-code` — recebe `codeId` + `method` (email/whatsapp), gera novo codigo, envia, retorna novo `codeId`
13. **AC13 — Testes completos:** Testes unitarios para `verification_code_service.py` e testes de integracao para os 3 endpoints. Zero regressao em testes existentes.

## Tasks / Subtasks

### Backend

- [ ] Task 1: Criar `verification_code_service.py` (AC: 1, 2, 3, 4, 7, 8, 9, 10)
  - [ ] 1.1: Criar `backend/app/services/verification_code_service.py` com classe `VerificationCodeService`
  - [ ] 1.2: Implementar `__init__(self, settings=None)` — instancia `SendGridService` internamente, inicializa Firestore client via `firebase_admin.firestore`
  - [ ] 1.3: Implementar `generate_code() -> str` — gera codigo de 5 digitos com `secrets.randbelow(100000)`, retorna zero-padded string
  - [ ] 1.4: Implementar `create_and_send_code(user_id, email, method="email") -> str` que:
    - Verifica rate limit (max 5 codigos por hora por email) consultando `login_verification_codes` com filtro `email == email AND createdAt > now - 1h AND status != "expired"`
    - Gera codigo via `generate_code()`
    - Salva documento em `login_verification_codes/{codeId}` com todos os campos do AC2
    - Envia via `sendgrid_service.send_login_code_email(email, code)` ou `send_login_code_whatsapp(phone, code)`
    - Retorna `codeId`
  - [ ] 1.5: Implementar `verify_code(code_id, code) -> dict` que:
    - Busca documento por `code_id`
    - Se nao encontrado: raise `AppException(code="CODE_NOT_FOUND")`
    - Se `status == "verified"`: raise `AppException(code="CODE_ALREADY_USED")`
    - Se `status == "exhausted"`: raise `AppException(code="CODE_EXHAUSTED")`
    - Se `expiresAt < now`: atualiza status para "expired", raise `AppException(code="CODE_EXPIRED", detail="Codigo expirado")`
    - Se `code` incorreto: incrementa `attempts`. Se `attempts >= maxAttempts`: status = "exhausted", gera novo codigo automaticamente, retorna `{verified: false, exhausted: true, newCodeId: "..."}`
    - Se `code` correto: status = "verified", retorna `{verified: true}`
  - [ ] 1.6: Implementar `resend_code(code_id, method="email") -> str` que:
    - Busca documento atual e invalida (status = "expired")
    - Cria novo codigo via `create_and_send_code` (reutiliza rate limit check)
    - Retorna novo `codeId`
  - [ ] 1.7: Implementar `_invalidate_pending_codes(user_id)` — marca todos os codigos pending do usuario como expired (evita codigos orfaos)

- [ ] Task 2: Criar schemas Pydantic (AC: 12)
  - [ ] 2.1: Criar `backend/app/schemas/verification_code.py` com:
    - `VerifyLoginRequest(BaseModel)`: nenhum body field (token vem no header Authorization)
    - `VerifyCodeRequest(BaseModel)`: `code_id: str`, `code: str = Field(min_length=5, max_length=5, pattern="^[0-9]{5}$")`
    - `ResendCodeRequest(BaseModel)`: `code_id: str`, `method: Literal["email", "whatsapp"] = "email"`, `phone: str | None = None` (obrigatorio se method=whatsapp)

- [ ] Task 3: Criar endpoints no `auth_router.py` (AC: 12)
  - [ ] 3.1: Adicionar `POST /api/v1/auth/verify-login` — usa `get_authenticated_user` dependency (identity token, sem check de subscription). Chama `verification_code_service.create_and_send_code(user.uid, user.email)`. Retorna `{codeSent: true, email: masked_email, codeId: "..."}`
  - [ ] 3.2: Adicionar `POST /api/v1/auth/verify-code` — publico (sem auth dependency, pois usuario ainda nao tem sessao completa). Recebe `VerifyCodeRequest`. Chama `verification_code_service.verify_code(code_id, code)`. Retorna resultado.
  - [ ] 3.3: Adicionar `POST /api/v1/auth/resend-code` — publico. Recebe `ResendCodeRequest`. Chama `verification_code_service.resend_code(code_id, method)`. Retorna `{codeSent: true, codeId: "new_id"}`
  - [ ] 3.4: Implementar `_mask_email(email)` helper — ex: "a***@gmail.com"
  - [ ] 3.5: Adicionar factory `_get_verification_service() -> VerificationCodeService`

- [ ] Task 4: Testes backend (AC: 13)
  - [ ] 4.1: Criar `backend/tests/services/test_verification_code_service.py` com testes:
    - `test_generate_code_returns_5_digits`
    - `test_generate_code_is_zero_padded`
    - `test_create_and_send_code_happy_path`
    - `test_create_and_send_code_rate_limit_exceeded`
    - `test_verify_code_correct`
    - `test_verify_code_incorrect_increments_attempts`
    - `test_verify_code_exhausted_after_3_attempts`
    - `test_verify_code_expired`
    - `test_verify_code_already_used`
    - `test_verify_code_not_found`
    - `test_resend_code_invalidates_previous`
    - `test_resend_code_respects_rate_limit`
    - `test_invalidate_pending_codes`
  - [ ] 4.2: Criar `backend/tests/test_verification_code_endpoints.py` com testes de integracao:
    - `test_verify_login_generates_and_sends_code`
    - `test_verify_login_requires_auth`
    - `test_verify_code_correct_returns_verified`
    - `test_verify_code_wrong_returns_error`
    - `test_verify_code_expired_returns_expired`
    - `test_resend_code_returns_new_code_id`
    - `test_resend_code_whatsapp_requires_phone`
  - [ ] 4.3: Rodar `ruff check` — zero erros
  - [ ] 4.4: Rodar `pytest` completo — zero falhas, zero regressao

### Frontend

- [ ] Task 5: Criar componente `VerificationCodeInput` (AC: 5, 6)
  - [ ] 5.1: Criar `frontend/src/components/login/verification-code-input.tsx`
  - [ ] 5.2: Implementar 5 campos `<input>` individuais (1 digito cada):
    - Auto-focus no primeiro campo
    - Auto-advance ao digitar (focus no proximo campo)
    - Backspace volta ao campo anterior
    - Paste suportado (cola codigo de 5 digitos distribuindo entre campos)
    - `inputMode="numeric"` e `pattern="[0-9]"` para mobile keyboard
  - [ ] 5.3: Callback `onComplete(code: string)` disparado quando 5 digitos preenchidos
  - [ ] 5.4: Prop `disabled: boolean` para bloquear durante verificacao
  - [ ] 5.5: Prop `error: string | null` para exibir mensagem de erro abaixo dos campos
  - [ ] 5.6: Animacao de shake nos campos quando erro

- [ ] Task 6: Criar pagina/tela de verificacao (AC: 5, 6, 7, 8, 9, 10, 11)
  - [ ] 6.1: Criar `frontend/src/app/login/verify/page.tsx` (rota: `/login/verify`)
  - [ ] 6.2: Layout: reutilizar estetica da pagina de login (dark theme, NetworkBackground no painel esquerdo)
  - [ ] 6.3: Conteudo do painel direito:
    - Titulo: "Verificacao de seguranca" (syne font, mesma do login)
    - Subtitulo: "Enviamos um codigo de 5 digitos para [masked_email]"
    - Componente `VerificationCodeInput`
    - Timer countdown: "Codigo expira em 9:45" (atualiza a cada segundo)
    - Link "Reenviar codigo" (desabilitado nos primeiros 60s, com countdown "Reenviar em Xs")
    - Link "Enviar por WhatsApp" (abre input de telefone, envia via whatsapp method)
    - Mensagens de erro contextuais (expirado, invalido, exhausted)
  - [ ] 6.4: Estado: `codeId` recebido via query param ou sessionStorage (do verify-login response)
  - [ ] 6.5: Auto-submit: ao completar 5 digitos, chama `POST /api/v1/auth/verify-code`
  - [ ] 6.6: Pos-verificacao: se `verified: true`, configura `setPersistence(browserLocalPersistence)`, seta cookies (auth_token, user_role), segue fluxo de redirecionamento (onboarding checks ou dashboard)
  - [ ] 6.7: Se `exhausted: true`: exibe mensagem + auto-atualiza com novo `codeId`
  - [ ] 6.8: Se `expired: true`: exibe "Codigo expirado" + habilita "Reenviar codigo"

- [ ] Task 7: Modificar pagina de login existente (AC: 12)
  - [ ] 7.1: Modificar `frontend/src/app/login/page.tsx`:
    - Apos `signInWithEmailAndPassword` bem-sucedido, em vez de ir direto para onboarding/dashboard:
    - Chamar `POST /api/v1/auth/verify-login` com o ID token no header
    - Se `codeSent: true`: redirecionar para `/login/verify` passando `codeId` e `maskedEmail`
    - Se endpoint retornar erro, exibir mensagem de erro
  - [ ] 7.2: Armazenar `codeId` e `maskedEmail` em `sessionStorage` (nao query params por seguranca)
  - [ ] 7.3: Preservar o Firebase credential em memoria (nao fazer signOut) — usuario ja autenticou no Firebase, so falta verificar o codigo

- [ ] Task 8: Testes frontend (AC: 13)
  - [ ] 8.1: Criar teste para `VerificationCodeInput` — renderiza 5 inputs, auto-advance, paste, onComplete callback
  - [ ] 8.2: Criar teste para pagina `/login/verify` — mock API calls, verificacao bem-sucedida, erro, expiracao

## Dev Notes

### Contexto Critico — Fluxo de Login Atual vs Novo

**Fluxo ATUAL (sem 2FA):**
```
1. Usuario digita email + senha
2. Firebase Auth valida credenciais (frontend SDK)
3. Frontend obtem ID token + custom claims
4. Frontend seta cookies (auth_token, user_role, must_change_password)
5. Verifica onboarding status → redirect para onboarding ou dashboard
```

**Fluxo NOVO (com 2FA — esta story):**
```
1. Usuario digita email + senha
2. Firebase Auth valida credenciais (frontend SDK)
3. Frontend obtem ID token
4. Frontend chama POST /api/v1/auth/verify-login com ID token
5. Backend gera codigo 5 digitos, salva no Firestore, envia por email
6. Frontend redireciona para /login/verify com codeId
7. Usuario digita codigo
8. Frontend chama POST /api/v1/auth/verify-code com codeId + code
9. Se valido: frontend seta cookies, configura persistence, segue onboarding/dashboard
10. Se invalido: mostra erro, incrementa tentativas
11. Apos 3 erros: novo codigo gerado automaticamente
```

**IMPORTANTE:** O Firebase Auth credential ja foi validado no passo 2. O usuario ja esta "autenticado" no Firebase. O 2FA e uma camada ADICIONAL no backend. O frontend NAO faz signOut entre o login e a verificacao do codigo. O ID token ja esta disponivel para chamadas autenticadas.

### Arquivos a CRIAR

| Arquivo | Descricao |
|---------|-----------|
| `backend/app/services/verification_code_service.py` | Service principal: gera, armazena, valida codigos |
| `backend/app/schemas/verification_code.py` | Pydantic schemas para request/response |
| `backend/tests/services/test_verification_code_service.py` | Testes unitarios do service |
| `backend/tests/test_verification_code_endpoints.py` | Testes de integracao dos endpoints |
| `frontend/src/components/login/verification-code-input.tsx` | Componente de input de 5 digitos |
| `frontend/src/app/login/verify/page.tsx` | Pagina de verificacao de codigo |

### Arquivos a MODIFICAR

| Arquivo | Modificacao |
|---------|-------------|
| `backend/app/api/v1/auth_router.py` | Adicionar 3 endpoints: verify-login, verify-code, resend-code |
| `frontend/src/app/login/page.tsx` | Apos login Firebase, chamar verify-login e redirecionar para /login/verify |

### Arquivos Existentes — Referencia de Contexto

**`backend/app/api/v1/auth_router.py`** (81 linhas):
- Router: `APIRouter(prefix="/api/v1/auth", tags=["auth"])`
- Ja tem endpoints: `/me`, `/admin-only`, `/sensitive-action`, `/forgot-password`, `/validate-reset-token`, `/reset-password`
- Padrao de factory: `_get_reset_service()` retorna `PasswordResetService()`
- Usa `get_current_user` dependency para endpoints autenticados
- Usa `success_response()` wrapper para todas as respostas
- Request ID extraido via `getattr(request.state, "request_id", None)`

**`backend/app/api/deps.py`** (47 linhas):
- `get_current_user` — verifica token + subscription + role (BLOQUEANTE para subscription cancelada)
- `get_authenticated_user` — verifica token via `verify_identity_token` (NAO verifica subscription). **USAR ESTE para verify-login** pois usuario pode nao ter subscription ativa ainda
- `require_role(*roles)` — decorator para roles

**`backend/app/core/security.py`** (102 linhas):
- `verify_access_token(token)` — valida ID token, verifica revogacao, verifica subscription expirada, retorna `UserContext`
- `verify_identity_token(token)` — valida ID token, SEM verificar subscription. **Usar este no verify-login** pois o usuario pode estar com subscription expirada mas precisa completar o 2FA
- `UserContext` dataclass com: `uid, email, role, subscription, subscription_expires_at, must_change_password, claims`

**`backend/app/core/response.py`**:
- `success_response(data, request_id)` — wrapper obrigatorio: `{"data": {...}, "meta": {"timestamp": "...", "request_id": "..."}}`
- `error_response(code, detail, request_id, field, status_code)` — para erros

**`backend/app/core/exceptions.py`**:
- `AppException(code, detail, status_code, field)` — exception padrao do projeto

**`backend/app/core/config.py`** (63 linhas):
- Pydantic Settings com todas as configuracoes
- Ja contem (apos Story 1.10): `sendgrid_api_key`, `sendgrid_login_code_template_id`, `sendgrid_whatsapp_from`
- Rate limit settings existentes: `rate_limit_window_seconds`, `rate_limit_max_requests_ip`, `rate_limit_max_requests_user`

**`backend/app/core/firebase.py`** (63 linhas):
- `get_firebase_app()` — inicializa Firebase Admin SDK (thread-safe, singleton)
- Usar `firebase_admin.firestore.client()` para acessar Firestore no backend

**`frontend/src/app/login/page.tsx`** (399 linhas):
- Componente `LoginPage` com formulario email/senha
- Usa `signInWithEmailAndPassword(auth, email, password)` do Firebase SDK
- Apos login bem-sucedido: obtem ID token, custom claims, seta cookies, verifica onboarding, redireciona
- **Ponto de insercao do 2FA:** Entre o `signInWithEmailAndPassword` (linha 101) e o redirecionamento (linhas 107-135)
- Design system: dark theme (#0A0A0A), signal-green para acentos, fonte Syne para titulos, rounded-xl, animate-capital-reveal

**`frontend/src/lib/api-client.ts`** (81 linhas):
- `apiRequest<T>(path, options)` — fetch wrapper com auth token automatico
- Adiciona `Authorization: Bearer {token}` automaticamente
- Parseia response e retorna `payload.data`
- Redirect para logout em 401

**`frontend/src/lib/firebase.ts`** (49 linhas):
- Exporta `auth` (Firebase Auth instance) e `db` (Firestore instance)
- **NAO tem `setPersistence` configurado** — Story 1.14 adicionara isso, mas esta story pode preparar o terreno

**`frontend/src/components/login/network-background.tsx`**:
- Background animado usado na pagina de login — reutilizar na pagina de verificacao

### Firestore Collection Schema

```
login_verification_codes/{codeId}
  userId: string          // Firebase Auth UID
  email: string           // Email do usuario
  code: string            // Codigo de 5 digitos (zero-padded, ex: "04823")
  method: string          // "email" | "whatsapp"
  status: string          // "pending" | "verified" | "expired" | "exhausted"
  attempts: number        // Numero de tentativas erradas (0-3)
  maxAttempts: number     // Sempre 3
  createdAt: timestamp    // Firestore server timestamp
  expiresAt: timestamp    // createdAt + 10 minutos
```

**Regras de negocio:**
- `status` transicoes: `pending → verified` (sucesso), `pending → expired` (TTL), `pending → exhausted` (3 erros)
- Rate limit: contar documentos com `email == X AND createdAt > now - 1h` (qualquer status exceto expired por TTL natural). Max 5.
- Ao criar novo codigo, invalidar todos os codigos pending do mesmo usuario (`_invalidate_pending_codes`)

### Endpoint Contracts

**POST /api/v1/auth/verify-login**
- Auth: `get_authenticated_user` (identity token, sem subscription check)
- Request body: nenhum (userId e email vem do token)
- Response (200):
```json
{
  "data": {
    "code_sent": true,
    "email": "a***@gmail.com",
    "code_id": "abc123def456"
  },
  "meta": {"timestamp": "...", "request_id": "..."}
}
```
- Erros: `429 RATE_LIMIT_EXCEEDED` ("Muitas tentativas. Aguarde antes de solicitar novo codigo.")

**POST /api/v1/auth/verify-code**
- Auth: nenhum (endpoint publico — codeId funciona como token temporario)
- Request body:
```json
{
  "code_id": "abc123def456",
  "code": "04823"
}
```
- Response sucesso (200):
```json
{
  "data": {"verified": true},
  "meta": {"timestamp": "...", "request_id": "..."}
}
```
- Response erro — codigo incorreto (400):
```json
{
  "error": {"code": "INVALID_CODE", "detail": "Codigo incorreto. X tentativa(s) restante(s)."},
  "meta": {"timestamp": "...", "request_id": "..."}
}
```
- Response erro — exhausted (400):
```json
{
  "data": {"verified": false, "exhausted": true, "new_code_id": "new123"},
  "meta": {"timestamp": "...", "request_id": "..."}
}
```
- Response erro — expirado (400):
```json
{
  "error": {"code": "CODE_EXPIRED", "detail": "Codigo expirado"},
  "meta": {"timestamp": "...", "request_id": "..."}
}
```

**POST /api/v1/auth/resend-code**
- Auth: nenhum (endpoint publico)
- Request body:
```json
{
  "code_id": "abc123def456",
  "method": "email",
  "phone": null
}
```
- Response (200):
```json
{
  "data": {
    "code_sent": true,
    "code_id": "new456ghi789"
  },
  "meta": {"timestamp": "...", "request_id": "..."}
}
```
- Erros: `429 RATE_LIMIT_EXCEEDED`, `404 CODE_NOT_FOUND`

### Padroes de Codigo a Seguir

**Python (backend):**
- Funcoes/variaveis: `snake_case`
- Classes: `PascalCase` (ex: `VerificationCodeService`)
- Constantes: `UPPER_SNAKE_CASE` (ex: `MAX_ATTEMPTS = 3`, `CODE_TTL_MINUTES = 10`, `MAX_CODES_PER_HOUR = 5`)
- Arquivos: `snake_case` (ex: `verification_code_service.py`)
- Imports: `from __future__ import annotations` no topo de todo arquivo Python
- Logging: `structlog` (consistente com projeto)
- Exceptions: usar `AppException` do `app.core.exceptions`
- Response: sempre usar `success_response()` de `app.core.response`
- Factory pattern para services no router (ex: `_get_verification_service()`)

**TypeScript (frontend):**
- Componentes: PascalCase com `.tsx` extension
- Props com `type` (nao `interface`)
- API calls via `apiRequest` de `@/lib/api-client`
- Estilos: Tailwind CSS classes, design system dark (#0A0A0A), signal-green para acentos
- Fonte Syne para titulos, cn() helper para classnames condicionais
- Animacoes: `animate-capital-reveal` para entrada de elementos

**Test patterns (backend):**
- pytest + httpx (async test client)
- Mockar Firestore e SendGrid — nenhuma chamada real
- Fixtures em `conftest.py`: firebase mock, test client
- Testes nomeados: `test_<cenario_descritivo>`
- Usar `pytest.raises(AppException)` para testar erros

### Codigo de Referencia — verification_code_service.py (esqueleto)

```python
from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta

import structlog
from google.cloud.firestore_v1 import FieldFilter

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.core.firebase import get_firebase_app

logger = structlog.get_logger()

MAX_ATTEMPTS = 3
CODE_TTL_MINUTES = 10
MAX_CODES_PER_HOUR = 5
COLLECTION = "login_verification_codes"


class VerificationCodeService:
    def __init__(self, settings: Settings | None = None) -> None:
        from firebase_admin import firestore
        from app.services.sendgrid_service import SendGridService

        self._settings = settings or get_settings()
        get_firebase_app()
        self._db = firestore.client()
        self._sendgrid = SendGridService(settings=self._settings)

    def generate_code(self) -> str:
        return f"{secrets.randbelow(100000):05d}"

    def create_and_send_code(self, user_id: str, email: str, method: str = "email", phone: str | None = None) -> str:
        self._check_rate_limit(email)
        self._invalidate_pending_codes(user_id)
        code = self.generate_code()
        now = datetime.now(UTC)
        expires_at = now + timedelta(minutes=CODE_TTL_MINUTES)
        doc_ref = self._db.collection(COLLECTION).document()
        doc_ref.set({
            "userId": user_id,
            "email": email,
            "code": code,
            "method": method,
            "status": "pending",
            "attempts": 0,
            "maxAttempts": MAX_ATTEMPTS,
            "createdAt": now,
            "expiresAt": expires_at,
        })
        if method == "whatsapp" and phone:
            self._sendgrid.send_login_code_whatsapp(phone, code)
        else:
            self._sendgrid.send_login_code_email(email, code)
        logger.info("verification_code_created", user_id=user_id, method=method, code_id=doc_ref.id)
        return doc_ref.id

    def verify_code(self, code_id: str, code: str) -> dict:
        # ... implementation per AC specs
        pass

    def resend_code(self, code_id: str, method: str = "email", phone: str | None = None) -> str:
        # ... implementation per AC specs
        pass

    def _check_rate_limit(self, email: str) -> None:
        one_hour_ago = datetime.now(UTC) - timedelta(hours=1)
        query = (
            self._db.collection(COLLECTION)
            .where(filter=FieldFilter("email", "==", email))
            .where(filter=FieldFilter("createdAt", ">", one_hour_ago))
        )
        count = len(list(query.stream()))
        if count >= MAX_CODES_PER_HOUR:
            raise AppException(
                code="RATE_LIMIT_EXCEEDED",
                detail="Muitas tentativas. Aguarde antes de solicitar novo codigo.",
                status_code=429,
            )

    def _invalidate_pending_codes(self, user_id: str) -> None:
        query = (
            self._db.collection(COLLECTION)
            .where(filter=FieldFilter("userId", "==", user_id))
            .where(filter=FieldFilter("status", "==", "pending"))
        )
        for doc in query.stream():
            doc.reference.update({"status": "expired"})
```

### Codigo de Referencia — auth_router.py (novos endpoints)

```python
# Adicionar ao auth_router.py existente

from app.api.deps import get_authenticated_user
from app.schemas.verification_code import VerifyCodeRequest, ResendCodeRequest
from app.services.verification_code_service import VerificationCodeService

AUTHENTICATED_USER_DEP = Depends(get_authenticated_user)


def _get_verification_service() -> VerificationCodeService:
    return VerificationCodeService()


def _mask_email(email: str) -> str:
    local, domain = email.split("@")
    if len(local) <= 2:
        masked = local[0] + "***"
    else:
        masked = local[0] + "***" + local[-1]
    return f"{masked}@{domain}"


@router.post("/verify-login")
def verify_login(request: Request, user: UserContext = AUTHENTICATED_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    service = _get_verification_service()
    code_id = service.create_and_send_code(user.uid, user.email)
    return success_response(
        {
            "code_sent": True,
            "email": _mask_email(user.email),
            "code_id": code_id,
        },
        request_id=request_id,
    )


@router.post("/verify-code")
def verify_code(request: Request, body: VerifyCodeRequest):
    request_id = getattr(request.state, "request_id", None)
    service = _get_verification_service()
    result = service.verify_code(body.code_id, body.code)
    return success_response(result, request_id=request_id)


@router.post("/resend-code")
def resend_code(request: Request, body: ResendCodeRequest):
    request_id = getattr(request.state, "request_id", None)
    service = _get_verification_service()
    new_code_id = service.resend_code(body.code_id, body.method, body.phone)
    return success_response(
        {"code_sent": True, "code_id": new_code_id},
        request_id=request_id,
    )
```

### Codigo de Referencia — Frontend login/page.tsx (modificacao)

O bloco `onSubmit` deve ser modificado. Apos `signInWithEmailAndPassword`:

```typescript
// ANTES (atual): seta cookies e redireciona
// DEPOIS (novo): chama verify-login e redireciona para /login/verify

const credential = await signInWithEmailAndPassword(auth, email, password);
const idToken = await credential.user.getIdToken();

// Chamar backend para gerar codigo 2FA
const baseUrl = process.env.NEXT_PUBLIC_API_URL;
const verifyResponse = await fetch(`${baseUrl}/api/v1/auth/verify-login`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Bearer ${idToken}`,
  },
});

if (!verifyResponse.ok) {
  const errorPayload = await verifyResponse.json();
  throw new Error(errorPayload?.error?.detail ?? "Erro ao gerar codigo de verificacao");
}

const verifyData = await verifyResponse.json();
// Armazenar dados para a pagina de verificacao
sessionStorage.setItem("verify_code_id", verifyData.data.code_id);
sessionStorage.setItem("verify_email", verifyData.data.email);
sessionStorage.setItem("verify_id_token", idToken);

// Redirecionar para pagina de verificacao
router.replace("/login/verify");
```

### Codigo de Referencia — VerificationCodeInput (esqueleto)

```tsx
"use client";

import { cn } from "@/lib/utils";
import { useRef, useState, useCallback, useEffect, type ClipboardEvent, type KeyboardEvent, type ChangeEvent } from "react";

type VerificationCodeInputProps = {
  length?: number;
  onComplete: (code: string) => void;
  disabled?: boolean;
  error?: string | null;
};

export function VerificationCodeInput({
  length = 5,
  onComplete,
  disabled = false,
  error = null,
}: VerificationCodeInputProps) {
  const [values, setValues] = useState<string[]>(Array(length).fill(""));
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);
  const [shake, setShake] = useState(false);

  useEffect(() => {
    if (error) {
      setShake(true);
      const timer = setTimeout(() => setShake(false), 600);
      return () => clearTimeout(timer);
    }
  }, [error]);

  // Auto-focus first input
  useEffect(() => {
    inputRefs.current[0]?.focus();
  }, []);

  const handleChange = useCallback((index: number, e: ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value.replace(/\D/g, "").slice(-1);
    const next = [...values];
    next[index] = val;
    setValues(next);
    if (val && index < length - 1) {
      inputRefs.current[index + 1]?.focus();
    }
    if (next.every((v) => v !== "")) {
      onComplete(next.join(""));
    }
  }, [values, length, onComplete]);

  const handleKeyDown = useCallback((index: number, e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && !values[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
  }, [values]);

  const handlePaste = useCallback((e: ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, length);
    if (pasted.length === length) {
      const next = pasted.split("");
      setValues(next);
      inputRefs.current[length - 1]?.focus();
      onComplete(next.join(""));
    }
  }, [length, onComplete]);

  return (
    <div>
      <div className={cn("flex gap-3 justify-center", shake && "animate-shake")}>
        {values.map((val, i) => (
          <input
            key={i}
            ref={(el) => { inputRefs.current[i] = el; }}
            type="text"
            inputMode="numeric"
            pattern="[0-9]"
            maxLength={1}
            value={val}
            onChange={(e) => handleChange(i, e)}
            onKeyDown={(e) => handleKeyDown(i, e)}
            onPaste={i === 0 ? handlePaste : undefined}
            disabled={disabled}
            className={cn(
              "h-14 w-12 rounded-xl border bg-white/[0.04] text-center text-[20px] font-semibold text-white outline-none transition-all duration-300",
              error
                ? "border-loss/40"
                : "border-white/[0.06] focus:border-signal-green/40 focus:shadow-[0_0_0_3px_rgba(28,124,84,0.1)]",
              disabled && "opacity-50 cursor-not-allowed"
            )}
          />
        ))}
      </div>
      {error && (
        <p className="mt-3 text-center text-[13px] text-loss/90">{error}</p>
      )}
    </div>
  );
}
```

### SendGrid Integration Points (from Story 1.10)

Esta story consome dois metodos criados na Story 1.10 (`sendgrid_service.py`):

1. **`send_login_code_email(email: str, code: str)`** — Envia email com Dynamic Template `SENDGRID_LOGIN_CODE_TEMPLATE_ID`. Dynamic data: `{"code": "04823"}`.
2. **`send_login_code_whatsapp(phone: str, code: str)`** — Envia WhatsApp message via SendGrid Messaging API. Usa `SENDGRID_WHATSAPP_FROM` como sender number.

Ambos os metodos ja existem no `sendgrid_service.py` criado pela Story 1.10. Esta story apenas os CONSOME — nao precisa cria-los.

### Seguranca

- **Codigo gerado com `secrets.randbelow`** — crypto-safe, nao `random.randint`
- **Rate limit backend:** max 5 codigos por hora por email — previne brute force e abuse
- **Max 3 tentativas por codigo** — previne guessing (probabilidade: 3/100000 = 0.003%)
- **TTL 10 minutos** — codigo expira automaticamente
- **Codigos anteriores invalidados** ao gerar novo (previne reuso)
- **codeId como token temporario** — UUID longo, impraticavel de adivinhar
- **verify-code e resend-code sao publicos** — o codeId funciona como bearer token temporario. Alternativa: exigir ID token Firebase nesses endpoints tambem (mas adiciona complexidade no frontend pois o usuario ja autenticou). Decisao: manter publico com codeId como secret.
- **Email mascarado** na resposta de verify-login — nao expor email completo em nenhuma response

### Dependencias Entre Stories

```
Story 1.10 (SendGrid) ← PRE-REQUISITO
  Provee: sendgrid_service.send_login_code_email(), send_login_code_whatsapp()
  Status: deve estar implementada ANTES desta story

Story 1.11 (esta) → CONSUMIDA POR:
  Story 1.12 (Device Management) — fluxo de login integrara device check ANTES do 2FA
  (Na Story 1.12, o endpoint verify-login sera expandido para incluir device check)

Story 1.13 (Gate Assinatura) — pos-verificacao, redirect para /renovacao se subscription inativa
Story 1.14 (Sessao Longa) — setPersistence configurado no frontend
```

### Project Structure Notes

```
backend/
  app/
    api/
      v1/
        auth_router.py          # MODIFICAR — adicionar 3 endpoints
    core/
      config.py                 # REFERENCIA — settings SendGrid ja existem (Story 1.10)
      exceptions.py             # REFERENCIA — AppException
      firebase.py               # REFERENCIA — get_firebase_app()
      response.py               # REFERENCIA — success_response()
      security.py               # REFERENCIA — verify_identity_token, UserContext
    schemas/
      verification_code.py      # CRIAR — Pydantic schemas
    services/
      verification_code_service.py  # CRIAR — service principal
      sendgrid_service.py       # REFERENCIA — send_login_code_email, send_login_code_whatsapp (Story 1.10)
  tests/
    services/
      test_verification_code_service.py  # CRIAR
    test_verification_code_endpoints.py  # CRIAR

frontend/
  src/
    app/
      login/
        page.tsx                # MODIFICAR — redirecionar para /login/verify apos Firebase Auth
        verify/
          page.tsx              # CRIAR — pagina de verificacao de codigo
    components/
      login/
        verification-code-input.tsx  # CRIAR — componente de input 5 digitos
        network-background.tsx  # REFERENCIA — reutilizar na pagina verify
    lib/
      api-client.ts             # REFERENCIA — apiRequest()
      firebase.ts               # REFERENCIA — auth instance
```

### References

- [Source: _bmad-output/planning-artifacts/epics.md — Epic 1, Story 1.11]
- [Source: _bmad-output/planning-artifacts/architecture.md — Auth flow com 2FA, data model login_verification_codes, service boundaries]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-25.md — Story 1.11 details, decisoes tecnicas]
- [Source: _bmad-output/planning-artifacts/prd.md — FR88, FR89]
- [Source: _bmad-output/implementation-artifacts/1-10-migracao-activecampaign-para-sendgrid.md — SendGrid service patterns, dependency context]
- [Source: backend/app/api/v1/auth_router.py — Existing router structure, endpoint patterns]
- [Source: backend/app/services/auth_service.py — Adapter pattern, email sender contract]
- [Source: backend/app/core/security.py — verify_identity_token, UserContext]
- [Source: backend/app/core/config.py — Settings structure]
- [Source: backend/app/api/deps.py — get_authenticated_user dependency]
- [Source: backend/app/core/response.py — success_response wrapper]
- [Source: backend/app/core/exceptions.py — AppException]
- [Source: frontend/src/app/login/page.tsx — Existing login flow, design system patterns]
- [Source: frontend/src/lib/api-client.ts — apiRequest pattern]
- [Source: frontend/src/lib/firebase.ts — Firebase auth instance]

## Dev Agent Record

### Agent Model Used

(a ser preenchido pelo dev agent)

### Debug Log References

### Completion Notes List

### File List
