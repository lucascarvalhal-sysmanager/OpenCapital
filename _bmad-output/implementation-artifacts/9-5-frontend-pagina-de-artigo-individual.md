# Story 9.5: Frontend — Pagina de Artigo Individual

Status: review

## Story

As a trader,
I want ler uma noticia completa com todas as referencias das fontes originais,
so that eu entenda o contexto e possa verificar as fontes.

## Acceptance Criteria

1. **Given** um trader autenticado **When** o trader acessa `/news/:macrotheme/:year/:month/:day/:slug` **Then** pagina exibe o artigo completo com: titulo, thumbnail (com credito da fonte), paragrafos em sequencia **And** cada paragrafo que possui references exibe as fontes inline ou ao final do paragrafo (nome da fonte, logo, titulo original, link para noticia original) **And** title_references sao exibidas no topo do artigo junto ao titulo **And** botao de like e exibido com estado atual (liked/not liked) e contador **And** navegacao de volta para o feed Klarifeed esta disponivel **And** referencias das fontes sao sempre clicaveis (abrem em nova aba) **And** carregamento do artigo < 1.5s (NFR) **And** layout responsivo — desktop primario, tablet funcional

2. **Given** URL de artigo invalida ou noticia nao encontrada **When** o trader acessa a URL **Then** pagina 404 e exibida com link para voltar ao Klarifeed

## Tasks / Subtasks

- [x] Task 1: Backend - Corrigir thumbnail map no endpoint de detalhe (AC: #1)
  - [x] 1.1 Em `get_news_by_route()`, extrair `thumbnail.url` quando `thumbnail` for dict (consistente com `list_news`)
  - [x] 1.2 Guardar `thumbnail` como map no campo `thumbnail_meta` para credito da fonte (source_name, source_news_url)
  - [x] 1.3 Adicionar teste para thumbnail map no detalhe

- [x] Task 2: Frontend - Criar hook useArticle para carregar artigo individual (AC: #1, #2)
  - [x] 2.1 Criar `frontend/src/hooks/use-article.ts` com hook `useArticle(params)`
  - [x] 2.2 Estado: article, isLoading, error, notFound
  - [x] 2.3 Fetch via `apiRequest<ArticleDetail>` no `useEffect` com cancel flag
  - [x] 2.4 Funcao `toggleLike()` com `POST /api/v1/news/{id}/like`

- [x] Task 3: Frontend - Criar pagina de artigo /news/[macrotheme]/[year]/[month]/[day]/[slug] (AC: #1, #2)
  - [x] 3.1 Criar `frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx`
  - [x] 3.2 Extrair 5 params com `useParams()`
  - [x] 3.3 Header: titulo em serif (Spectral), macrotheme badge, theme, data formatada
  - [x] 3.4 Thumbnail hero com credito da fonte (source_name + link)
  - [x] 3.5 title_references exibidas abaixo do titulo como chips de fonte
  - [x] 3.6 Paragrafos renderizados em sequencia com tipografia editorial
  - [x] 3.7 References por paragrafo exibidas ao final de cada paragrafo (fonte, titulo, link)
  - [x] 3.8 Botao de like com toggle
  - [x] 3.9 Link "← Voltar para Klarifeed" no topo
  - [x] 3.10 Skeleton loading durante carregamento
  - [x] 3.11 Estado 404: mensagem com link para /news
  - [x] 3.12 Layout responsivo, max-width editorial para leitura confortavel

## Dev Notes

### Padrao de Data Fetching do Projeto

O projeto NAO usa TanStack Query. Usa `apiRequest()` de `lib/api-client.ts` com `useState + useEffect`:

```typescript
import { apiRequest } from "@/lib/api-client";

// apiRequest retorna payload.data diretamente (nao o wrapper com meta)
const article = await apiRequest<ArticleDetail>("/api/v1/news/macro/2026/3/12/slug-aqui");
```

Pattern com cancelamento (seguir agents/[slug]/page.tsx):
```typescript
useEffect(() => {
  let cancelled = false;
  async function load() {
    setIsLoading(true);
    try {
      const data = await apiRequest<ArticleDetail>(url);
      if (cancelled) return;
      setArticle(data);
    } catch (err) {
      if (cancelled) return;
      if (err instanceof Error && err.message.includes("404")) {
        setNotFound(true);
      } else {
        setError(err instanceof Error ? err.message : "Erro ao carregar");
      }
    } finally {
      if (!cancelled) setIsLoading(false);
    }
  }
  void load();
  return () => { cancelled = true; };
}, [url]);
```

### API Endpoint de Detalhe (Story 9-1)

```
GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug}
  Response: { data: ArticleDetail, meta: {...} }
  404: { error: { code: "NEWS_NOT_FOUND", detail: "Noticia nao encontrada" } }
```

**ArticleDetail** — campos retornados pelo backend (Firestore raw, exceto `status`):
```typescript
interface ArticleDetail {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;       // URL extraida (apos fix Task 1)
  thumbnail_meta?: {              // Dados da fonte da imagem (apos fix Task 1)
    source_name: string;
    source_news_url: string;
  } | null;
  published_at: string;           // ISO 8601
  year: number;
  month: number;
  day: number;
  liked: boolean;
  like_count: number;
  type: string;                   // "curated_article"
  paragraphs: Paragraph[];
  title_references: Reference[];
}

interface Paragraph {
  text: string;
  references: Reference[];
}

interface Reference {
  source_name: string;
  source_logo: string | null;
  source_news_title: string;
  source_news_url: string;
}
```

**IMPORTANTE**: Os campos de referencia no Firestore usam `source_news_title` e `source_news_url`, NAO `title` e `link` como no schema Pydantic. O endpoint de detalhe retorna os dados raw do Firestore, entao o frontend DEVE usar `source_news_title` e `source_news_url`.

### Correcao do Thumbnail no Backend (Task 1)

O `get_news_by_route()` atualmente retorna o `thumbnail` como map raw do Firestore:
```python
# Firestore armazena:
"thumbnail": {
  "url": "https://...",
  "source_name": "UOL Economia",
  "source_news_url": "https://..."
}
```

Precisa extrair como foi feito em `list_news()`:
```python
# Em get_news_by_route, apos o loop de fields:
if isinstance(result.get("thumbnail"), dict):
    thumb = result["thumbnail"]
    result["thumbnail_meta"] = {
        "source_name": thumb.get("source_name"),
        "source_news_url": thumb.get("source_news_url"),
    }
    result["thumbnail"] = thumb.get("url") or None
```

### Like no Artigo

Reutilizar o endpoint `POST /api/v1/news/{id}/like`:
```typescript
const result = await apiRequest<{ liked: boolean; like_count: number }>(
  `/api/v1/news/${article.id}/like`,
  { method: "POST" }
);
// Atualizar estado local do artigo
```

### Rota Next.js — Nested Dynamic Segments

```
frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx
```

Next.js 16 resolve params via `useParams()`:
```typescript
const params = useParams<{
  macrotheme: string;
  year: string;
  month: string;
  day: string;
  slug: string;
}>();
```

### Tipografia Editorial

Usar a mesma fonte Spectral (serif) do feed para os titulos. Corpo do artigo em Inter (sans-serif, ja carregada globalmente).

```typescript
import { Spectral } from "next/font/google";

const spectral = Spectral({
  subsets: ["latin"],
  display: "swap",
  weight: ["400", "500", "600"],
});
```

### Layout do Artigo

**Referencia visual**: Artigo editorial longo, max-width ~720px para leitura confortavel.

```
┌────────────────────────────────────────────┐
│ ← Voltar para Klarifeed                    │
│                                            │
│ ECONOMIA · Demissoes na Stone              │
│                                            │
│ Titulo Grande em Spectral Serif            │
│ Titulo Grande em Spectral Serif            │
│                                            │
│ 12 mar 2026 · ♡ 5                         │
│ Fontes: [UOL Economia] [Reuters]          │
│                                            │
│ ┌────────────────────────────────────────┐ │
│ │          THUMBNAIL HERO               │ │
│ │                                       │ │
│ └────────────────────────────────────────┘ │
│ Imagem: UOL Economia                       │
│                                            │
│ Paragrafo 1 texto aqui em Inter regular... │
│ continuando o texto do primeiro paragrafo  │
│ com boa largura de leitura.                │
│                                            │
│ Paragrafo 2 texto...                       │
│   ┌──────────────────────────────────────┐ │
│   │ 📰 UOL Economia                     │ │
│   │ "Titulo da noticia original"         │ │
│   └──────────────────────────────────────┘ │
│                                            │
│ Paragrafo 3 (subtitulo em bold/serif)      │
│                                            │
│ Paragrafo 4 texto...                       │
│                                            │
│ ← Voltar para Klarifeed                    │
└────────────────────────────────────────────┘
```

**Detecao de subtitulos**: Paragrafos curtos (< 60 chars) sem references sao provavelmente subtitulos — renderizar com estilo heading.

### Exibicao de References por Paragrafo

Ao final de cada paragrafo que tenha `references.length > 0`, exibir um bloco compacto:

```tsx
{paragraph.references.length > 0 && (
  <div className="mt-2 space-y-1.5">
    {paragraph.references.map((ref, i) => (
      <a
        key={i}
        href={ref.source_news_url}
        target="_blank"
        rel="noopener noreferrer"
        className="flex items-center gap-2 rounded-lg border border-border/15 bg-muted/20 px-3 py-2 text-[12px] transition-colors hover:bg-muted/40"
      >
        {ref.source_logo && <img src={ref.source_logo} alt="" className="size-4" />}
        <span className="font-medium text-muted-foreground/60">{ref.source_name}</span>
        <span className="text-muted-foreground/40">—</span>
        <span className="line-clamp-1 text-foreground/70">{ref.source_news_title}</span>
        <ExternalLink className="ml-auto size-3 shrink-0 text-muted-foreground/30" />
      </a>
    ))}
  </div>
)}
```

### Componentes UI Disponiveis

Usar de `@/components/ui/`:
- `Badge` (para macrotheme)
- `Button` (para voltar, like)
- `Skeleton` (para loading)

Icones de `lucide-react`:
- `Heart` (like)
- `ArrowLeft` (voltar)
- `ExternalLink` (links de referencia)

### Scope — O que NAO implementar nesta story

- **Compartilhamento social** (nao previsto)
- **Artigos relacionados** no rodape (nao previsto)
- **Comentarios** (nao previsto)
- **SEO/meta tags server-side** — pode ser feito depois com metadata API do Next.js

### Estrutura de Arquivos

```
frontend/src/
  app/(auth)/news/
    [macrotheme]/[year]/[month]/[day]/[slug]/
      page.tsx              # Pagina do artigo individual
  hooks/
    use-article.ts          # Hook de dados do artigo (novo)
backend/app/
  services/news_service.py  # Corrigir thumbnail map no detalhe
```

### Project Structure Notes

- Rota nested `[macrotheme]/[year]/[month]/[day]/[slug]` segue o padrao de URL ja definido nos links do NewsCard
- Hook `use-article.ts` segue o mesmo padrao de `use-feed.ts` e hooks existentes
- O grupo `(auth)` garante layout de autenticacao ativo

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.5]
- [Source: _bmad-output/implementation-artifacts/9-4-frontend-pagina-dedicada-klarifeed.md]
- [Source: frontend/src/hooks/use-feed.ts - NewsItem type and data fetching pattern]
- [Source: frontend/src/components/news/NewsCard.tsx - Link URL pattern]
- [Source: frontend/src/app/(auth)/agents/[slug]/page.tsx - Dynamic route page pattern]
- [Source: backend/app/api/v1/news_router.py - Detail endpoint]
- [Source: backend/app/services/news_service.py - get_news_by_route method]
- [Source: backend/app/schemas/news.py - NewsDetail, NewsParagraph, NewsReference schemas]
- [Source: frontend/src/lib/api-client.ts - apiRequest pattern]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- Backend `get_news_by_route()` now extracts thumbnail URL from Firestore map and exposes `thumbnail_meta` with source attribution
- Hook `useArticle()` with loading, error, notFound states and like toggle
- Article page with editorial layout: Spectral serif titles, paragraph rendering with subheading detection
- Reference cards per paragraph with source name, logo, original title, and external link
- Title references shown as source pills below the title
- Thumbnail hero with figcaption crediting the image source
- 404 state with back-to-feed link
- Skeleton loading state
- TypeScript clean, 391 backend tests passing (4 pre-existing failures in admin_metrics unrelated)

### File List

- `backend/app/services/news_service.py` (modified — thumbnail_meta extraction in get_news_by_route)
- `backend/tests/services/test_news_service.py` (modified — 2 new detail thumbnail tests)
- `frontend/src/hooks/use-article.ts` (new)
- `frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx` (new)
