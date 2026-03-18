# Story 13.1: Web App Manifest, Icones e Splash Screen

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a usuario,
I want instalar a plataforma no meu celular como um app,
so that eu tenha acesso rapido pela home screen com experiencia de app nativo.

## Acceptance Criteria

1. **Given** um usuario acessando a plataforma pelo browser mobile, **When** a pagina carrega, **Then** arquivo `manifest.json` (ou `manifest.webmanifest`) e servido com: `name` (nome completo), `short_name` (nome curto para home screen), `start_url`: `/dashboard`, `display`: `standalone`, `theme_color` e `background_color` alinhados com a identidade visual, `orientation`: `portrait`.
2. **And** icones configurados em multiplas resolucoes: 72x72, 96x96, 128x128, 144x144, 152x152, 192x192, 384x384, 512x512 (PNG).
3. **And** icone `maskable` incluido para Android (adaptive icon).
4. **And** splash screen e gerada automaticamente pelo browser a partir do manifest (icone + background_color + name).
5. **And** `<link rel="manifest">` presente no `<head>` de todas as paginas.
6. **And** meta tags Apple incluidas: `apple-mobile-web-app-capable`, `apple-mobile-web-app-status-bar-style`, `apple-touch-icon`.
7. **Given** um usuario no browser mobile (Chrome Android / Safari iOS), **When** o usuario seleciona "Adicionar a tela inicial", **Then** app e instalado com icone e nome corretos na home screen. **And** ao abrir, splash screen e exibida durante carregamento. **And** app abre em modo standalone (sem barra de endereco do browser).

## Tasks / Subtasks

- [x] Task 1: Gerar icones PWA em multiplas resolucoes (AC: 2, 3)
  - [x] Usar `open-capital-mark.png` como fonte para gerar icones via sharp
  - [x] Gerar PNGs nas resolucoes: 72x72, 96x96, 128x128, 144x144, 152x152, 192x192, 384x384, 512x512
  - [x] Gerar versao `maskable` (com safe area / 30% padding) para Android adaptive icons
  - [x] Gerar `apple-touch-icon.png` (180x180) para iOS
  - [x] Salvar em `frontend/public/icons/`

- [x] Task 2: Criar Web App Manifest (AC: 1, 2, 3, 4, 5)
  - [x] Criar `frontend/public/manifest.json` com todos os campos obrigatorios
  - [x] 9 icones: 8 resolucoes padrao + 1 maskable

- [x] Task 3: Adicionar manifest e meta tags ao layout (AC: 5, 6)
  - [x] `metadata.manifest`: "/manifest.json"
  - [x] `metadata.themeColor`: "#0A0A0A"
  - [x] `metadata.appleWebApp`: capable, black-translucent, title
  - [x] `metadata.icons.apple`: apontando para apple-touch-icon.png

- [x] Task 4: Verificar paginas publicas (AC: 5)
  - [x] Layout raiz envolve todas as rotas — manifest global (publicas e autenticadas)

- [x] Task 5: Testes (AC: 1, 5, 6)
  - [x] 5 testes em `pwa-manifest.test.ts`: campos obrigatorios, 8 resolucoes, maskable, arquivos existem, apple-touch-icon
  - [x] Padrao: vitest, sem @testing-library

## Dev Notes

### Estado atual: NENHUMA configuracao PWA existe

O projeto NAO tem nenhum arquivo PWA: sem manifest, sem service worker, sem icones PWA, sem meta tags Apple. Tudo precisa ser criado do zero.

### Abordagem: Next.js Metadata API (sem bibliotecas externas)

Next.js 16 suporta PWA manifest nativamente via Metadata API. NAO instalar `next-pwa`, `serwist` ou `workbox` nesta story — service worker e a Story 13.2.

A abordagem e:
1. Criar `manifest.json` estatico em `public/`
2. Referenciar via `metadata.manifest` no layout raiz
3. Meta tags Apple via `metadata.appleWebApp`
4. `themeColor` via `metadata.themeColor`

### Icones existentes

- `frontend/public/open-capital-mark.svg` — logo vetorial (fonte para gerar PNGs)
- `frontend/public/open-capital-mark.png` — logo em PNG (pode ser a fonte principal)
- `frontend/src/app/icon.svg` — favicon SVG (Next.js App Router convention)

### Identidade visual (cores)

- **Background (dark theme)**: `#0A0A0A` → usar como `background_color` e `theme_color`
- **Primary (signal green)**: `#1C7C54`
- **Foreground**: `#F5F5F0`

O app usa dark theme por padrao. O `theme_color` deve ser `#0A0A0A` para que a status bar do browser combine com o app.

### Layout atual (`src/app/layout.tsx`)

```typescript
export const metadata: Metadata = {
  title: "OpenCapital",
  description: "The infrastructure for the new financial intelligence.",
  icons: {
    icon: "/icon.svg",
    shortcut: "/icon.svg",
    apple: "/icon.svg",
  },
};
```

Adicionar `manifest`, `themeColor` e `appleWebApp` a este objeto. O `apple` icon deve mudar de SVG para PNG (Safari nao suporta SVG para apple-touch-icon).

### Geracao de icones

Opcoes para gerar os PNGs a partir do SVG/PNG fonte:
- **sharp** (ja pode estar disponivel via Next.js internals) — script Node.js
- **Ferramenta CLI**: `npx pwa-asset-generator` ou similar
- **Manual**: usar qualquer ferramenta de resize

Para o icone `maskable`, o conteudo deve ter padding de ~20% (safe area) para que o icone nao seja cortado quando Android aplica mascara circular/squircle.

### Restricoes do Next.js 16

- `metadata.manifest` aceita string (path relativo): `"/manifest.json"`
- `metadata.themeColor` aceita string ou array de objetos com media query
- `metadata.appleWebApp` aceita objeto: `{ capable: true, statusBarStyle: "black-translucent", title: "..." }`
- NAO usar `next/head` — deprecated no App Router

### Project Structure Notes

- `frontend/public/manifest.json` — NOVO arquivo de manifest
- `frontend/public/icons/` — NOVO diretorio com icones PWA em multiplas resolucoes
- `frontend/src/app/layout.tsx` — MODIFICAR metadata para incluir manifest e meta tags Apple
- `frontend/src/lib/pwa-manifest.test.ts` — NOVO teste de integridade do manifest

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 13 — Story 13.1 acceptance criteria]
- [Source: frontend/src/app/layout.tsx — metadata atual com icons]
- [Source: frontend/src/app/globals.css — theme colors: #0A0A0A background, #1C7C54 primary]
- [Source: frontend/public/open-capital-mark.png — logo fonte para icones]
- [Source: frontend/next.config.ts — config minima, sem PWA]
- [Ref: Next.js Metadata API — manifest, themeColor, appleWebApp]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Task 1: Gerados 10 icones PNG via sharp a partir de `open-capital-mark.png`: 8 resolucoes padrao (72-512), 1 maskable (512 com 30% padding), 1 apple-touch-icon (180). Background #0A0A0A.
- Task 2: Criado `manifest.json` com name, short_name, start_url=/dashboard, display=standalone, orientation=portrait, theme_color=#0A0A0A, 9 icones.
- Task 3: Layout atualizado com metadata.manifest, themeColor, appleWebApp (capable, black-translucent), apple icon apontando para PNG.
- Task 4: Layout raiz envolve todas as rotas — manifest e global.
- Task 5: 5 testes de integridade passando: campos obrigatorios, resolucoes, maskable, arquivos no disco, apple-touch-icon.
- Task 6: Hook `usePwaInstall` intercepta `beforeinstallprompt`, detecta standalone e iOS. Componente `PwaInstallButton` exibe botao no header (desktop e mobile). Em iOS, modal com instrucoes manuais (Compartilhar > Adicionar a Tela de Inicio). Botao desaparece apos instalacao ou em modo standalone.

### File List

- frontend/src/hooks/use-pwa-install.ts (new — PWA install hook)
- frontend/src/components/pwa-install-button.tsx (new — install button with iOS guide)
- frontend/src/components/app-header.tsx (modified — added PwaInstallButton)
- frontend/public/manifest.json (new)
- frontend/public/icons/icon-72x72.png (new)
- frontend/public/icons/icon-96x96.png (new)
- frontend/public/icons/icon-128x128.png (new)
- frontend/public/icons/icon-144x144.png (new)
- frontend/public/icons/icon-152x152.png (new)
- frontend/public/icons/icon-192x192.png (new)
- frontend/public/icons/icon-384x384.png (new)
- frontend/public/icons/icon-512x512.png (new)
- frontend/public/icons/icon-512x512-maskable.png (new)
- frontend/public/icons/apple-touch-icon.png (new)
- frontend/src/app/layout.tsx (modified — added manifest, themeColor, appleWebApp)
- frontend/src/lib/pwa-manifest.test.ts (new — 5 tests)
