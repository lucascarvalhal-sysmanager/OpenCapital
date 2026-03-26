# Story 1.12: Device Management — Limite de 2 Dispositivos Autorizados

Status: ready-for-dev

## Story

As a usuario,
I want que minha conta seja protegida contra uso em multiplos dispositivos,
So that somente eu tenha acesso a plataforma.

**FRs cobertos:** FR90 (Limite 2 dispositivos), FR91 (Email aviso novo dispositivo)

**Dependencias:**
- Story 1.10 (SendGrid) — `send_device_alert_email` ja implementado no `sendgrid_service.py`
- Story 1.11 (2FA) — o fluxo de device check acontece ANTES do 2FA no login flow (steps 5-7 da arquitetura)

## Acceptance Criteria

1. **AC1 — Device fingerprint identification:** Given um usuario fazendo login, When o request chega ao backend, Then o dispositivo e identificado por fingerprint composto de: `User-Agent` header + `device_id` cookie (UUID persistente gerado pelo frontend). O cookie `device_id` e criado no frontend se nao existir (UUID v4, persistente, `SameSite=Lax`, `Path=/`).

2. **AC2 — Known device (fingerprint match):** Given um dispositivo ja autorizado (fingerprint existente em `users/{userId}/devices/`), When login e feito, Then `lastSeenAt` e `ipAddress` sao atualizados no documento do device, And login prossegue normalmente para o proximo step (2FA — Story 1.11).

3. **AC3 — New device, under limit:** Given um dispositivo novo (fingerprint desconhecido) e usuario tem < 2 dispositivos autorizados, When login e feito, Then novo device e registrado em `users/{userId}/devices/{deviceId}` com `isAuthorized=true`, And email de aviso e enviado via `sendgrid_service.send_device_alert_email()` (degradacao graciosa — falha no email NAO bloqueia login), And login prossegue normalmente para o proximo step (2FA).

4. **AC4 — New device, at limit (blocked):** Given um dispositivo novo e usuario ja tem 2 dispositivos autorizados, When login e tentado, Then login e bloqueado com HTTP 403, And resposta inclui `code: "DEVICE_LIMIT_REACHED"` + lista dos 2 dispositivos atuais (nome, ultimo acesso), And mensagem: "Limite de dispositivos atingido (2/2). Remova um dispositivo em Perfil > Dispositivos para continuar."

5. **AC5 — Device list in profile:** Given usuario autenticado na pagina de perfil (`/profile`), When a secao "Dispositivos" e exibida, Then cada device mostra: nome (ex: "Chrome - Windows"), ultimo acesso formatado, data de registro, And badge "Este dispositivo" para o device atual (match por `device_id` cookie), And contador "Dispositivos autorizados (X/2)".

6. **AC6 — Device revocation:** Given usuario na secao de dispositivos do perfil, When clica "Revogar" em um dispositivo (que NAO seja o atual), Then confirmacao modal e exibida, And apos confirmacao o device e removido da colecao Firestore, And toast de sucesso: "Dispositivo removido", And lista e atualizada. O botao "Revogar" NAO aparece para o dispositivo atual.

7. **AC7 — Backend device list endpoint:** `GET /api/v1/users/me/devices` retorna lista de dispositivos do usuario autenticado. Resposta usa API response wrapper padrao.

8. **AC8 — Backend device revocation endpoint:** `DELETE /api/v1/users/me/devices/{deviceId}` revoga (remove) um dispositivo. Nao permite revogar o device atual (identificado pelo `device_id` cookie no request). Retorna 400 com `code: "CANNOT_REVOKE_CURRENT_DEVICE"` se tentar.

9. **AC9 — Backend device check endpoint:** `POST /api/v1/auth/verify-device` recebe `device_id` e `user_agent` no body. Retorna um dos 3 resultados: `{status: "known"}`, `{status: "registered", device: {...}}`, ou `{status: "blocked", devices: [...]}`.

10. **AC10 — Frontend device limit modal:** When backend retorna `DEVICE_LIMIT_REACHED` no login flow, Then frontend exibe modal/tela fullscreen: titulo "Limite de dispositivos atingido", subtitulo "Sua conta ja esta conectada em 2 dispositivos", lista dos 2 devices, CTA "Gerenciar dispositivos" (link para /profile#devices).

11. **AC11 — All tests pass:** Testes unitarios para `device_service.py` cobrem: fingerprint matching, registration under limit, blocking at limit, revocation, cannot revoke current device. Testes de endpoint para device check, list, revocation. Zero regressao em testes existentes.

## Tasks / Subtasks

- [ ] Task 1: Criar `device_service.py` (AC: 1, 2, 3, 4)
  - [ ] 1.1: Criar `backend/app/services/device_service.py` com classe `DeviceService`
  - [ ] 1.2: Implementar `generate_fingerprint(user_agent: str, device_id: str) -> str` — hash SHA-256 de `user_agent + device_id`
  - [ ] 1.3: Implementar `parse_device_name(user_agent: str) -> str` — extrair browser + OS do User-Agent (ex: "Chrome - Windows", "Safari - iPhone"). Usar `user-agents` lib ou regex simples
  - [ ] 1.4: Implementar `check_device(user_id: str, device_id: str, user_agent: str, ip_address: str) -> DeviceCheckResult` — logica principal:
    - Query `users/{user_id}/devices` where `deviceFingerprint == fingerprint`
    - Se match: atualizar `lastSeenAt` e `ipAddress` → retornar `DeviceCheckResult(status="known", device=...)`
    - Se nao match: contar devices com `isAuthorized == True`
      - Se < 2: registrar novo device → enviar email aviso → retornar `DeviceCheckResult(status="registered", device=...)`
      - Se >= 2: retornar `DeviceCheckResult(status="blocked", devices=[...])`
  - [ ] 1.5: Implementar `list_devices(user_id: str) -> list[DeviceInfo]` — query todos devices do usuario, ordenados por `lastSeenAt` desc
  - [ ] 1.6: Implementar `revoke_device(user_id: str, device_id: str, current_device_fingerprint: str) -> None` — verificar que nao e o device atual, deletar documento
  - [ ] 1.7: Definir dataclasses: `DeviceCheckResult`, `DeviceInfo`
  - [ ] 1.8: Injetar `SendGridService` para envio de email de aviso (degradacao graciosa — try/except com log)
  - [ ] 1.9: Escrever testes unitarios para `DeviceService` — `backend/tests/services/test_device_service.py`

- [ ] Task 2: Criar schemas Pydantic para device endpoints (AC: 7, 8, 9)
  - [ ] 2.1: Criar `backend/app/schemas/device.py` com:
    - `DeviceCheckRequest(device_id: str, user_agent: str)`
    - `DeviceCheckResponse(status: str, device: DeviceOut | None, devices: list[DeviceOut] | None, message: str | None)`
    - `DeviceOut(device_id: str, device_name: str, last_seen_at: str, created_at: str, is_current: bool)`
    - `DeviceListResponse(devices: list[DeviceOut], total: int, max_allowed: int)`

- [ ] Task 3: Adicionar endpoints no `auth_router.py` e `users_router.py` (AC: 7, 8, 9)
  - [ ] 3.1: Em `auth_router.py`, adicionar `POST /api/v1/auth/verify-device` — recebe `DeviceCheckRequest`, chama `device_service.check_device()`, retorna resultado com `success_response` ou `AppException` para blocked
  - [ ] 3.2: Em `users_router.py`, adicionar `GET /api/v1/users/me/devices` — chama `device_service.list_devices()`, marca device atual via fingerprint do request
  - [ ] 3.3: Em `users_router.py`, adicionar `DELETE /api/v1/users/me/devices/{device_id}` — chama `device_service.revoke_device()`, valida que nao e device atual
  - [ ] 3.4: Os 3 endpoints extraem `device_id` do cookie e `User-Agent` do header para identificar device atual
  - [ ] 3.5: Escrever testes de endpoint — `backend/tests/api/test_device_endpoints.py`

- [ ] Task 4: Frontend — cookie device_id e utility (AC: 1)
  - [ ] 4.1: Criar utility `frontend/src/lib/device.ts` com:
    - `getOrCreateDeviceId(): string` — le cookie `device_id`, se nao existir gera UUID v4 e seta cookie persistente
    - `getDeviceId(): string | null` — le cookie sem criar
  - [ ] 4.2: No login flow (`frontend/src/app/login/page.tsx`), chamar `getOrCreateDeviceId()` ao montar o componente (useEffect)
  - [ ] 4.3: Garantir que `apiRequest` em `frontend/src/lib/api-client.ts` envia cookie `device_id` nos requests (cookies sao enviados automaticamente se same-origin, verificar configuracao de fetch/cors)

- [ ] Task 5: Frontend — integrar device check no login flow (AC: 2, 3, 4, 10)
  - [ ] 5.1: Apos Firebase Auth bem-sucedido em `login/page.tsx`, ANTES de verificar onboarding, chamar `POST /api/v1/auth/verify-device` com `device_id` e `navigator.userAgent`
  - [ ] 5.2: Se resposta `status: "known"` ou `status: "registered"` → continuar login flow normalmente
  - [ ] 5.3: Se resposta `status: "blocked"` → exibir DeviceLimitModal em vez de prosseguir
  - [ ] 5.4: Criar componente `frontend/src/components/login/device-limit-modal.tsx`:
    - Titulo: "Limite de dispositivos atingido"
    - Subtitulo: "Sua conta ja esta conectada em 2 dispositivos"
    - Lista dos 2 devices (nome, ultimo acesso) — dados vem da resposta blocked
    - CTA: "Gerenciar dispositivos" → navegar para `/profile#devices`
    - Info: "Remova um dispositivo para continuar"
    - Icone de alerta
  - [ ] 5.5: Tratar erro de rede no verify-device graciosamente (nao bloquear login se backend falhar — log warning)

- [ ] Task 6: Frontend — secao de dispositivos no perfil (AC: 5, 6)
  - [ ] 6.1: Criar componente `frontend/src/components/profile/device-list-section.tsx`:
    - Titulo: "Dispositivos autorizados (X/2)"
    - Icone: `Monitor` ou `Smartphone` do lucide-react baseado no user-agent parse
    - Para cada device: nome, ultimo acesso formatado ("Hoje, 14:30" ou "23 Mar 2026"), data de registro
    - Badge "Este dispositivo" para o device atual (match por `is_current` do backend)
    - Botao "Revogar" (nao disponivel para device atual)
    - Ao clicar "Revogar": dialog de confirmacao → chama `DELETE /api/v1/users/me/devices/{deviceId}` → toast sucesso → refetch lista
  - [ ] 6.2: Criar hook `frontend/src/hooks/use-devices.ts` — fetch `GET /api/v1/users/me/devices` via `apiRequest`, retorna `{devices, isLoading, error, reload}`
  - [ ] 6.3: Integrar `DeviceListSection` na pagina `/profile` — adicionar entre a secao "Conta" e a secao "Privacidade e Dados"
  - [ ] 6.4: Scroll automatico para `#devices` se URL contem hash `#devices`

- [ ] Task 7: Validacao final e regressao (AC: 11)
  - [ ] 7.1: Rodar `ruff check` — zero erros
  - [ ] 7.2: Rodar `pytest` completo — zero falhas, zero regressao
  - [ ] 7.3: Verificar que login flow existente continua funcionando sem device check (graceful degradation se endpoint falhar)
  - [ ] 7.4: Verificar que perfil carrega normalmente mesmo se devices endpoint falhar (secao mostra erro local, nao quebra pagina)

## Dev Notes

### Contexto Critico — Estado Atual do Codigo

**Nao existe NENHUM codigo de device management no projeto hoje.** Esta story cria tudo do zero.

**Arquivos que serao CRIADOS:**
- `backend/app/services/device_service.py` — novo service, core desta story
- `backend/app/schemas/device.py` — schemas Pydantic para requests/responses
- `backend/tests/services/test_device_service.py` — testes unitarios do service
- `backend/tests/api/test_device_endpoints.py` — testes de endpoint
- `frontend/src/lib/device.ts` — utility para device_id cookie
- `frontend/src/components/login/device-limit-modal.tsx` — modal de limite
- `frontend/src/components/profile/device-list-section.tsx` — secao de devices no perfil
- `frontend/src/hooks/use-devices.ts` — hook para fetch de devices

**Arquivos que serao MODIFICADOS:**
- `backend/app/api/v1/auth_router.py` — adicionar endpoint `POST /api/v1/auth/verify-device`
- `backend/app/api/v1/users_router.py` — adicionar endpoints `GET /me/devices` e `DELETE /me/devices/{device_id}`
- `frontend/src/app/login/page.tsx` — integrar device check apos Firebase Auth, antes de onboarding check
- `frontend/src/app/(auth)/profile/page.tsx` — adicionar `DeviceListSection` na pagina

### Firestore Data Model

**Colecao:** `users/{userId}/devices/{deviceId}`

```
{
  deviceName: string,          // ex: "Chrome - Windows", "Safari - iPhone"
  deviceFingerprint: string,   // SHA-256(user_agent + device_id)
  userAgent: string,           // User-Agent header completo
  ipAddress: string,           // IP do request
  isAuthorized: bool,          // sempre true (devices revogados sao deletados)
  lastSeenAt: timestamp,       // atualizado a cada login
  createdAt: timestamp         // data do primeiro registro
}
```

**Regras Firestore (verificar em `firestore.rules`):**
- `users/{userId}/devices`: backend (Admin SDK) escreve (registro/revogacao); usuario le seus proprios devices

**Nota:** O `deviceId` do documento Firestore pode ser o `device_id` cookie UUID diretamente (simplifica lookup), mas o fingerprint e o campo de matching (permite que o mesmo device com cookie resetado nao conte como novo se User-Agent e identico — decisao de design, pode usar device_id direto se preferir simplicidade).

**Decisao recomendada:** Usar `device_id` cookie UUID como document ID diretamente. O fingerprint serve como campo de matching para o `check_device`. Se o cookie for perdido mas o User-Agent e identico, o device NAO sera reconhecido (novo device). Isso e aceitavel — a alternativa (matching apenas por User-Agent) e insegura.

### Fluxo de Login — Onde o Device Check Se Encaixa

Referencia: Architecture auth flow, steps 5-7.

```
1. Usuario informa email + senha no frontend
2. Firebase Auth valida credenciais → idToken
3. Frontend envia POST /api/v1/auth/verify-device com {device_id, user_agent}
   (Authorization: Bearer {idToken})
4. Backend identifica dispositivo (fingerprint)
5. Backend verifica devices em users/{userId}/devices/:
   - Se device conhecido → atualiza lastSeenAt → retorna {status: "known"}
   - Se device novo e < 2 → registra device + email aviso → retorna {status: "registered"}
   - Se device novo e = 2 → retorna {status: "blocked", devices: [...]}
6. Frontend: se blocked → exibe DeviceLimitModal → FIM
7. Frontend: se known/registered → continua para 2FA (Story 1.11) ou onboarding check
```

**IMPORTANTE:** Na sequencia de implementacao, se Story 1.11 (2FA) ainda nao estiver implementada, o login flow apos device check vai direto para o onboarding check / redirect para dashboard. Quando 1.11 for implementada, o 2FA se insere entre o device check e o onboarding check.

### Integracao com Login Flow Existente (`login/page.tsx`)

O login flow atual (linhas 92-141 de `login/page.tsx`) faz:
1. `signInWithEmailAndPassword(auth, email, password)` → credential
2. `credential.user.getIdToken()` → idToken
3. `credential.user.getIdTokenResult()` → claims (role, must_change_password)
4. Set cookies (auth_token, user_role, must_change_password)
5. Check must_change_password → redirect /onboarding/password
6. Check onboarding status (terms, assessment) → redirects
7. `router.replace(getHomePathByRole(role))`

**O device check deve ser inserido ENTRE o passo 4 (set cookies) e o passo 5 (must_change_password check).** O idToken ja esta disponivel para o header Authorization. O `device_id` cookie ja foi criado no useEffect do mount.

```typescript
// Apos set cookies (passo 4), ANTES de must_change_password check:
const deviceId = getOrCreateDeviceId();
const deviceCheck = await verifyDevice(idToken, deviceId, navigator.userAgent);
if (deviceCheck.status === "blocked") {
  setDeviceLimitData(deviceCheck.devices);
  setShowDeviceLimit(true);
  setIsSubmitting(false);
  return; // NAO prosseguir com login
}
// continua com must_change_password check...
```

**Nota sobre must_change_password:** Se o usuario precisa trocar a senha, ele ainda nao deveria ser bloqueado por device — pois ele precisa acessar a tela de troca. Decisao: device check APOS must_change_password check. Ou seja, se `must_change_password === true`, redirect para `/onboarding/password` SEM device check. O device check acontece apenas no login "normal". Alternativa: fazer device check antes de tudo — usuario com device bloqueado nao consegue nem trocar senha. Ambos sao validos. **Recomendacao: device check ANTES de must_change_password** — seguranca tem prioridade. Se bloqueado, usuario precisa revogar device via outro dispositivo.

### Fingerprint Strategy

```python
import hashlib

def generate_fingerprint(user_agent: str, device_id: str) -> str:
    """Generate device fingerprint from User-Agent and device_id cookie."""
    raw = f"{user_agent}|{device_id}"
    return hashlib.sha256(raw.encode()).hexdigest()
```

**Por que User-Agent + device_id cookie:**
- `device_id` cookie: UUID persistente, unico por browser/device. Garante que mesmo browsers identicos em maquinas diferentes sejam diferenciados.
- `User-Agent`: diferencia browsers no mesmo dispositivo (Chrome vs Firefox). Tambem ajuda se o cookie for deletado e recriado — o fingerprint muda, device e considerado novo.
- IP Address NAO faz parte do fingerprint — IPs mudam frequentemente (mobile, VPN).

### Parse de Device Name do User-Agent

Nao precisa de lib pesada. Regex simples para extrair browser + OS:

```python
import re

def parse_device_name(user_agent: str) -> str:
    """Extract browser and OS from User-Agent string."""
    # Browser detection
    browser = "Navegador desconhecido"
    if "Chrome" in user_agent and "Edg" not in user_agent:
        browser = "Chrome"
    elif "Firefox" in user_agent:
        browser = "Firefox"
    elif "Safari" in user_agent and "Chrome" not in user_agent:
        browser = "Safari"
    elif "Edg" in user_agent:
        browser = "Edge"

    # OS detection
    os_name = "OS desconhecido"
    if "Windows" in user_agent:
        os_name = "Windows"
    elif "Macintosh" in user_agent or "Mac OS" in user_agent:
        os_name = "Mac"
    elif "iPhone" in user_agent:
        os_name = "iPhone"
    elif "iPad" in user_agent:
        os_name = "iPad"
    elif "Android" in user_agent:
        os_name = "Android"
    elif "Linux" in user_agent:
        os_name = "Linux"

    return f"{browser} - {os_name}"
```

### SendGrid Integration (Email de Aviso)

O metodo `send_device_alert_email(email, device_name, user_name)` ja existe no `sendgrid_service.py` (criado na Story 1.10, Task 1.8). Basta injetar o service e chamar:

```python
try:
    self._sendgrid_service.send_device_alert_email(
        email=user_email,
        device_name=device_name,
        user_name=user_name,
    )
except Exception:
    logger.warning("Failed to send device alert email", user_id=user_id)
    # Degradacao graciosa — nao bloqueia login
```

### Padroes de Codigo a Seguir

**Naming (Python):**
- Funcoes/variaveis: `snake_case`
- Classes: `PascalCase` (ex: `DeviceService`, `DeviceCheckResult`)
- Constantes: `UPPER_SNAKE_CASE` (ex: `MAX_AUTHORIZED_DEVICES = 2`)
- Arquivos: `snake_case` (ex: `device_service.py`)

**Service Pattern (seguir padrao existente em auth_service.py, stripe_service.py):**
- Classe com `__init__(self, settings=None)` recebendo config opcional
- Firestore access via `firebase_admin.firestore.client()`
- Metodos publicos por operacao (check, list, revoke)
- Logging via `structlog`

**Router Pattern (seguir padrao de users_router.py e auth_router.py):**
- `router = APIRouter(prefix="/api/v1/...", tags=[...])`
- Dependency injection: `Depends(get_current_user)` ou `Depends(get_authenticated_user)`
- `request_id` extraido de `request.state`
- Retorno via `success_response(data, request_id=request_id)`
- Erros via `raise AppException(code="...", detail="...", status_code=...)`

**Schema Pattern (seguir padrao de schemas existentes):**
- Pydantic BaseModel com Field validators quando necessario
- Schemas separados para request e response
- Usar `from __future__ import annotations` no topo

**Test Pattern (seguir padrao de tests existentes):**
- pytest + httpx (async test client)
- Mockar Firestore — nenhuma chamada real ao Firebase
- Mockar SendGrid — nenhuma chamada real a API
- Fixtures em `conftest.py`: firebase mock, client, auth
- Testar: happy path, edge cases, error scenarios

**API Response Wrapper (obrigatorio):**
```python
# Sucesso
{"data": {...}, "meta": {"timestamp": "...", "request_id": "..."}}

# Erro (via AppException handler)
{"error": {"code": "DEVICE_LIMIT_REACHED", "detail": "..."}, "meta": {"timestamp": "...", "request_id": "..."}}
```

**Frontend Pattern (seguir padrao de profile/page.tsx):**
- `"use client"` directive
- shadcn/ui components: Card, CardHeader, CardTitle, CardContent, Button, Badge
- Lucide icons: Monitor, Smartphone, Trash2, Shield, AlertTriangle
- `apiRequest` de `@/lib/api-client` para fetch
- Custom hooks pattern: `use-devices.ts` similar a `use-profile.ts`
- Toast via shadcn (verificar se ja existe, senao usar state local)
- Animacoes: `animate-capital-reveal` com `animationDelay`

### Cookie device_id — Frontend Implementation

```typescript
// frontend/src/lib/device.ts
import { v4 as uuidv4 } from "uuid";

const DEVICE_ID_COOKIE = "device_id";

export function getOrCreateDeviceId(): string {
  const existing = getCookie(DEVICE_ID_COOKIE);
  if (existing) return existing;

  const newId = uuidv4();
  // Cookie persistente — expira em 10 anos
  document.cookie = `${DEVICE_ID_COOKIE}=${newId}; Path=/; SameSite=Lax; Max-Age=${10 * 365 * 24 * 60 * 60}`;
  return newId;
}

export function getDeviceId(): string | null {
  return getCookie(DEVICE_ID_COOKIE);
}

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const cookies = document.cookie ? document.cookie.split("; ") : [];
  for (const entry of cookies) {
    const [key, ...rest] = entry.split("=");
    if (key === name) return decodeURIComponent(rest.join("="));
  }
  return null;
}
```

**Nota:** Verificar se `uuid` ja e dependencia do frontend. Se nao, usar `crypto.randomUUID()` (nativo nos browsers modernos) como alternativa sem dependencia extra.

### Endpoints Summary

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/v1/auth/verify-device` | Bearer token | Device check no login (known/registered/blocked) |
| GET | `/api/v1/users/me/devices` | Bearer token | Lista dispositivos do usuario |
| DELETE | `/api/v1/users/me/devices/{device_id}` | Bearer token | Revoga (remove) dispositivo |

### Firestore Queries

**check_device — buscar por fingerprint:**
```python
devices_ref = db.collection("users").document(user_id).collection("devices")
query = devices_ref.where("deviceFingerprint", "==", fingerprint).limit(1)
docs = query.get()
```

**check_device — contar autorizados:**
```python
query = devices_ref.where("isAuthorized", "==", True)
docs = query.get()
authorized_count = len(docs)
```

**list_devices:**
```python
devices_ref = db.collection("users").document(user_id).collection("devices")
docs = devices_ref.order_by("lastSeenAt", direction=firestore.Query.DESCENDING).get()
```

**register_device:**
```python
device_doc = devices_ref.document()  # auto-generate ID
device_doc.set({
    "deviceName": device_name,
    "deviceFingerprint": fingerprint,
    "userAgent": user_agent,
    "ipAddress": ip_address,
    "isAuthorized": True,
    "lastSeenAt": firestore.SERVER_TIMESTAMP,
    "createdAt": firestore.SERVER_TIMESTAMP,
})
```

**revoke_device:**
```python
device_ref = devices_ref.document(device_id)
device_doc = device_ref.get()
if not device_doc.exists:
    raise AppException(code="DEVICE_NOT_FOUND", detail="Dispositivo nao encontrado", status_code=404)
device_ref.delete()
```

### IP Address Extraction

O IP do request pode ser extraido do header `X-Forwarded-For` (Cloud Run seta automaticamente) ou `request.client.host`:

```python
def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"
```

### Dependencias Entre Stories

```
Story 1.10 (SendGrid) → provê send_device_alert_email (JA IMPLEMENTADO)
Story 1.11 (2FA) → Story 1.12 NAO depende de 1.11 para funcionar
  - O device check e independente do 2FA
  - Na sequencia de login: device check → 2FA → onboarding check
  - Se 1.11 nao estiver implementada, login flow: device check → onboarding check
Story 1.12 (esta) → NAO e pre-requisito de nenhuma outra story
```

### Edge Cases a Considerar

1. **Cookie device_id deletado pelo usuario:** Novo UUID e gerado → device e considerado novo → pode bloquear se limite atingido. Comportamento correto — se usuario deletou cookies, device nao e mais "reconhecido".
2. **Mesmo browser, multiple profiles:** Cada browser profile tem cookies separados → devices diferentes. Comportamento correto.
3. **User-Agent spoofing:** Se alguem clona User-Agent + device_id cookie → fingerprint identico → reconhecido como mesmo device. Risco aceito — mitigado pelo 2FA (Story 1.11).
4. **Race condition no registro:** Dois requests simultaneos de devices novos podem ambos contar < 2 e registrar → usuario fica com 3 devices. Mitigacao: usar Firestore transaction no `check_device` para atomicidade.
5. **Firebase Auth de outros dominios (checkout):** O checkout roda em dominio separado (`checkout.theopencapital.com.br`). Cookies nao sao compartilhados. Device check so se aplica ao app principal — NAO ao checkout.

### Sobre Firestore Transactions (Race Condition)

Para evitar race condition no registro de device novo, usar Firestore transaction:

```python
@firestore.transactional
def _check_and_register_device(transaction, devices_ref, fingerprint, device_data):
    # Read authorized count inside transaction
    docs = devices_ref.where("isAuthorized", "==", True).get(transaction=transaction)
    authorized = [d for d in docs]

    # Check for existing fingerprint
    for doc in authorized:
        if doc.to_dict().get("deviceFingerprint") == fingerprint:
            # Known device — update lastSeenAt
            transaction.update(doc.reference, {"lastSeenAt": firestore.SERVER_TIMESTAMP, "ipAddress": device_data["ipAddress"]})
            return DeviceCheckResult(status="known", device=doc)

    # New device
    if len(authorized) >= MAX_AUTHORIZED_DEVICES:
        return DeviceCheckResult(status="blocked", devices=authorized)

    # Register
    new_ref = devices_ref.document()
    transaction.set(new_ref, device_data)
    return DeviceCheckResult(status="registered", device=new_ref)
```

**Nota:** Firestore transactions tem limite de 500 writes e 60s timeout — nenhum problema para este caso (1-2 docs).

### Project Structure Notes

```
backend/
  app/
    api/
      v1/
        auth_router.py          # MODIFICAR — adicionar verify-device
        users_router.py         # MODIFICAR — adicionar devices endpoints
    core/
      config.py                 # sem mudanca (SendGrid settings ja existem via Story 1.10)
      exceptions.py             # sem mudanca (AppException ja existe)
      response.py               # sem mudanca (success_response ja existe)
    schemas/
      device.py                 # CRIAR — schemas Pydantic
    services/
      device_service.py         # CRIAR — device management service
      sendgrid_service.py       # sem mudanca (send_device_alert_email ja existe via Story 1.10)
  tests/
    services/
      test_device_service.py    # CRIAR
    api/
      test_device_endpoints.py  # CRIAR

frontend/
  src/
    app/
      login/
        page.tsx                # MODIFICAR — integrar device check
      (auth)/
        profile/
          page.tsx              # MODIFICAR — adicionar DeviceListSection
    components/
      login/
        device-limit-modal.tsx  # CRIAR
      profile/
        device-list-section.tsx # CRIAR
    hooks/
      use-devices.ts            # CRIAR
    lib/
      device.ts                 # CRIAR — device_id cookie utility
      api-client.ts             # sem mudanca (cookies enviados automaticamente)
```

### References

- [Source: _bmad-output/planning-artifacts/epics.md — Epic 1, Story 1.12, FR90, FR91]
- [Source: _bmad-output/planning-artifacts/architecture.md — users/{userId}/devices schema, auth flow steps 5-7, device_service boundary, FR88-FR92 mapping]
- [Source: _bmad-output/planning-artifacts/sprint-change-proposal-2026-03-25.md — Device Management decisoes tecnicas, sequenciamento]
- [Source: _bmad-output/planning-artifacts/prd.md — FR90, FR91, Security section]
- [Source: _bmad-output/implementation-artifacts/1-10-migracao-activecampaign-para-sendgrid.md — send_device_alert_email (Task 1.8), patterns, dependency chain]
- [Source: backend/app/services/auth_service.py — adapter pattern, service structure]
- [Source: backend/app/api/v1/auth_router.py — router pattern, endpoint structure]
- [Source: backend/app/api/v1/users_router.py — users router pattern, dependency injection]
- [Source: backend/app/api/deps.py — get_current_user, get_authenticated_user, require_role]
- [Source: backend/app/core/config.py — settings structure (no changes needed)]
- [Source: backend/app/core/response.py — success_response, error_response wrappers]
- [Source: backend/app/core/exceptions.py — AppException class]
- [Source: frontend/src/app/login/page.tsx — login flow, Firebase Auth, onboarding check]
- [Source: frontend/src/app/(auth)/profile/page.tsx — profile page structure, Card pattern, PrivacySection]
- [Source: frontend/src/lib/api-client.ts — apiRequest utility, cookie reading]

## Dev Agent Record

### Agent Model Used

(a ser preenchido pelo dev agent)

### Debug Log References

### Completion Notes List

### File List
