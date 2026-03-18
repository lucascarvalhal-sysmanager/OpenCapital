# Story 13.2: Service Worker e Cache de App Shell

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a usuario,
I want que o app carregue rapidamente apos instalado,
so that a experiencia seja fluida como um app nativo.

## Acceptance Criteria

1. **Given** a plataforma acessada pela primeira vez, **When** a pagina carrega, **Then** service worker e registrado automaticamente. **And** assets estaticos do app shell sao cacheados: HTML base, CSS, JS bundles, fontes, icones. **And** estrategia de cache: cache-first para assets estaticos, network-first para API calls.
2. **Given** o usuario abre o app instalado, **When** o app inicia, **Then** app shell carrega instantaneamente a partir do cache. **And** conteudo dinamico (dashboard, noticias) e buscado da rede normalmente. **And** se offline, tela amigavel e exibida: "Sem conexao — verifique sua internet".
3. **Given** uma nova versao do app e deployada, **When** o usuario abre o app, **Then** service worker detecta atualizacao e atualiza cache em background. **And** na proxima abertura, nova versao e carregada.

## Tasks / Subtasks

- [x] Task 1: Criar Service Worker (AC: 1, 2, 3)
  - [x] Criar `frontend/public/sw.js` como arquivo JavaScript puro (sem build step)
  - [x] Implementar evento `install`: pre-cache de offline.html, manifest, icon.svg
  - [x] Implementar evento `activate`: limpar caches antigos (CACHE_NAME versionado)
  - [x] Implementar evento `fetch` com estrategias: cache-first (static), network-first (API, nav)
  - [x] Navegacao offline: fallback para `/offline.html`
  - [x] skipWaiting + clients.claim para ativacao imediata

- [x] Task 2: Criar pagina offline fallback (AC: 2)
  - [x] Criar `frontend/public/offline.html` com dark theme inline
  - [x] Mensagem "Sem conexao" + icone wifi-off SVG + botao "Tentar novamente"

- [x] Task 3: Registrar Service Worker no frontend (AC: 1)
  - [x] Criar `frontend/src/components/service-worker-register.tsx` (Client Component)
  - [x] Registro via `navigator.serviceWorker.register('/sw.js')` em useEffect
  - [x] Adicionado ao layout.tsx raiz

- [x] Task 4: Testes (AC: 1, 2)
  - [x] 4 testes: sw.js existe, contem estrategias de cache, offline.html existe, contem mensagem e retry
  - [x] Padrao: vitest

## Dev Notes

### Abordagem: Service Worker manual (sem bibliotecas externas)

NAO instalar `next-pwa`, `serwist`, `workbox` ou qualquer pacote externo. O service worker sera um arquivo JavaScript puro em `public/sw.js`, servido diretamente pelo Cloud Run. Isso e:
- Mais simples de manter e debugar
- Sem dependencia extra no build
- Compativel com deploy Cloud Run (que ja serve `public/` corretamente)
- Controle total sobre estrategias de cache

### Estrategias de cache

| Tipo de recurso | Estrategia | Razao |
|---|---|---|
| `/_next/static/*` (JS, CSS) | Cache-first | Assets com hash no nome, imutaveis |
| `/icons/*`, `/manifest.json` | Cache-first | Raramente mudam |
| Fontes (Google Fonts) | Cache-first | Estáveis |
| `/api/*` | Network-first | Dados dinamicos, sempre frescos |
| Navegacao (HTML) | Network-first + fallback | Conteudo dinamico, offline fallback |

### Versionamento e atualizacao

O service worker usa `CACHE_NAME` versionado (ex: `'opencapital-v1'`). No evento `activate`, caches antigos sao deletados. Quando uma nova versao do SW e deployada:
1. Browser detecta que `sw.js` mudou (byte comparison)
2. Novo SW e instalado em background
3. Na proxima navegacao, novo SW assume controle
4. Caches antigos sao limpos

### Pagina offline

Arquivo HTML estatico e puro (sem Next.js) para garantir que funciona mesmo sem JS bundles cacheados. Estilo inline para nao depender de CSS externo.

### Restricoes

- Service worker so funciona em HTTPS (ou localhost para dev)
- O escopo do SW e `/` (raiz) — cobre todas as rotas
- NAO cachear dados sensiveis (tokens, dados do usuario)
- NAO interceptar requests de autenticacao Firebase

### Integracao com Story 13.1

A Story 13.1 ja implementou:
- `manifest.json` com start_url, display standalone, icones
- `usePwaInstall` hook e `PwaInstallButton` no header
- Meta tags Apple no layout
- `themeColor` no viewport export

### Deploy Cloud Run

O Dockerfile ja copia `public/` para o container:
```dockerfile
COPY --from=builder /app/public ./public
```
Portanto, `sw.js` e `offline.html` serao servidos automaticamente sem configuracao adicional.

### Project Structure Notes

- `frontend/public/sw.js` — NOVO service worker
- `frontend/public/offline.html` — NOVA pagina offline fallback
- `frontend/src/components/service-worker-register.tsx` — NOVO componente de registro
- `frontend/src/app/layout.tsx` — MODIFICAR para incluir ServiceWorkerRegister
- `frontend/src/lib/pwa-sw.test.ts` — NOVO teste de integridade

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 13 — Story 13.2 acceptance criteria]
- [Source: _bmad-output/implementation-artifacts/13-1-web-app-manifest-icones-e-splash-screen.md — story anterior]
- [Source: frontend/src/app/layout.tsx — layout raiz onde registrar o SW]
- [Source: frontend/public/manifest.json — manifest PWA ja existente]
- [Source: .github/workflows/frontend-ci-cd.yml — deploy Cloud Run]
- [Source: frontend/Dockerfile — public/ copiado para container]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Task 1: Service worker em `public/sw.js` com 3 estrategias: cache-first (static assets), network-first (API), network-first com fallback offline (navegacao). Pre-cache de offline.html, manifest.json, icon.svg. skipWaiting + clients.claim.
- Task 2: Pagina `offline.html` com dark theme inline (#0A0A0A), icone wifi-off SVG, mensagem "Sem conexao", botao "Tentar novamente" (location.reload).
- Task 3: Componente `ServiceWorkerRegister` adicionado ao layout raiz. Registro silencioso (catch vazio para dev HTTP).
- Task 4: 4 testes de integridade passando.

### File List

- frontend/public/sw.js (new — service worker)
- frontend/public/offline.html (new — offline fallback page)
- frontend/src/components/service-worker-register.tsx (new — SW registration)
- frontend/src/app/layout.tsx (modified — added ServiceWorkerRegister)
- frontend/src/lib/pwa-sw.test.ts (new — 4 tests)
