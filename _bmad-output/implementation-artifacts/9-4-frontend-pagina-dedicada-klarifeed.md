# Story 9.4: Frontend — Pagina Dedicada Klarifeed

Status: review

## Story

As a trader,
I want acessar uma area dedicada de noticias com editorial completo do dia,
so that eu me mantenha informado sobre o cenario financeiro.

## Acceptance Criteria

1. **Given** um trader autenticado **When** o trader acessa `/news` **Then** pagina exibe todas as noticias do dia em formato editorial (referencia: Perplexity Discover) **And** cada card de noticia exibe: titulo, theme, thumbnail, data de publicacao **And** cards sao clicaveis e navegam para a pagina do artigo **And** paginacao via botao "carregar mais" usando cursor-based pagination da API **And** filtro por macrotheme disponivel **And** skeleton loading durante carregamento **And** carregamento inicial < 2s (NFR)

2. **Given** nenhuma noticia disponivel **When** o trader acessa `/news` **Then** estado vazio com mensagem informativa e exibido

## Tasks / Subtasks

- [x] Task 1: Frontend - Criar hook useFeed para gerenciar dados de noticias (AC: #1, #2)
  - [x] 1.1 Criar `frontend/src/hooks/use-feed.ts` com hook `useFeed()`
  - [x] 1.2 Estado: items, cursor_next, isLoading, isLoadingMore, error, selectedMacrotheme
  - [x] 1.3 Funcao `loadInitial()` — chama `GET /api/v1/news?limit=20` (com filtro se selecionado)
  - [x] 1.4 Funcao `loadMore()` — chama `GET /api/v1/news?limit=20&cursor=...` e APPENDS items
  - [x] 1.5 Funcao `setMacrotheme(value)` — altera filtro e recarrega do inicio
  - [x] 1.6 Funcao `toggleLike(newsId)` — chama `POST /api/v1/news/{id}/like` e atualiza item local

- [x] Task 2: Frontend - Criar componente NewsCard (AC: #1)
  - [x] 2.1 Criar `frontend/src/components/news/NewsCard.tsx`
  - [x] 2.2 Exibir: thumbnail (imagem), titulo, macrotheme badge, theme, published_at formatado
  - [x] 2.3 Card clicavel — navega para `/news/{macrotheme}/{year}/{month}/{day}/{slug}`
  - [x] 2.4 Botao de like com icone Heart (filled quando liked), exibir like_count
  - [x] 2.5 Layout responsivo: grid de cards, 1 coluna mobile, 2 colunas tablet, 3 colunas desktop

- [x] Task 3: Frontend - Criar pagina /news (AC: #1, #2)
  - [x] 3.1 Criar `frontend/src/app/(auth)/news/page.tsx` como client component
  - [x] 3.2 Header com titulo "Klarifeed" e filtro de macrotheme (chips/badges clicaveis)
  - [x] 3.3 Grid de NewsCards usando dados do hook useFeed
  - [x] 3.4 Botao "Carregar mais" no final da lista quando `cursor_next` nao for null
  - [x] 3.5 Skeleton loading com cards placeholder durante carregamento inicial
  - [x] 3.6 Estado vazio: mensagem informativa quando nenhuma noticia disponivel
  - [x] 3.7 Estado de erro: mensagem com botao de retry

- [x] Task 4: Frontend - Adicionar link Klarifeed na navegacao (AC: #1)
  - [x] 4.1 Adicionar item nav `{ href: "/news", label: "Klarifeed", icon: Newspaper }` no DEFAULT_NAV em `app-header.tsx`

## Dev Notes

### Padrao de Data Fetching do Projeto

O projeto NAO usa TanStack Query. Usa `apiRequest()` de `lib/api-client.ts` com `useState + useEffect`:

```typescript
import { apiRequest } from "@/lib/api-client";

// Token e injetado automaticamente via Bearer header
const data = await apiRequest<ResponseType>("/api/v1/news?limit=20");
```

Pattern completo com cancelamento:
```typescript
useEffect(() => {
  let cancelled = false;
  async function load() {
    setIsLoading(true);
    setError(null);
    try {
      const payload = await apiRequest<NewsPayload>("/api/v1/news");
      if (cancelled) return;
      setItems(payload.items ?? []);
    } catch (err) {
      if (cancelled) return;
      setError(err instanceof Error ? err.message : "Erro ao carregar");
    } finally {
      if (!cancelled) setIsLoading(false);
    }
  }
  void load();
  return () => { cancelled = true; };
}, [dependencies]);
```

### API Endpoints Disponiveis (Stories 9-1 e 9-2)

```
GET /api/v1/news
  Query params: limit (default 20, max 50), cursor, macrotheme, day, month, year
  Response: { data: { items: NewsItem[], cursor_next: string | null }, meta: {...} }

POST /api/v1/news/{newsId}/like
  Response: { data: { liked: boolean, like_count: number }, meta: {...} }
```

**NewsItem** (campos disponiveis na listagem):
```typescript
interface NewsItem {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;
  published_at: string;  // ISO 8601
  year: number;
  month: number;
  day: number;
  liked: boolean;
  like_count: number;
}
```

### Cursor-Based Pagination (Load More)

O backend usa cursor-based pagination no campo `published_at`. Para "carregar mais":

```typescript
// Primeira carga
const initial = await apiRequest("/api/v1/news?limit=20");
// items + cursor_next

// Carregar mais
const next = await apiRequest(`/api/v1/news?limit=20&cursor=${cursor_next}`);
// APPEND next.items a items existentes
// Atualizar cursor_next
// Se cursor_next === null, nao tem mais paginas
```

### Navegacao — app-header.tsx

Adicionar item no array `DEFAULT_NAV`:
```typescript
import { Newspaper } from "lucide-react";

const DEFAULT_NAV: readonly NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/agents", label: "Agentes", icon: Brain },
  { href: "/education/live", label: "Capital School", icon: GraduationCap },
  { href: "/news", label: "Klarifeed", icon: Newspaper },  // ADICIONAR
];
```

### Componentes UI Disponiveis

Usar de `@/components/ui/`:
- `Card`, `CardHeader`, `CardContent`, `CardTitle`
- `Badge` (para macrotheme tags)
- `Button` (para "Carregar mais" e filtros)
- `Skeleton` (para loading states)

Icones de `lucide-react`:
- `Heart` (para like — usar `fill` prop quando liked)
- `Newspaper` (para nav icon)
- `Loader2` (para loading spinner no "Carregar mais")

### Layout e Estilo

**Referencia visual**: Perplexity Discover — cards editoriais com thumbnail, titulo, metadata.

**Grid responsivo**:
```tsx
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
  {items.map(item => <NewsCard key={item.id} item={item} />)}
</div>
```

**Filtro de macrotheme**: Chips/badges horizontais clicaveis no topo:
```tsx
const MACROTHEMES = ["equities", "crypto", "macro", "fixed-income", "forex"];
// Badge com variant="default" quando selecionado, "outline" quando nao
```

**Skeleton**: Repetir 6 cards com Skeleton dentro durante loading inicial.

### Estrutura de Arquivos

```
frontend/src/
  app/(auth)/news/
    page.tsx              # Pagina principal Klarifeed
  components/news/
    NewsCard.tsx           # Card de noticia individual
    NewsSkeleton.tsx       # Skeleton loading (opcional, pode ser inline)
  hooks/
    use-feed.ts            # Hook de dados do feed
```

### Like no Card

O botao de like no card deve:
1. Chamar `POST /api/v1/news/{id}/like` via `apiRequest`
2. Atualizar o item local no estado (optimistic update)
3. Exibir icone Heart preenchido (vermelho) quando liked, outline quando nao
4. Exibir `like_count` ao lado do icone

```tsx
<button onClick={(e) => { e.preventDefault(); onToggleLike(item.id); }}>
  <Heart className={item.liked ? "fill-red-500 text-red-500" : ""} size={18} />
  <span>{item.like_count}</span>
</button>
```

**IMPORTANTE**: O `onClick` do like deve chamar `e.preventDefault()` e `e.stopPropagation()` para nao navegar para o artigo ao clicar no like.

### Rota /news no Next.js

Criar em `frontend/src/app/(auth)/news/page.tsx`. O grupo `(auth)` garante que o layout de autenticacao esta ativo (verifica token, redireciona se nao autenticado).

### Scope — O que NAO implementar nesta story

- **Pagina de artigo individual** (Story 9.5)
- **Secao no dashboard** (Story 9.6)
- **Infinite scroll automatico** — usar botao "Carregar mais" por simplicidade
- **Search/busca** por texto (nao previsto no escopo)

### Project Structure Notes

- `frontend/src/hooks/use-feed.ts` (novo)
- `frontend/src/components/news/NewsCard.tsx` (novo)
- `frontend/src/app/(auth)/news/page.tsx` (novo)
- `frontend/src/components/app-header.tsx` (modificar — adicionar nav item)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.4]
- [Source: _bmad-output/planning-artifacts/prd.md#FR55 - Klarifeed artigos com referencias]
- [Source: _bmad-output/planning-artifacts/prd.md#FR58 - Pagina dedicada Klarifeed]
- [Source: _bmad-output/implementation-artifacts/9-1-backend-api-de-noticias-e-paginacao.md]
- [Source: _bmad-output/implementation-artifacts/9-2-backend-like-em-noticias.md]
- [Source: frontend/src/lib/api-client.ts - API client pattern]
- [Source: frontend/src/components/app-header.tsx - Navigation config]
- [Source: frontend/src/hooks/use-dashboard.ts - Hook pattern]
- [Source: frontend/src/app/(auth)/agents/page.tsx - Page pattern]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- Hook `useFeed()` with cursor-based pagination, macrotheme filter, and optimistic like toggle
- `NewsCard` component with Next.js Image, responsive grid, like button with e.stopPropagation
- Page `/news` with skeleton loading (6 placeholder cards), empty state, error state with retry
- Macrotheme filter chips using Badge component with toggle behavior
- "Carregar mais" button with loading spinner, hidden when no more pages
- Nav link added to DEFAULT_NAV in app-header.tsx with Newspaper icon
- TypeScript clean, Next.js build successful, 390 backend tests passing

### File List

- `frontend/src/hooks/use-feed.ts` (new)
- `frontend/src/components/news/NewsCard.tsx` (new)
- `frontend/src/app/(auth)/news/page.tsx` (new)
- `frontend/src/components/app-header.tsx` (modified — added Newspaper icon + nav item)
