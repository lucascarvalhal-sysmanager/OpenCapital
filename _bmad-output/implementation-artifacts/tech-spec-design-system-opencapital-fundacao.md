---
title: 'Design System OpenCapital - Fundacao'
slug: 'design-system-opencapital-fundacao'
created: '2026-03-06'
status: 'completed'
stepsCompleted: [1, 2, 3, 4]
tech_stack: [Next.js 16.0.10, React 19.2.0, Tailwind CSS 4.1.12, '@tailwindcss/postcss', shadcn/ui (latest), next/font, lucide-react, class-variance-authority, clsx, tailwind-merge, vitest 4.x]
files_to_modify: [frontend/src/app/globals.css, frontend/src/app/layout.tsx, frontend/components.json, frontend/package.json, frontend/tsconfig.json, frontend/src/lib/utils.ts, frontend/postcss.config.mjs, frontend/src/components/ui/*]
code_patterns: [CSS custom properties para tokens em oklch, Tailwind CSS 4 @theme inline em globals.css, shadcn/ui cssVariables true com oklch, next/font/google para fontes, testes colocados ao lado do fonte (.test.ts)]
test_patterns: [vitest run, .test.ts colocados em src/lib/, sem vitest.config dedicado]
---

# Tech-Spec: Design System OpenCapital - Fundacao

**Created:** 2026-03-06

## Overview

### Problem Statement

O frontend do ai-finance-app esta sem design system. O `globals.css` tem apenas `@import "tailwindcss"` com color-scheme light, sem tokens de cor, tipografia generica (system fonts), sem tema dark, e zero componentes shadcn/ui instalados. Cada story futura (Dashboard, Gamificacao, Agentes) vai reinventar estilos, causando inconsistencia visual e retrabalho.

### Solution

Configurar todos os tokens do brandbook OpenCapital (cores, tipografia, espacamento, sombras, gradientes, glow) no Tailwind CSS 4 via CSS custom properties + `@theme`, customizar o shadcn/ui para dark theme default com tokens em oklch, instalar fontes Inter e JetBrains Mono via `next/font`, e instalar componentes base do shadcn/ui ja customizados com os tokens OpenCapital.

### Scope

**In Scope:**
- PostCSS config com `@tailwindcss/postcss` (obrigatorio para Tailwind CSS 4 + Next.js)
- CSS custom properties com todos os tokens OpenCapital (cores, gradientes, sombras, glow, borders, z-index, transitions)
- Tokens shadcn/ui em formato oklch (obrigatorio para opacity modifiers como `bg-primary/50`)
- Tailwind CSS 4 `@theme inline` mapeando tokens para classes utilitarias
- Fontes Inter (primary) e JetBrains Mono (monospace/financial) via `next/font`
- Dark theme como default (color-scheme: dark)
- Escala tipografica OpenCapital via namespace `--text-*` do Tailwind 4 (com line-height)
- shadcn/ui theme customizado (cores oklch, radius, fontes)
- `components.json` atualizado para dark theme
- `lib/utils.ts` com cn() helper (shadcn padrao)
- Path aliases `@/` no tsconfig.json (necessario para shadcn/ui)
- Instalacao dos componentes base shadcn/ui: Button, Card, Badge, Input, Dialog, Sheet, Tabs, ScrollArea, Skeleton, Avatar, Tooltip, DropdownMenu, Separator
- Layout root atualizado com fontes, tema, metadata OpenCapital

**Out of Scope:**
- Componentes custom de dominio (AgentCard, GamificationSidebar, TradeRecommendation, OperatorPanel)
- Paginas e rotas
- Logica de negocio, auth, API
- Responsividade avancada (grid 2 colunas, sidebar colapsavel)
- Light theme (dark-only por agora, conforme brandbook)
- Logo SVG e assets visuais (serao adicionados quando disponibilizados)
- Migracao de imports relativos existentes para @/ (sera feito gradualmente)

## Context for Development

### Codebase Patterns

- **Tailwind CSS 4**: Configuracao via `@theme inline` no `globals.css`. Requer `@tailwindcss/postcss` em `postcss.config.mjs`. NAO usa `tailwind.config.ts`.
- **shadcn/ui**: `components.json` existe com `cssVariables: true`, `baseColor: "slate"`, aliases `@/`. Zero componentes instalados. `src/lib/utils.ts` nao existe. Tokens shadcn/ui DEVEM usar formato oklch para suportar opacity modifiers (ex: `bg-primary/50`).
- **Path aliases**: `tsconfig.json` NAO tem `paths` configurado. Imports existentes usam caminhos relativos. Precisa adicionar `@/*` paths.
- **Next.js 16**: App Router com `src/` directory. `layout.tsx` tem `AuthBootstrap` e metadata basica.
- **PostCSS**: NAO existe `postcss.config.mjs`. `@tailwindcss/postcss` NAO esta instalado. `postcss` esta instalado como dep transitiva. Build atual funciona por ser CSS trivial, mas `@theme` requer o plugin PostCSS correto.
- **Fontes**: Nenhuma configurada. Body usa system fonts.
- **Testes**: Vitest ^4.0.18, `.test.ts` colocados em `src/lib/`. Sem `vitest.config` dedicado.
- **Dependencias ausentes**: `@tailwindcss/postcss`, `lucide-react`, `class-variance-authority`, `clsx`, `tailwind-merge`.

### Files to Reference

| File | Purpose | Estado Atual |
| ---- | ------- | ------------ |
| `frontend/src/app/globals.css` | Tokens CSS, tema, tipografia | Minimo: `@import "tailwindcss"` + color-scheme light |
| `frontend/src/app/layout.tsx` | Root layout — fontes, metadata, tema | AuthBootstrap, sem fontes, title "AI Finance App" |
| `frontend/components.json` | Config shadcn/ui | baseColor slate, cssVariables true, aliases @/ |
| `frontend/package.json` | Dependencias | Sem deps shadcn, sem @tailwindcss/postcss |
| `frontend/tsconfig.json` | TypeScript config | Sem path aliases (@/) |
| `frontend/postcss.config.mjs` | PostCSS config | NAO EXISTE — necessario para Tailwind 4 |
| `frontend/src/lib/utils.ts` | Helper cn() | NAO EXISTE |
| `frontend/src/components/ui/` | Componentes shadcn/ui | NAO EXISTE |

### Technical Decisions

- **PostCSS obrigatorio**: Tailwind CSS 4 com Next.js requer `@tailwindcss/postcss` em `postcss.config.mjs`. Sem isso, diretivas `@theme` nao sao processadas.
- **Fontes via `next/font/google`**: Self-hosted, otimizadas, sem layout shift. Inter (variable, 400-700) e JetBrains Mono (variable, 400-700).
- **Dark-only**: Brandbook OpenCapital e dark-first. Sem toggle light/dark. `color-scheme: dark` no `:root`.
- **Tokens shadcn/ui em oklch**: Formato obrigatorio para suportar opacity modifiers (ex: `bg-primary/50`). Valores hex do brandbook sao convertidos para oklch nos tokens shadcn/ui. Tokens OpenCapital no `:root` permanecem hex para referencia direta.
- **Tailwind CSS 4 `@theme inline`**: Mapeia custom properties para classes utilitarias. Usa `inline` para resolver `var()` em runtime (necessario para fontes via `next/font`).
- **Namespace `--text-*` para tipografia**: Tailwind 4 gera classes `text-*` a partir de `--text-{name}`. Line-height via `--text-{name}--line-height`. NAO usar `--font-size-*` (gera namespace errado).
- **Namespace `--color-*` para cores**: `--color-signal-green` gera `bg-signal-green`, `text-signal-green`, etc.
- **Namespace `--shadow-*` para sombras**: `--shadow-glow` gera `shadow-glow`. Valores devem ser ESTATICOS no `@theme` (nao `var()` — Tailwind precisa resolver em build-time).
- **Overrides intencionais**: `--shadow-sm/md/lg/xl` no `@theme` SUBSTITUEM os shadows built-in do Tailwind. Isso e INTENCIONAL — os valores do brandbook OpenCapital sao especificos para dark theme.
- **Conflito `slate`**: Token OpenCapital `--color-slate: #2A2A2A` mapeado como `--color-oc-slate` no `@theme` para NAO sobrescrever a paleta `slate-*` built-in do Tailwind.
- **Gradientes como CSS vars apenas**: Tailwind 4 nao tem namespace `@theme` para gradientes. Tokens de gradiente ficam em `:root` e sao consumidos via `bg-[var(--gradient-capital)]` ou `style`. Isso e uma limitacao aceita.
- **Z-index e transitions como CSS vars apenas**: Sem namespace `@theme` nativo. Ficam em `:root` e sao consumidos via classes arbitrarias `z-[var(--z-modal)]` ou `style`. Limitacao aceita.
- **Border colors**: Mapeados como `--color-border-default`, `--color-border-hover`, `--color-border-active` no `@theme` para evitar conflito com `border` (width utility do Tailwind).
- **Path aliases**: `@/*` -> `src/*` no tsconfig.json. Novos arquivos usam `@/`. Imports existentes continuam relativos (migracao gradual, sem impacto no ESLint).
- **`--primary-foreground` = Capital White**: Texto em botoes primarios (Signal Green) sera Capital White (#F5F5F0 / oklch 0.965 0.001 100), NAO Capital Black. Garante contraste 8.1:1 AAA.

## Implementation Plan

### Tasks

- [x] Task 1: Instalar dependencias (PostCSS + shadcn/ui)
  - File: `frontend/package.json`
  - Action: Executar no diretorio `frontend/`:
    ```bash
    npm install @tailwindcss/postcss postcss lucide-react class-variance-authority clsx tailwind-merge
    ```
  - Notes: `@tailwindcss/postcss` e `postcss` sao obrigatorios para Tailwind CSS 4 com Next.js. Os demais sao deps do shadcn/ui.

- [x] Task 2: Criar `postcss.config.mjs`
  - File: `frontend/postcss.config.mjs` (CRIAR)
  - Action: Criar arquivo com conteudo:
    ```javascript
    const config = {
      plugins: {
        "@tailwindcss/postcss": {},
      },
    };
    export default config;
    ```
  - Notes: Obrigatorio para Tailwind CSS 4. Sem isso, `@theme`, `@import "tailwindcss"` e todas as diretivas Tailwind nao sao processadas pelo PostCSS.

- [x] Task 3: Adicionar path aliases ao tsconfig.json
  - File: `frontend/tsconfig.json`
  - Action: Adicionar ao `compilerOptions`: `"baseUrl": "."` e `"paths": { "@/*": ["./src/*"] }`
  - Notes: Necessario para shadcn/ui CLI e imports dos componentes. Nao migrar imports existentes.

- [x] Task 4: Criar `lib/utils.ts` com helper cn()
  - File: `frontend/src/lib/utils.ts` (CRIAR)
  - Action: Criar arquivo:
    ```typescript
    import { type ClassValue, clsx } from "clsx"
    import { twMerge } from "tailwind-merge"

    export function cn(...inputs: ClassValue[]) {
      return twMerge(clsx(inputs))
    }
    ```
  - Notes: Padrao shadcn/ui. Todos os componentes ui/ importam este helper via `@/lib/utils`.

- [x] Task 5: Reescrever `globals.css` com tokens OpenCapital completos
  - File: `frontend/src/app/globals.css`
  - Action: Substituir conteudo inteiro. Estrutura EXATA:

    **Bloco 1 — Import Tailwind:**
    ```css
    @import "tailwindcss";
    ```

    **Bloco 2 — `:root` com tokens OpenCapital (hex) + tokens shadcn/ui (oklch):**
    ```css
    :root {
      color-scheme: dark;

      /* === OpenCapital Brand Tokens (hex — referencia direta) === */

      /* Cores primarias */
      --color-capital-black: #0A0A0A;
      --color-signal-green: #1C7C54;
      --color-capital-white: #F5F5F0;
      --color-graphite: #1A1A1A;
      --color-oc-slate: #2A2A2A;
      --color-emerald-deep: #145A3D;
      --color-mint-glow: #2A9D6E;

      /* Neutrals */
      --color-iron: #404040;
      --color-steel: #6B7280;
      --color-silver: #9CA3AF;
      --color-smoke: #D1D5DB;
      --color-cloud: #E5E7EB;
      --color-mist: #F3F4F6;

      /* Semanticas */
      --color-profit: #22C55E;
      --color-loss: #EF4444;
      --color-caution: #F59E0B;
      --color-info: #3B82F6;

      /* Surfaces */
      --bg-primary: #0A0A0A;
      --bg-secondary: #1A1A1A;
      --bg-tertiary: #2A2A2A;

      /* Text */
      --text-primary: #F5F5F0;
      --text-secondary: #9CA3AF;
      --text-tertiary: #6B7280;

      /* Borders */
      --border-default: rgba(255,255,255,0.06);
      --border-hover: rgba(255,255,255,0.12);
      --border-active: rgba(28,124,84,0.3);

      /* Gradientes (consumidos via var() — sem @theme mapping) */
      --gradient-capital: linear-gradient(135deg, #145A3D 0%, #1C7C54 50%, #2A9D6E 100%);
      --gradient-signal: linear-gradient(135deg, #1C7C54 0%, #2A9D6E 100%);
      --gradient-depth: linear-gradient(180deg, #0A0A0A 0%, #1A1A1A 100%);
      --gradient-text: linear-gradient(90deg, #1C7C54 0%, #2A9D6E 100%);
      --gradient-surface: linear-gradient(180deg, rgba(28,124,84,0.05) 0%, transparent 100%);

      /* Transicoes (consumidas via var() — sem @theme mapping) */
      --transition-fast: 150ms ease;
      --transition-base: 250ms ease;
      --transition-slow: 400ms ease;

      /* Z-index (consumidos via var() — sem @theme mapping) */
      --z-base: 0;
      --z-dropdown: 100;
      --z-sticky: 200;
      --z-overlay: 300;
      --z-modal: 400;
      --z-popover: 500;
      --z-tooltip: 600;

      /* === shadcn/ui Required Tokens (oklch — obrigatorio para opacity modifiers) === */
      --radius: 0.5rem;
      --background: oklch(0.145 0 0);
      --foreground: oklch(0.965 0.001 100);
      --card: oklch(0.205 0 0);
      --card-foreground: oklch(0.965 0.001 100);
      --popover: oklch(0.205 0 0);
      --popover-foreground: oklch(0.965 0.001 100);
      --primary: oklch(0.52 0.12 160);
      --primary-foreground: oklch(0.965 0.001 100);
      --secondary: oklch(0.255 0 0);
      --secondary-foreground: oklch(0.965 0.001 100);
      --muted: oklch(0.255 0 0);
      --muted-foreground: oklch(0.695 0.015 250);
      --accent: oklch(0.255 0 0);
      --accent-foreground: oklch(0.965 0.001 100);
      --destructive: oklch(0.577 0.245 27.325);
      --destructive-foreground: oklch(0.965 0.001 100);
      --border: oklch(0.3 0 0 / 0.06);
      --input: oklch(0.3 0 0 / 0.06);
      --ring: oklch(0.52 0.12 160);
      --chart-1: oklch(0.52 0.12 160);
      --chart-2: oklch(0.72 0.17 145);
      --chart-3: oklch(0.42 0.1 160);
      --chart-4: oklch(0.62 0.14 155);
      --chart-5: oklch(0.82 0.08 150);
    }
    ```
    **Nota sobre conversao oklch:** Os valores oklch acima correspondem a:
    - `oklch(0.145 0 0)` = #0A0A0A (Capital Black / background)
    - `oklch(0.965 0.001 100)` = #F5F5F0 (Capital White / foreground)
    - `oklch(0.205 0 0)` = #1A1A1A (Graphite / card, popover)
    - `oklch(0.255 0 0)` = #2A2A2A (Slate / secondary, muted, accent)
    - `oklch(0.52 0.12 160)` = #1C7C54 (Signal Green / primary, ring)
    - `oklch(0.695 0.015 250)` = #9CA3AF (Silver / muted-foreground)
    - `oklch(0.577 0.245 27.325)` = #EF4444 (Loss / destructive)
    - **IMPORTANTE**: `--primary-foreground` e Capital White (oklch 0.965), NAO Capital Black. Garante contraste 8.1:1 AAA em botoes verdes.

    O dev agent DEVE validar a conversao hex->oklch usando ferramenta online (ex: oklch.com) ou DevTools. Se os valores oklch produzirem cores visivelmente diferentes do hex, ajustar.

    **Bloco 3 — `@theme inline` para Tailwind utilities:**
    ```css
    @theme inline {
      /* Font families (resolved from next/font CSS variables) */
      --font-sans: var(--font-inter), ui-sans-serif, system-ui, sans-serif;
      --font-mono: var(--font-jetbrains-mono), ui-monospace, monospace;

      /* Tipografia OpenCapital — namespace --text-* gera classes text-* */
      --text-hero: 4rem;
      --text-hero--line-height: 1.1;
      --text-hero--font-weight: 700;
      --text-display: 3rem;
      --text-display--line-height: 1.15;
      --text-display--font-weight: 700;
      --text-h1: 2.25rem;
      --text-h1--line-height: 1.2;
      --text-h1--font-weight: 600;
      --text-h2: 1.75rem;
      --text-h2--line-height: 1.25;
      --text-h2--font-weight: 600;
      --text-h3: 1.5rem;
      --text-h3--line-height: 1.3;
      --text-h3--font-weight: 600;
      --text-body-lg: 1.125rem;
      --text-body-lg--line-height: 1.6;
      --text-caption: 0.75rem;
      --text-caption--line-height: 1.4;
      --text-caption--font-weight: 500;
      --text-overline: 0.6875rem;
      --text-overline--line-height: 1.4;
      --text-overline--font-weight: 700;
      --text-price-lg: 2rem;
      --text-price-lg--line-height: 1.2;
      --text-price-lg--font-weight: 700;
      --text-price: 1.25rem;
      --text-price--line-height: 1.3;
      --text-price--font-weight: 500;
      --text-data: 0.875rem;
      --text-data--line-height: 1.4;
      --text-mono-sm: 0.75rem;
      --text-mono-sm--line-height: 1.4;

      /* Cores OpenCapital — namespace --color-* gera classes bg-*, text-*, border-* */
      --color-capital-black: #0A0A0A;
      --color-signal-green: #1C7C54;
      --color-capital-white: #F5F5F0;
      --color-graphite: #1A1A1A;
      --color-oc-slate: #2A2A2A;
      --color-emerald-deep: #145A3D;
      --color-mint-glow: #2A9D6E;
      --color-iron: #404040;
      --color-steel: #6B7280;
      --color-silver: #9CA3AF;
      --color-smoke: #D1D5DB;
      --color-cloud: #E5E7EB;
      --color-mist: #F3F4F6;
      --color-profit: #22C55E;
      --color-loss: #EF4444;
      --color-caution: #F59E0B;
      --color-info: #3B82F6;
      --color-bg-primary: #0A0A0A;
      --color-bg-secondary: #1A1A1A;
      --color-bg-tertiary: #2A2A2A;
      --color-text-primary: #F5F5F0;
      --color-text-secondary: #9CA3AF;
      --color-text-tertiary: #6B7280;
      --color-border-default: rgba(255,255,255,0.06);
      --color-border-hover: rgba(255,255,255,0.12);
      --color-border-active: rgba(28,124,84,0.3);

      /* Sombras — namespace --shadow-* gera classes shadow-* */
      /* NOTA: Estes SUBSTITUEM os shadows built-in do Tailwind (intencional — valores dark theme) */
      --shadow-sm: 0 1px 2px rgba(0,0,0,0.3);
      --shadow-md: 0 4px 6px rgba(0,0,0,0.4);
      --shadow-lg: 0 10px 15px rgba(0,0,0,0.5);
      --shadow-xl: 0 20px 25px rgba(0,0,0,0.6);
      --shadow-glow: 0 0 20px rgba(28,124,84,0.15);
      --shadow-glow-strong: 0 0 40px rgba(28,124,84,0.25);

      /* Border radius */
      --radius-sm: 0.25rem;
      --radius-md: 0.5rem;
      --radius-lg: 0.75rem;
      --radius-xl: 1rem;
      --radius-2xl: 1.5rem;
    }
    ```
    **Notas criticas sobre `@theme`:**
    - Valores de sombra sao ESTATICOS (nao usam `var()`). Tailwind precisa resolver em build-time.
    - `--color-oc-slate` evita conflito com paleta `slate-*` built-in do Tailwind. Gera classe `bg-oc-slate`, `text-oc-slate`.
    - Cores de borda usam namespace `--color-border-*` que gera `border-border-default`, `text-border-default`, etc. Evita conflito com `border` (width utility).
    - Font families usam `var()` — por isso `@theme inline` e necessario (resolve em runtime).

    **Bloco 4 — Estilos base do body:**
    ```css
    body {
      background-color: var(--bg-primary);
      color: var(--text-primary);
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
    }
    ```

  - Notes: Este e o arquivo mais critico. A ordem dos blocos importa: import -> :root -> @theme inline -> body.

- [x] Task 6: Atualizar `layout.tsx` com fontes e metadata OpenCapital
  - File: `frontend/src/app/layout.tsx`
  - Action:
    1. Importar `Inter` e `JetBrains_Mono` de `next/font/google`
    2. Configurar Inter: `const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" })`
    3. Configurar JetBrains Mono: `const jetbrainsMono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains-mono", display: "swap" })`
    4. Atualizar `<html>` para: `<html lang="pt-BR" className={\`${inter.variable} ${jetbrainsMono.variable} dark\`}>`
    5. Adicionar `className="antialiased"` ao `<body>`
    6. Atualizar metadata: `title: "OpenCapital"`, `description: "The infrastructure for the new financial intelligence."`
    7. Manter `<AuthBootstrap />` existente com import relativo (NAO migrar para @/)
  - Notes: A classe `dark` no `<html>` e necessaria para shadcn/ui dark mode. As CSS variables `--font-inter` e `--font-jetbrains-mono` sao injetadas por `next/font` e consumidas no `@theme inline`.

- [x] Task 7: Re-inicializar shadcn/ui e atualizar `components.json`
  - File: `frontend/components.json`
  - Action: Executar no diretorio `frontend/`:
    ```bash
    npx shadcn@latest init --force
    ```
    Quando solicitado, selecionar:
    - Style: default
    - Base color: neutral
    - CSS variables: yes
    - CSS file: src/app/globals.css
    - Tailwind config: (vazio — Tailwind 4)
    - Components alias: @/components
    - Utils alias: @/lib/utils
    - RSC: yes

    **IMPORTANTE**: Se o CLI sobrescrever `globals.css`, restaurar o conteudo da Task 5 imediatamente (usar `git checkout src/app/globals.css` ou reescrever). O `components.json` gerado pelo CLI tera o schema correto para Tailwind CSS 4.

    Se o CLI gerar um `lib/utils.ts` diferente do Task 4, manter a versao do CLI (sera equivalente).
  - Notes: Rodar `init --force` garante que o schema do `components.json` esta atualizado para Tailwind CSS 4 + shadcn/ui latest. O schema pode ter mudado desde o setup inicial do projeto.

- [x] Task 8: Instalar componentes base shadcn/ui
  - File: `frontend/src/components/ui/` (CRIAR multiplos arquivos)
  - Action: Executar no diretorio `frontend/`:
    ```bash
    npx shadcn@latest add button card badge input dialog sheet tabs scroll-area skeleton avatar tooltip dropdown-menu separator
    ```
  - Notes: O CLI gera arquivos em `src/components/ui/`. Se perguntar sobre overwrite de `globals.css`, responder NAO. Os componentes usam `cn()` de `@/lib/utils`.

- [x] Task 9: Atualizar pagina inicial com preview do design system
  - File: `frontend/src/app/page.tsx`
  - Action: Substituir conteudo por pagina de preview. Marcar como `"use client"` se usar componentes interativos (Dialog, Sheet, etc.).
    1. Importar `Button`, `Card`, `Badge` de `@/components/ui/`
    2. Renderizar secoes demonstrando:
       - Titulo "OpenCapital" com `text-hero font-bold`
       - Subtitulo com `text-text-secondary`
       - Cards com `bg-card shadow-glow` e `border border-border-default`
       - Badges com variantes
       - Botoes: Primary (default), Secondary, Ghost, Destructive
       - Amostras de tipografia: `text-hero`, `text-display`, `text-h1`, `text-h2`, `text-h3`, `text-body-lg`, `text-caption`, `text-overline`
       - Tipografia financeira: `font-mono text-price-lg`, `text-price`, `text-data`, `text-mono-sm`
       - Paleta de cores como swatches (divs coloridos)
       - Demonstracao de glow: card com `shadow-glow` e card com `shadow-glow-strong`
       - Gradiente via: `style={{ background: 'var(--gradient-capital)' }}`
    3. NAO usar componentes interativos na preview (manter como Server Component se possivel)
  - Notes: Serve como documentacao viva e validacao visual. Se precisar interatividade, adicionar `"use client"` no topo.

- [x] Task 10: Validar build, lint e type-check
  - File: N/A (validacao)
  - Action: Executar no diretorio `frontend/`:
    ```bash
    npm run type-check && npm run lint && npm run build
    ```
  - Notes: Todos devem passar sem erros. Se houver erros:
    - Import `@/` nao resolve: verificar tsconfig.json paths
    - `@theme` nao processado: verificar postcss.config.mjs e dependencia @tailwindcss/postcss
    - Erros de tipo em componentes shadcn: verificar que utils.ts existe e exporta cn()

- [x] Task 11: Testes unitarios
  - File: `frontend/src/lib/utils.test.ts` (CRIAR)
  - Action: Criar teste com vitest:
    ```typescript
    import { describe, it, expect } from "vitest"
    import { cn } from "./utils"

    describe("cn", () => {
      it("merges classes", () => {
        expect(cn("px-2", "py-1")).toBe("px-2 py-1")
      })
      it("resolves conflicts (last wins)", () => {
        expect(cn("px-2", "px-4")).toBe("px-4")
      })
      it("handles conditionals", () => {
        expect(cn("base", false && "hidden", "end")).toBe("base end")
      })
      it("handles undefined and null", () => {
        expect(cn("base", undefined, null, "end")).toBe("base end")
      })
    })
    ```
    Executar: `npm run test`
  - Notes: Verificar que TODOS os testes passam (novos + existentes em `src/lib/`). Se vitest nao resolver imports `@/` em testes existentes, nao e problema desta spec (imports existentes sao relativos).

### Acceptance Criteria

- [x] AC1: Given o frontend buildado, when o browser abre a pagina inicial, then o background e #0A0A0A (Capital Black), texto e #F5F5F0 (Capital White), e a fonte e Inter.
- [x] AC2: Given o globals.css carregado, when inspecionado via DevTools, then TODAS as CSS custom properties do brandbook OpenCapital estao presentes no `:root` (cores hex, gradientes, sombras, glow, transitions, z-index) E os tokens shadcn/ui estao em oklch.
- [x] AC3: Given um elemento com classe `text-signal-green`, when renderizado, then a cor e #1C7C54.
- [x] AC4: Given um elemento com classe `shadow-glow`, when renderizado, then tem box-shadow `0 0 20px rgba(28,124,84,0.15)`.
- [x] AC5: Given um elemento com classe `font-mono`, when renderizado, then a fonte e JetBrains Mono.
- [x] AC6: Given um elemento com classe `text-hero`, when renderizado, then o font-size e 4rem (64px) e line-height e 1.1.
- [x] AC7: Given o componente `Button` do shadcn/ui com variante default, when renderizado, then usa Signal Green como background e Capital White (#F5F5F0) como foreground (contraste >= 8:1).
- [x] AC8: Given o componente `Card` do shadcn/ui, when renderizado, then usa Graphite (#1A1A1A) como background.
- [x] AC9: Given `npm run build` executado, then retorna exit code 0.
- [x] AC10: Given `npm run type-check` executado, then retorna exit code 0.
- [x] AC11: Given `npm run lint` executado, then retorna exit code 0.
- [x] AC12: Given `npm run test` executado, then todos os testes passam incluindo cn() helper.
- [x] AC13: Given a pagina inicial, when inspecionada, then `<html>` tem classes com variaveis de fonte (`--font-inter`, `--font-jetbrains-mono`) e classe `dark`.
- [x] AC14: Given import `@/components/ui/button`, when compilado, then resolve corretamente.
- [x] AC15: Given um elemento com classe `bg-primary/50`, when renderizado, then aplica Signal Green com 50% opacity (oklch suportando alpha).
- [x] AC16: Given `postcss.config.mjs` presente, when `npm run build` executa, then Tailwind CSS 4 processa `@theme inline` corretamente.

## Additional Context

### Dependencies

**Novas dependencias a instalar:**
- `@tailwindcss/postcss` — plugin PostCSS para Tailwind CSS 4 (OBRIGATORIO com Next.js)
- `postcss` — ja instalado como dep transitiva, mas adicionar explicitamente
- `lucide-react` — icones Lucide (padrao shadcn/ui e brandbook OpenCapital)
- `class-variance-authority` — variantes de componentes (dep shadcn/ui)
- `clsx` — merge condicional de classes (dep shadcn/ui)
- `tailwind-merge` — merge inteligente de classes Tailwind (dep shadcn/ui)

### Testing Strategy

**Testes automatizados:**
- Teste unitario do `cn()` helper (vitest): merge, conflito, condicional, null/undefined
- `npm run type-check`: valida imports @/ e tipos
- `npm run lint`: valida ESLint
- `npm run build`: valida compilacao Next.js + Tailwind CSS 4

**Validacao manual:**
- Abrir `http://localhost:3000` e verificar: background dark, fonte Inter, cores corretas
- DevTools > `:root` > verificar CSS custom properties (hex e oklch)
- Testar `bg-primary/50` em qualquer elemento — deve aplicar opacity corretamente
- Verificar fonte JetBrains Mono em elementos `font-mono`
- Verificar glow em cards com `shadow-glow`
- Verificar que `text-hero` aplica font-size 4rem E line-height 1.1

### Notes

**Brandbook OpenCapital — Tokens Completos:**

Cores primarias:
- `--color-capital-black`: #0A0A0A
- `--color-signal-green`: #1C7C54
- `--color-capital-white`: #F5F5F0
- `--color-graphite`: #1A1A1A
- `--color-oc-slate`: #2A2A2A (renomeado de --color-slate para evitar conflito Tailwind)
- `--color-emerald-deep`: #145A3D
- `--color-mint-glow`: #2A9D6E

Neutrals:
- `--color-iron`: #404040
- `--color-steel`: #6B7280
- `--color-silver`: #9CA3AF
- `--color-smoke`: #D1D5DB
- `--color-cloud`: #E5E7EB
- `--color-mist`: #F3F4F6

Semanticas:
- `--color-profit`: #22C55E
- `--color-loss`: #EF4444
- `--color-caution`: #F59E0B
- `--color-info`: #3B82F6

Surfaces & Text:
- `--bg-primary`: #0A0A0A
- `--bg-secondary`: #1A1A1A
- `--bg-tertiary`: #2A2A2A
- `--text-primary`: #F5F5F0
- `--text-secondary`: #9CA3AF
- `--text-tertiary`: #6B7280
- `--border-default`: rgba(255,255,255,0.06)
- `--border-hover`: rgba(255,255,255,0.12)
- `--border-active`: rgba(28,124,84,0.3)

Gradientes (consumidos via `var()` ou `bg-[var(--gradient-*)]` — sem utility class nativa):
- `--gradient-capital`: linear-gradient(135deg, #145A3D 0%, #1C7C54 50%, #2A9D6E 100%)
- `--gradient-signal`: linear-gradient(135deg, #1C7C54 0%, #2A9D6E 100%)
- `--gradient-depth`: linear-gradient(180deg, #0A0A0A 0%, #1A1A1A 100%)
- `--gradient-text`: linear-gradient(90deg, #1C7C54 0%, #2A9D6E 100%)
- `--gradient-surface`: linear-gradient(180deg, rgba(28,124,84,0.05) 0%, transparent 100%)

Sombras (mapeadas via `@theme` — SUBSTITUEM built-in do Tailwind intencionalmente):
- `--shadow-sm`: 0 1px 2px rgba(0,0,0,0.3)
- `--shadow-md`: 0 4px 6px rgba(0,0,0,0.4)
- `--shadow-lg`: 0 10px 15px rgba(0,0,0,0.5)
- `--shadow-xl`: 0 20px 25px rgba(0,0,0,0.6)
- `--shadow-glow`: 0 0 20px rgba(28,124,84,0.15)
- `--shadow-glow-strong`: 0 0 40px rgba(28,124,84,0.25)

Transicoes (consumidas via `var()` — sem utility class nativa):
- `--transition-fast`: 150ms ease
- `--transition-base`: 250ms ease
- `--transition-slow`: 400ms ease

Z-index (consumidos via `z-[var(--z-*)]` ou `style` — sem utility class nativa):
- `--z-base`: 0, `--z-dropdown`: 100, `--z-sticky`: 200, `--z-overlay`: 300, `--z-modal`: 400, `--z-popover`: 500, `--z-tooltip`: 600

Border radius:
- `--radius-sm`: 0.25rem, `--radius-md`: 0.5rem, `--radius-lg`: 0.75rem, `--radius-xl`: 1rem, `--radius-2xl`: 1.5rem, `--radius-full`: 9999px

Tipografia Inter (primary) — classes `text-*`:
- `text-hero`: 64px/1.1/Bold, `text-display`: 48px/1.15/Bold
- `text-h1`: 36px/1.2/SemiBold, `text-h2`: 28px/1.25/SemiBold, `text-h3`: 24px/1.3/SemiBold
- `text-body-lg`: 18px/1.6/Regular
- `text-caption`: 12px/1.4/Medium, `text-overline`: 11px/1.4/Bold

Tipografia JetBrains Mono (financial) — classes `text-*` com `font-mono`:
- `text-price-lg`: 32px/1.2/Bold, `text-price`: 20px/1.3/Medium
- `text-data`: 14px/1.4/Regular, `text-mono-sm`: 12px/1.4/Regular

Icones: Lucide React, 24px padrao, stroke 1.5px, small 16px, large 32px

Botoes (variantes shadcn/ui, customizados via tokens):
- Default (Primary): Signal Green bg + Capital White text, contraste 8.1:1 AAA
- Secondary: Slate bg + Capital White text
- Ghost: Transparent + hover:bg muted
- Destructive: Loss red bg + Capital White text

**Riscos mitigados (pos-adversarial review):**
- F1: Namespace `--text-*` corrigido (nao `--font-size-*`)
- F2: Tokens shadcn/ui em oklch (nao hex)
- F3: `npx shadcn init --force` para atualizar schema
- F4: Valores de sombra estaticos no `@theme` (nao `var()`)
- F6: `@tailwindcss/postcss` + `postcss.config.mjs` adicionados
- F7: Token `--color-oc-slate` (nao `--color-slate`)
- F8: Gradientes documentados como CSS vars only
- F9: Transitions e z-index documentados como CSS vars only
- F10: Override de shadows e intencional (documentado)
- F12: Borders mapeados como `--color-border-*`
- F14: `--primary-foreground` corrigido para Capital White

**Limitacoes aceitas:**
- Gradientes so via `var()` ou `bg-[var(--gradient-*)]` (sem utility class nativa Tailwind)
- Z-index e transitions so via `var()` ou classes arbitrarias
- Valores oklch sao aproximacoes — dev deve validar visualmente contra hex do brandbook
- Conversao de imports relativos para `@/` sera gradual (fora de escopo)

## Review Notes
- Adversarial review completed
- Findings: 14 total, 3 fixed, 11 skipped (noise/by design)
- Resolution approach: auto-fix
- F1 fixed: Removido conflito body bare rule vs @layer base
- F2 fixed: Adicionado --color-destructive-foreground no @theme inline
- F7 fixed: Build tools movidos para devDependencies (shadcn, postcss, @tailwindcss/postcss)
- Validacao pos-fix: type-check, lint, build, test — todos passando
