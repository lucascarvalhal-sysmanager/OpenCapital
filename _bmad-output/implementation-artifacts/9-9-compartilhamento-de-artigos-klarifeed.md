# Story 9.9: Compartilhamento de Artigos Klarifeed

Status: review

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a trader ou visitante,
I want compartilhar artigos do Klarifeed nas redes sociais e por link,
so that eu divulgue conteudo relevante e a plataforma ganhe visibilidade organica.

## Acceptance Criteria

1. **Given** um usuario (autenticado ou visitante) na pagina de um artigo, **When** o usuario visualiza o artigo, **Then** botoes de compartilhamento sao exibidos: copiar link, WhatsApp, X (Twitter), LinkedIn.
2. **And** botoes posicionados de forma visivel no header do artigo (junto aos metadados).
3. **Given** o usuario clica em "Copiar link", **When** a acao e executada, **Then** URL publica do artigo (`/artigo/{macrotheme}/{year}/{month}/{day}/{slug}`) e copiada para o clipboard. **And** feedback visual confirma "Link copiado!" com transicao suave.
4. **Given** o usuario clica em "WhatsApp", **When** a acao e executada, **Then** abre WhatsApp (web ou app) com mensagem pre-preenchida: titulo do artigo + URL publica.
5. **Given** o usuario clica em "X (Twitter)", **When** a acao e executada, **Then** abre compose do X com texto pre-preenchido: titulo do artigo + URL publica.
6. **Given** o usuario clica em "LinkedIn", **When** a acao e executada, **Then** abre share do LinkedIn com URL publica do artigo. **And** og:title e og:image garantem preview rico no LinkedIn.
7. **Given** os botoes de compartilhamento na pagina, **When** a pagina e renderizada, **Then** compartilhamento funciona tanto para usuarios autenticados quanto visitantes publicos. **And** URLs compartilhadas sao sempre as URLs publicas (rota `/artigo/...`), nunca URLs internas/autenticadas.

## Tasks / Subtasks

- [x] Task 1: Criar componente ShareButtons (AC: 1, 2, 7)
  - [x] Criar `frontend/src/components/news/ShareButtons.tsx` com `"use client"`
  - [x] Props: `title: string`, `macrotheme: string`, `year: number`, `month: number`, `day: number`, `slug: string`
  - [x] Construir URL publica internamente: `${window.location.origin}/artigo/${macrotheme}/${year}/${month}/${day}/${slug}`
  - [x] 4 botoes inline: Copiar link, WhatsApp, X (Twitter), LinkedIn
  - [x] Icones via Lucide: `Link2` (copiar), custom WhatsApp SVG, custom X SVG, `Linkedin` (LinkedIn)
  - [x] Estilo: botoes discretos, `text-muted-foreground/30` idle, hover para `text-foreground/60`, tamanho compacto (size-3.5)

- [x] Task 2: Implementar acoes de compartilhamento (AC: 3, 4, 5, 6)
  - [x] **Copiar link**: `navigator.clipboard.writeText(url)` com estado `copied` que reverte apos 2s. Icone muda para `Check` quando copiado. Texto acessivel "Link copiado!"
  - [x] **WhatsApp**: `window.open(https://wa.me/?text=...)` — abre em nova aba
  - [x] **X (Twitter)**: `window.open(https://twitter.com/intent/tweet?text=...&url=...)` — abre em nova aba
  - [x] **LinkedIn**: `window.open(https://www.linkedin.com/sharing/share-offsite/?url=...)` — abre em nova aba

- [x] Task 3: Integrar ShareButtons na pagina de artigo autenticada (AC: 1, 2, 7)
  - [x] Em `frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx`
  - [x] Adicionar `<ShareButtons>` na metadata row (junto ao like button e data)
  - [x] Passar dados do artigo (`title`, `macrotheme`, `year`, `month`, `day`, `slug`) via props
  - [x] URLs compartilhadas DEVEM apontar para `/artigo/...` (rota publica), NAO para `/news/...`

- [x] Task 4: Integrar ShareButtons na pagina de artigo publica (AC: 1, 2, 7)
  - [x] Em `frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx`
  - [x] Adicionar `<ShareButtons>` na metadata row (junto a data)
  - [x] Componente e Client Component — funciona como island automaticamente em Server Component page
  - [x] Passar dados via props (disponiveis no server render)

- [x] Task 5: Testes do componente ShareButtons (AC: 1, 3, 4, 5, 6)
  - [x] Teste: renderiza 4 botoes de compartilhamento
  - [x] Teste: copiar link constroi URL publica correta
  - [x] Teste: WhatsApp URL corretamente formatada com titulo e link
  - [x] Teste: X (Twitter) URL corretamente formatada com titulo e link
  - [x] Teste: LinkedIn URL corretamente formatada
  - [x] Adicionado em `frontend/src/components/news/ShareButtons.test.tsx`

## Dev Notes

### Abordagem: Componente unico reutilizado em ambas as paginas

Um unico `ShareButtons.tsx` (Client Component) e usado tanto na pagina autenticada quanto na publica. O componente constroi a URL publica internamente a partir dos params do artigo — nunca usa `window.location.href` para evitar compartilhar URLs autenticadas.

### Arquitetura e Restricoes

- **Framework**: Next.js 16.0.10, React 19.2.0
- **CSS**: Tailwind 4.1.12. Design tokens em `globals.css`
- **Icones**: Lucide React para a maioria. X (Twitter) nao tem icone oficial no Lucide — usar SVG inline simples
- **Clipboard API**: `navigator.clipboard.writeText()` — suportada em todos os browsers modernos. Nao precisa de fallback
- **URL publica**: `/artigo/{macrotheme}/{year}/{month}/{day}/{slug}` — rota criada na Story 11.2 FORA do grupo `(auth)`
- **OG tags**: Ja configuradas na pagina publica via `generateMetadata()` (title, description, og:image, twitter:card)

### URLs de compartilhamento — API das redes sociais

- **WhatsApp**: `https://wa.me/?text={texto}` — texto deve conter titulo + URL
- **X (Twitter)**: `https://twitter.com/intent/tweet?text={titulo}&url={url}`
- **LinkedIn**: `https://www.linkedin.com/sharing/share-offsite/?url={url}` — usa og:tags da pagina para preview

### Pagina autenticada — Client Component

A pagina `(auth)/news/[...]/page.tsx` e Client Component (`"use client"`) que usa `useArticle()` hook. O `ShareButtons` se encaixa naturalmente na metadata row (linha ~255 do page.tsx atual), junto ao like button:

```tsx
{/* Meta row */}
<div className="mt-4 flex flex-wrap items-center gap-3 text-[12px] text-muted-foreground/40">
  <time>...</time>
  <span>&middot;</span>
  <button onClick={toggleLike}>...</button>  {/* like existente */}
  <span>&middot;</span>
  <ShareButtons title={article.title} macrotheme={...} year={...} ... />  {/* NOVO */}
</div>
```

### Pagina publica — Server Component com island

A pagina `/artigo/[...]/page.tsx` e Server Component (async). O `ShareButtons` e Client Component. No Next.js 16, Client Components importados em Server Components funcionam como "islands" automaticamente — basta importar e passar props.

### Padroes visuais de referencia

O like button existente usa este padrao (referencia para consistencia visual):
```tsx
<button className="flex items-center gap-1.5 transition-all duration-200 text-muted-foreground/30 hover:text-red-400">
  <Heart className="size-3.5" />
</button>
```

Os share buttons devem seguir tamanho e opacidade similares para manter consistencia.

### Aprendizados de Stories Anteriores

- Story 11.2: Rota publica e `/artigo/...` (nao `/news/...`) para evitar conflito com `(auth)/news/...`
- Story 9.5: ArticleParagraph e ArticleReference interfaces definidas em `use-article.ts`
- Story 9.7: ArticleChat componente e padrao de island em pagina de artigo
- Testes no projeto usam `renderToStaticMarkup` de `react-dom/server` + vitest (sem @testing-library)

### Project Structure Notes

- Frontend: `frontend/src/components/news/ShareButtons.tsx` — NOVO componente
- Frontend: `frontend/src/components/news/ShareButtons.test.tsx` — NOVO teste
- Frontend: `frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx` — adicionar ShareButtons
- Frontend: `frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx` — adicionar ShareButtons

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Story 9.9 — acceptance criteria e FRs]
- [Source: frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx — pagina autenticada]
- [Source: frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx — pagina publica]
- [Source: frontend/src/hooks/use-article.ts — ArticleDetail interface]
- [Source: frontend/src/components/news/NewsCard.tsx — padrao visual cards]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

### Completion Notes List

- Task 1+2: Criado `ShareButtons.tsx` — Client Component com 4 botoes (copiar link, WhatsApp, X, LinkedIn). Icones: Lucide `Link2`/`Check`/`Linkedin` + SVGs inline para X e WhatsApp. URL publica construida internamente com `/artigo/...`. Estado `copied` com auto-reset 2s.
- Task 3: Integrado na pagina autenticada na metadata row, apos o like button, separado por dot separator.
- Task 4: Integrado na pagina publica na metadata row, apos a data. Funciona como client island em Server Component.
- Task 5: 5 testes cobrindo renderizacao dos 4 botoes e formato correto das URLs de compartilhamento. 106/106 testes passando, 0 lint errors.

### File List

- frontend/src/components/news/ShareButtons.tsx (new — share buttons component)
- frontend/src/components/news/ShareButtons.test.tsx (new — 5 tests)
- frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx (modified — added ShareButtons)
- frontend/src/app/artigo/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx (modified — added ShareButtons)
