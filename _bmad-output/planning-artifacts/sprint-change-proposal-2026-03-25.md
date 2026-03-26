# Sprint Change Proposal - Seguranca, Sessao, Billing Gate e Migracao Email

**Data:** 2026-03-25
**Autor:** Alex (facilitado por agente PM — John)
**Status:** Aprovado
**Classificacao de Escopo:** MODERATE

---

## 1. Issue Summary

### Trigger
- Requisito do fundador: implementar camada de seguranca (device management + 2FA), sessao longa, gate de assinatura e migracao de email provider.
- Contexto: plataforma possui autenticacao Firebase Auth funcional mas sem controle de dispositivos, sem verificacao de login, e com ActiveCampaign como email provider (inadequado para emails transacionais).

### Core Problem
5 features novas necessarias antes do go-live:

1. **Limite de dispositivos (max 2):** Conta so permite 2 dispositivos autorizados simultaneamente. Dispositivos nao autorizados sao bloqueados. Email de aviso ao usuario quando novo dispositivo e registrado.
2. **Codigo de verificacao no login (2FA):** A cada login, sistema gera codigo de 5 digitos, envia por email (SendGrid). Fallback: envia por WhatsApp (SendGrid). Usuario so acessa apos digitar o codigo.
3. **Sessao longa:** Sessao permanece ativa pelo maximo tempo possivel (minimizar re-login). Firebase Auth refresh tokens com persistencia local.
4. **Gate de assinatura ativa:** Usuario sem assinatura ativa e redirecionado obrigatoriamente para pagina de renovacao. Nenhuma funcionalidade acessivel sem subscription ativa.
5. **Migracao ActiveCampaign → SendGrid:** 6 emails transacionais: boas-vindas (cadastro), reset de senha, confirmacao de pagamento, codigo de login, aviso de dispositivo novo, codigo via WhatsApp (fallback).

### Evidence
- Codigo existente: `activecampaign_service.py` com 2 metodos (welcome, reset). Adapter pattern em `auth_service.py`. Consumido por `stripe_service.py` e `password_reset_service.py`.
- Config: 6 settings de ActiveCampaign em `config.py` (linhas 21-28).
- Firebase Auth: autenticacao funcional com custom claims (role, subscription, subscription_expires_at). Sem controle de dispositivos. Sem 2FA proprio.
- Sessao: padrao Firebase Auth (ID token 1h + refresh automatico). Sem persistencia de sessao longa configurada.

---

## 2. Impact Analysis

### 2.1 Epic Impact

#### Epic 1: Fundacao, Autenticacao & Onboarding
Status: `afetada diretamente`

Impacto:
- **Story 1.3 (Auth Firebase e RBAC):** `AJUSTE` — adicionar gate de assinatura no middleware. Sessao longa (Firebase Auth persistence). Fluxo de login agora inclui etapa de verificacao de codigo.
- **Story 1.8 (Email Boas-Vindas):** `AJUSTE` — trigger muda de ActiveCampaign para SendGrid. Contrato do adapter se mantém.
- **Story 1.9 (Reset de Senha):** `AJUSTE` — `password_reset_service.py` muda de ActiveCampaign para SendGrid.
- **Novas Stories necessarias:**
  - **Story 1.10:** Migracao ActiveCampaign → SendGrid (service + 6 templates)
  - **Story 1.11:** Codigo de verificacao no login (2FA por email/WhatsApp)
  - **Story 1.12:** Device management (limite 2 dispositivos)
  - **Story 1.13:** Gate de assinatura ativa + pagina de renovacao
  - **Story 1.14:** Sessao longa (Firebase Auth persistence)

#### Epic 14: Checkout & Billing
Status: `afetada — ajuste menor`

- **Story 14.5 (Webhooks Stripe):** `AJUSTE` — apos payment_intent.succeeded, enviar email de confirmacao de pagamento via SendGrid (novo email transacional).
- Pagina de renovacao de assinatura pode reutilizar componentes do checkout.

#### Outros epicos
- Nenhum outro epic diretamente afetado. Device management e 2FA sao transparentes para educacao, gamificacao, agentes, etc.

### 2.2 Artifact Conflicts

#### PRD
Conflitos/adicoes necessarias:

| Secao | Mudanca |
|-------|---------|
| Onboarding & Autenticacao | Adicionar FRs: device limit, 2FA login, sessao longa, gate assinatura |
| Integration Requirements | Substituir ActiveCampaign por SendGrid. Adicionar WhatsApp via SendGrid |
| Security | Adicionar device management e 2FA |
| MVP Capabilities | Adicionar: seguranca com 2FA e device management |

**FRs novos propostos:**
- FR88: Login requer codigo de verificacao de 5 digitos enviado por email (SendGrid)
- FR89: Fallback de codigo de verificacao via WhatsApp (SendGrid API)
- FR90: Maximo 2 dispositivos autorizados por conta. Dispositivos excedentes sao bloqueados
- FR91: Email de aviso ao usuario quando novo dispositivo e registrado na conta
- FR92: Sessao permanece ativa pelo maximo tempo possivel (Firebase Auth persistence LOCAL)
- FR93: Usuario sem assinatura ativa e redirecionado para pagina de renovacao. Plataforma inacessivel sem subscription ativa
- FR94: Pagina de renovacao de assinatura exibe produto(s) disponivel(is) com CTA para checkout
- FR95: Emails transacionais via SendGrid: boas-vindas, reset senha, confirmacao pagamento, codigo login, aviso dispositivo

#### Architecture
Conflitos/adicoes necessarias:

| Area | Mudanca |
|------|---------|
| Technical Constraints | Adicionar SendGrid como dependencia. Remover ActiveCampaign |
| Data Model (Firestore) | Novas colecoes: `user_devices/{userId}/devices/{deviceId}`, `login_verification_codes/{codeId}` |
| Auth & Security | Fluxo de login expandido: email+senha → codigo 2FA → verificar device → sessao. Gate de subscription |
| Service Boundaries | `sendgrid_service` substitui `activecampaign_service`. Novo: `device_service`, `verification_code_service` |
| Infrastructure | Secret Manager: SENDGRID_API_KEY, SENDGRID_WHATSAPP_* |

#### UX Design
Adicoes necessarias:

| Area | Mudanca |
|------|---------|
| Login Flow | Nova tela apos email+senha: input de codigo 5 digitos. Link "Reenviar codigo". Timer de expiracao |
| Device Management | Tela em /profile: lista de dispositivos autorizados, opcao de revogar. Modal de aviso quando limite atingido |
| Subscription Gate | Tela fullscreen: "Sua assinatura expirou". CTA para renovacao. Sem acesso a nenhuma funcionalidade |
| Renovacao | Pagina similar ao checkout: produto + pagamento. Pode reutilizar checkout existente |

#### Epics
Adicoes:
- 5 novas stories no Epic 1 (1.10 a 1.14)
- FR Coverage Map: FR88-FR95 adicionados
- Ajuste Story 14.5 (email confirmacao pagamento)

### 2.3 Path Forward Evaluation

#### Option 1: Direct Adjustment
Viabilidade: `Sim`

- Descricao: Adicionar 5 stories ao Epic 1, ajustar Story 14.5, atualizar artefatos.
- Effort: `Medium-High` (5 stories novas, migracao de provider, 3 novos services backend, 3 novas telas frontend)
- Risk: `Low` (SendGrid bem documentado, Firebase Auth persistence nativo, device tracking via Firestore)

Vantagens:
- Cabe no Epic 1 existente (Auth & Onboarding)
- Adapter pattern ja existe — migracao de email e limpa
- Firebase Auth persistence e configuracao, nao desenvolvimento
- Device tracking e CRUD simples no Firestore

#### Option 2: Rollback
Viabilidade: `Nao` — nao ha nada a reverter.

#### Option 3: MVP Review
Viabilidade: `Nao` — sao features de seguranca necessarias para go-live.

#### Recommended Path
Selecionado: `Option 1 — Direct Adjustment`

Rationale: Features cabem como extensao natural do Epic 1. Infra de email ja tem adapter pattern pronto para swap. Complexidade distribuida em 5 stories independentes com sequenciamento claro.

---

## 3. Recommended Approach

### Decisoes Tecnicas

**1. SendGrid:**
- SendGrid API v3 (Python SDK `sendgrid`)
- Dynamic Templates para cada tipo de email (template ID no config)
- WhatsApp via SendGrid Messaging API (fallback para codigo de login)
- Settings: `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_WELCOME_TEMPLATE_ID`, `SENDGRID_RESET_TEMPLATE_ID`, `SENDGRID_PAYMENT_CONFIRMATION_TEMPLATE_ID`, `SENDGRID_LOGIN_CODE_TEMPLATE_ID`, `SENDGRID_DEVICE_ALERT_TEMPLATE_ID`, `SENDGRID_WHATSAPP_FROM`

**2. Codigo de verificacao (2FA):**
- Codigo de 5 digitos (numerico) gerado no backend
- Armazenado em `login_verification_codes/{codeId}` no Firestore com TTL de 10 minutos
- Enviado por email (primario) e WhatsApp (fallback, se usuario habilitar)
- Max 3 tentativas por codigo. Apos 3 erros, gera novo codigo
- Rate limit: max 5 codigos por hora por email

**3. Device Management:**
- Fingerprint do dispositivo: combinacao de User-Agent + IP + aceitar cookie de device_id (UUID persistente)
- Colecao `users/{userId}/devices/{deviceId}` com: deviceName, deviceFingerprint, lastSeenAt, createdAt, isAuthorized
- Ao logar em novo dispositivo (fingerprint desconhecido):
  - Se < 2 dispositivos: autoriza automaticamente + email de aviso
  - Se = 2 dispositivos: bloqueia login + exibe mensagem "Limite de dispositivos atingido. Remova um dispositivo em Perfil > Dispositivos"
- Usuario pode revogar dispositivos na tela de perfil

**4. Sessao longa:**
- Firebase Auth persistence: `browserLocalPersistence` (persiste entre abas e recarregamentos)
- Refresh token Firebase dura ~1 ano por padrao
- ID token auto-refresh a cada ~55 minutos (transparente)
- Resultado: usuario permanece logado enquanto nao fizer logout explicito ou nao ter token revogado

**5. Gate de assinatura:**
- Middleware Next.js verifica custom claim `subscription` no ID token
- Se `subscription !== "active"`: redirect para `/renovacao`
- Se `subscription_expires_at < now`: redirect para `/renovacao`
- Pagina `/renovacao`: fullscreen, sem sidebar/nav. Exibe produto + CTA para checkout
- Backend tambem valida em cada request (defense in depth)

### Sequencia de Implementacao

1. **Story 1.10** (SendGrid) — pre-requisito de tudo
2. **Story 1.14** (Sessao longa) — configuracao rapida
3. **Story 1.13** (Gate assinatura) — critico para billing
4. **Story 1.11** (2FA codigo) — depende do SendGrid
5. **Story 1.12** (Device management) — depende da estrutura de sessao

---

## 4. Detailed Change Proposals

### 4.1 Stories / Epics

#### Nova Story 1.10: Migracao ActiveCampaign → SendGrid

```md
### Story 1.10: Migracao Email Provider — ActiveCampaign para SendGrid

As a plataforma,
I want enviar emails transacionais via SendGrid,
So that tenhamos controle total sobre templates, deliverability e suporte a WhatsApp.

**Acceptance Criteria:**

**Given** o servico de email configurado
**When** um email transacional precisa ser enviado
**Then** `sendgrid_service.py` substitui `activecampaign_service.py`
**And** 6 templates dinamicos configurados no SendGrid Dashboard:
  - Boas-vindas (cadastro checkout)
  - Reset de senha (link seguro)
  - Confirmacao de pagamento (detalhes do pedido)
  - Codigo de login (5 digitos)
  - Aviso de novo dispositivo (nome/tipo do device)
  - Codigo de login via WhatsApp (fallback)
**And** adapter em `auth_service.py` atualizado: `SendGridEmailSender` substitui `ActiveCampaignEmailSender`
**And** `password_reset_service.py` atualizado para usar SendGrid
**And** `stripe_service.py` continua usando adapter (sem mudanca)
**And** `config.py` atualizado: settings ActiveCampaign removidos, settings SendGrid adicionados
**And** `activecampaign_service.py` removido do projeto
**And** todos os testes atualizados
**And** retry com backoff (3 tentativas) em caso de falha transiente
**And** fallback: falha no envio NAO bloqueia operacao principal (degradacao graciosa)
```

#### Nova Story 1.11: Codigo de Verificacao no Login (2FA)

```md
### Story 1.11: Codigo de Verificacao no Login (2FA Email + WhatsApp)

As a usuario,
I want receber um codigo de verificacao ao fazer login,
So that minha conta esteja protegida contra acesso nao autorizado.

**Acceptance Criteria:**

**Given** um usuario com credenciais validas (email + senha)
**When** o usuario faz login com sucesso no Firebase Auth
**Then** backend gera codigo numerico de 5 digitos
**And** codigo e armazenado em `login_verification_codes/{codeId}` com TTL 10 minutos
**And** codigo e enviado por email via SendGrid (template codigo de login)
**And** frontend exibe tela de input: "Digite o codigo enviado para seu email"
**And** campo aceita 5 digitos, auto-submit ao completar
**And** link "Reenviar codigo" (rate limit: max 5 por hora)
**And** link "Enviar por WhatsApp" (fallback via SendGrid WhatsApp API)
**And** apos 3 tentativas erradas, codigo e invalidado e novo codigo e gerado
**And** apos verificacao bem-sucedida, sessao e criada normalmente

**Given** codigo expirado (> 10 minutos)
**When** usuario tenta usar o codigo
**Then** mensagem "Codigo expirado" + botao para reenviar

**Given** usuario sem assinatura ativa
**When** usuario digita codigo correto
**Then** redirect para /renovacao (gate de assinatura — Story 1.13)
```

#### Nova Story 1.12: Device Management (Limite 2 Dispositivos)

```md
### Story 1.12: Device Management — Limite de 2 Dispositivos Autorizados

As a usuario,
I want que minha conta seja protegida contra uso em multiplos dispositivos,
So that somente eu tenha acesso a plataforma.

**Acceptance Criteria:**

**Given** um usuario fazendo login em um dispositivo
**When** o dispositivo e identificado (fingerprint: User-Agent + device_id cookie UUID)
**Then** backend verifica `users/{userId}/devices/`

**Given** dispositivo ja autorizado (fingerprint conhecido)
**When** login e feito
**Then** `lastSeenAt` e atualizado no documento do device
**And** login prossegue normalmente

**Given** dispositivo novo e usuario tem < 2 dispositivos autorizados
**When** login e feito
**Then** novo device e registrado em `users/{userId}/devices/{deviceId}`
**And** email de aviso enviado via SendGrid: "Novo dispositivo detectado na sua conta"
**And** login prossegue normalmente

**Given** dispositivo novo e usuario ja tem 2 dispositivos autorizados
**When** login e tentado
**Then** login e bloqueado
**And** mensagem exibida: "Limite de dispositivos atingido (2/2). Remova um dispositivo em Perfil > Dispositivos para continuar."
**And** link para pagina de gerenciamento de dispositivos

**Given** usuario na pagina de perfil > Dispositivos
**When** lista de dispositivos e exibida
**Then** cada device mostra: nome (ex: "Chrome - Windows"), ultimo acesso, data de registro
**And** botao "Revogar" por dispositivo
**And** ao revogar, device e removido da colecao
**And** usuario pode fazer login em novo dispositivo apos remocao
```

#### Nova Story 1.13: Gate de Assinatura Ativa + Pagina de Renovacao

```md
### Story 1.13: Gate de Assinatura Ativa e Pagina de Renovacao

As a plataforma,
I want que usuarios sem assinatura ativa nao acessem funcionalidades,
So that apenas assinantes tenham acesso ao produto.

**Acceptance Criteria:**

**Given** um usuario autenticado
**When** custom claim `subscription` != "active" OU `subscription_expires_at` < now
**Then** middleware Next.js redireciona para `/renovacao`
**And** nenhuma outra rota e acessivel (exceto /renovacao, /profile, /logout)
**And** backend retorna 403 em endpoints protegidos para usuarios sem assinatura ativa

**Given** usuario na pagina `/renovacao`
**When** a pagina carrega
**Then** layout fullscreen sem sidebar nem navegacao principal
**And** mensagem clara: "Sua assinatura expirou" ou "Renove para continuar acessando"
**And** exibe produto(s) disponivel(is) com preco e forma de pagamento
**And** CTA "Renovar Assinatura" redireciona para checkout (checkout.theopencapital.com.br/[product-slug])
**And** link "Sair" para logout

**Given** usuario renovou assinatura (pagamento confirmado)
**When** webhook Stripe atualiza custom claims para subscription=active
**Then** proximo acesso redireciona para dashboard normalmente
```

#### Nova Story 1.14: Sessao Longa (Firebase Auth Persistence)

```md
### Story 1.14: Sessao Longa — Firebase Auth Persistence

As a usuario,
I want permanecer logado na plataforma pelo maximo tempo possivel,
So that eu nao precise fazer login repetidamente.

**Acceptance Criteria:**

**Given** configuracao do Firebase Auth no frontend
**When** o usuario faz login
**Then** `setPersistence(browserLocalPersistence)` e configurado antes do signIn
**And** refresh token persiste no localStorage (dura ~1 ano)
**And** ID token e renovado automaticamente a cada ~55 minutos pelo SDK
**And** usuario permanece logado entre recarregamentos, abas e sessoes do browser
**And** logout explicito limpa tokens e redireciona para /login

**Given** token revogado pelo backend (ex: refund, acao admin)
**When** proximo refresh e tentado
**Then** Firebase retorna erro e usuario e deslogado automaticamente
**And** redirect para /login com mensagem "Sessao encerrada"
```

#### Ajuste Story 14.5: Webhooks Stripe

Section: `Acceptance Criteria`

ADD:
```md
**Given** webhook `payment_intent.succeeded` processado com sucesso
**When** order status e atualizado para "paid"
**Then** email de confirmacao de pagamento e enviado via SendGrid
**And** email inclui: nome do produto, valor pago, forma de pagamento, numero do pedido
```

Rationale: Novo email transacional (confirmacao de pagamento) adicionado ao fluxo de webhook.

### 4.2 PRD

#### PRD - New FRs
Section: `Functional Requirements`

ADD apos Checkout & Billing:
```md
### Seguranca e Sessao

- FR88: Login requer codigo de verificacao de 5 digitos enviado por email (SendGrid). Codigo expira em 10 minutos. Max 3 tentativas por codigo
- FR89: Fallback de codigo de verificacao via WhatsApp (SendGrid Messaging API). Ativavel pelo usuario
- FR90: Maximo 2 dispositivos autorizados por conta. Dispositivos excedentes sao bloqueados no login
- FR91: Email de aviso ao usuario quando novo dispositivo e registrado na conta
- FR92: Sessao permanece ativa pelo maximo tempo possivel (Firebase Auth persistence LOCAL com refresh token ~1 ano)
- FR93: Usuario sem assinatura ativa e redirecionado obrigatoriamente para pagina de renovacao. Plataforma inacessivel sem subscription ativa
- FR94: Pagina de renovacao de assinatura exibe produto(s) disponivel(is) com CTA para checkout proprio

### Emails Transacionais (SendGrid)

- FR95: Emails transacionais enviados via SendGrid com dynamic templates: boas-vindas, reset de senha, confirmacao de pagamento, codigo de login, aviso de dispositivo novo
```

#### PRD - Integration Requirements
Section: `Integration Requirements`

OLD:
```md
| ~~Hotmart~~ | ~~DEPRECATED — substituido por Stripe. Sprint Change Proposal 2026-03-24~~ |
```

ADD:
```md
| SendGrid | Emails transacionais via API v3. Dynamic Templates. WhatsApp Messaging API como fallback para codigo de login. Substitui ActiveCampaign |
```

REMOVE referencia a ActiveCampaign:
```md
| ~~ActiveCampaign~~ | ~~DEPRECATED — substituido por SendGrid. Sprint Change Proposal 2026-03-25~~ |
```

#### PRD - Security
Section: `Security`

ADD:
```md
- **2FA Login:** Codigo de verificacao de 5 digitos por email (SendGrid) + fallback WhatsApp. Obrigatorio em todo login
- **Device Management:** Max 2 dispositivos por conta. Fingerprinting via User-Agent + device_id cookie
- **Sessao:** Firebase Auth persistence LOCAL. Refresh token ~1 ano. Revogavel pelo backend
- **Subscription Gate:** Plataforma inacessivel sem assinatura ativa. Defense in depth (frontend middleware + backend validation)
```

#### PRD - MVP Capabilities
Section: `Capabilities do MVP`

ADD:
```md
17. **Seguranca avancada** — 2FA por email/WhatsApp no login, limite de 2 dispositivos por conta, sessao longa com persistencia local
18. **Billing gate** — acesso a plataforma condicionado a assinatura ativa, pagina de renovacao integrada ao checkout
```

### 4.3 Architecture

#### Architecture - Data Model
Section: `Modelo de dados — colecoes Firestore`

ADD:
```md
users/{userId}/devices/{deviceId}
  - deviceName, deviceFingerprint, userAgent
  - ipAddress, isAuthorized, lastSeenAt, createdAt

login_verification_codes/{codeId}
  - userId, email, code (5 digitos), method (email/whatsapp)
  - status (pending/verified/expired/exhausted)
  - attempts, maxAttempts (3)
  - createdAt, expiresAt (TTL 10min)
```

#### Architecture - Auth Flow
Section: `Fluxo de autenticacao`

ADD antes do fluxo atual:
```md
**Fluxo de login com 2FA e device check:**

1. Usuario informa email + senha no frontend
2. Firebase Auth valida credenciais
3. Backend verifica subscription (custom claims): se != active → redirect /renovacao
4. Backend identifica dispositivo (fingerprint)
5. Se device novo e < 2 autorizados: registra device + envia email aviso
6. Se device novo e = 2 autorizados: bloqueia login → "Limite de dispositivos"
7. Backend gera codigo 5 digitos, salva em Firestore (TTL 10min)
8. SendGrid envia codigo por email (+ WhatsApp se habilitado)
9. Frontend exibe tela de codigo
10. Usuario digita codigo → backend valida
11. Se valido: sessao criada com browserLocalPersistence
12. Se invalido (3x): codigo invalidado, novo codigo gerado
13. Sessao permanece ativa (refresh token ~1 ano)
```

#### Architecture - Service Boundaries
Section: `Service Boundaries`

ADD:
```md
- `sendgrid_service` -> Substitui ActiveCampaign. Unica camada que fala com SendGrid API (emails + WhatsApp)
- `verification_code_service` -> Gera, armazena e valida codigos de login (Firestore + SendGrid)
- `device_service` -> Gerencia dispositivos autorizados por usuario (Firestore CRUD + fingerprinting)
```

MODIFY:
```md
- `auth_service` -> Firebase Auth + device check + subscription gate + 2FA coordination
```

#### Architecture - Infrastructure
Section: `Secrets`

ADD:
```md
- SENDGRID_API_KEY, SENDGRID_FROM_EMAIL no Google Secret Manager
- Remover: ACTIVECAMPAIGN_API_URL, ACTIVECAMPAIGN_API_KEY e settings relacionados
```

### 4.4 UX Design

#### UX - Login Flow (novo)

ADD:
```md
### Fluxo de Login com Verificacao

**Tela 1: Login (existente)**
- Email + senha
- CTA "Entrar"
- Apos credenciais validas → transicao para tela de codigo

**Tela 2: Verificacao de Codigo (NOVA)**
- Titulo: "Verificacao de seguranca"
- Subtitulo: "Enviamos um codigo de 5 digitos para [email]"
- Input: 5 campos individuais (1 digito cada), auto-focus, auto-advance
- Timer: "Codigo expira em 9:45" (countdown visual)
- Link: "Reenviar codigo" (habilitado apos 60s)
- Link: "Enviar por WhatsApp" (fallback)
- Apos 3 erros: "Codigo invalidado. Novo codigo enviado para seu email."
- Apos validacao: redirect para dashboard (ou /renovacao se subscription inativa)

**Tela 3: Limite de Dispositivos (NOVA — modal/fullscreen)**
- Titulo: "Limite de dispositivos atingido"
- Subtitulo: "Sua conta ja esta conectada em 2 dispositivos"
- Lista dos 2 dispositivos: nome, ultimo acesso
- CTA: "Gerenciar dispositivos" → /profile#devices
- Info: "Remova um dispositivo para continuar"

**Tela 4: Renovacao de Assinatura (NOVA — /renovacao)**
- Layout fullscreen (sem sidebar, sem nav)
- Icone/ilustracao: cadeado ou calendario
- Titulo: "Sua assinatura expirou"
- Subtitulo: "Renove para continuar acessando a plataforma"
- Card de produto: imagem, nome, preco, forma de pagamento
- CTA verde: "Renovar Assinatura" → redirect checkout
- Link discreto: "Sair da conta"
```

#### UX - Profile > Dispositivos (novo)

ADD:
```md
### Gerenciamento de Dispositivos (/profile#devices)

- Secao dentro da pagina de perfil
- Titulo: "Dispositivos autorizados (X/2)"
- Lista de devices:
  - Icone (desktop/mobile baseado no User-Agent)
  - Nome: "Chrome - Windows" ou "Safari - iPhone"
  - Ultimo acesso: "Hoje, 14:30" ou "23 Mar 2026"
  - Badge "Este dispositivo" para o device atual
  - Botao "Revogar" (nao disponivel para device atual)
- Ao revogar: confirmacao modal → remove device → toast "Dispositivo removido"
```

### 4.5 Epics Document

#### Epics - FR Coverage Map

ADD:
```md
| FR88 | Epic 1 | 2FA codigo login por email |
| FR89 | Epic 1 | Fallback WhatsApp |
| FR90 | Epic 1 | Limite 2 dispositivos |
| FR91 | Epic 1 | Aviso novo dispositivo |
| FR92 | Epic 1 | Sessao longa |
| FR93 | Epic 1 | Gate assinatura ativa |
| FR94 | Epic 1 | Pagina renovacao |
| FR95 | Epic 1 | SendGrid 6 emails transacionais |
```

#### Epics - Epic 1 FRs

MODIFY:
```md
**FRs cobertos:** FR2, FR4, FR5, FR6, FR50, FR54, FR64, FR88, FR89, FR90, FR91, FR92, FR93, FR94, FR95
```

---

## 5. PRD MVP Impact and High-Level Action Plan

### MVP Impact
- `MVP permanece viavel`
- `Seguranca AUMENTA significativamente` — 2FA, device management, subscription gate
- `Email provider migrado` — ActiveCampaign → SendGrid (mais adequado para transacional)
- `UX de login muda` — etapa adicional de codigo (seguranca vs fricao aceitavel)

### High-Level Action Plan

1. Atualizar `PRD` — FRs 88-95, Integration Requirements, Security, MVP Capabilities
2. Atualizar `Architecture` — data model, auth flow, services, secrets
3. Atualizar `Epics` — 5 novas stories Epic 1, ajuste Story 14.5, FR Coverage Map
4. Atualizar `UX Design` — login flow, tela de codigo, limite dispositivos, renovacao, perfil devices
5. Atualizar `sprint-status.yaml` — stories 1.10 a 1.14
6. Implementar na sequencia: SendGrid → Sessao → Gate → 2FA → Devices

### Dependencies and Sequencing

```
Story 1.10 (SendGrid) ← pre-requisito de 1.11 e 1.12
Story 1.14 (Sessao longa) ← independente, rapida
Story 1.13 (Gate assinatura) ← independente, critica
Story 1.11 (2FA codigo) ← depende de 1.10 (SendGrid)
Story 1.12 (Device mgmt) ← depende de 1.10 (email aviso) e da sessao estar definida
Story 14.5 ajuste ← depende de 1.10 (SendGrid)
```

---

## 6. Agent Handoff Plan

### Scope Classification
- Classificacao: `Moderate`

### Handoffs

`Product Manager (John)`
- Atualizar PRD com FRs 88-95, Integration Requirements, Security, MVP Capabilities

`Architect (Winston)`
- Atualizar Architecture: data model, auth flow, service boundaries, secrets

`Scrum Master (Bob)`
- Atualizar Epics: 5 novas stories, FR Coverage Map, ajuste Story 14.5
- Atualizar sprint-status.yaml

`UX Designer (Sally)`
- Atualizar UX Design: login flow com 2FA, tela de codigo, device management, renovacao

`Development Team`
- Implementar stories 1.10 → 1.14, ajustar 14.5

---

## 7. Checklist Status

### Section 1 - Trigger and Context
- `[x] 1.1` Trigger identificado: requisito do fundador (seguranca + email + billing gate)
- `[x] 1.2` Problema central definido: 5 features novas
- `[x] 1.3` Evidencias coletadas: codigo existente analisado

### Section 2 - Epic Impact
- `[x] 2.1` Epic 1 avaliada: 5 novas stories
- `[x] 2.2` Epic 14 avaliada: ajuste Story 14.5
- `[x] 2.3` Outros epicos: sem impacto direto
- `[x] 2.4` Novas stories necessarias: 1.10, 1.11, 1.12, 1.13, 1.14
- `[x] 2.5` Sequenciamento definido

### Section 3 - Artifact Conflicts
- `[x] 3.1` PRD: FRs novos, Integration, Security
- `[x] 3.2` Architecture: data model, auth flow, services
- `[x] 3.3` UX: login flow, 4 novas telas
- `[x] 3.4` Artefatos secundarios: config.py, sprint-status

### Section 4 - Path Forward
- `[x] 4.1` Direct Adjustment: Viavel (selecionado)
- `[x] 4.2` Rollback: N/A
- `[x] 4.3` MVP Review: N/A
- `[x] 4.4` Caminho: Direct Adjustment
