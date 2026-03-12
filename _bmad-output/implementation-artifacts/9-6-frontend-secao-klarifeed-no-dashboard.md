# Story 9.6: Frontend — Secao Klarifeed no Dashboard

Status: review

## Story

As a trader,
I want ver noticias financeiras diretamente no dashboard,
so that eu tenha contexto financeiro sem sair da tela principal.

## Acceptance Criteria

1. **Given** um trader autenticado no dashboard **When** o dashboard carrega **Then** secao Klarifeed exibe 1 noticia de capa (destaque visual) + 3 chamadas compactas abaixo **And** noticia de capa exibe: titulo, thumbnail, theme, fonte (nome) **And** chamadas exibem: titulo, theme, fonte (nome) em formato compacto **And** cada item e clicavel e navega para `/news/:macrotheme/:year/:month/:day/:slug` **And** link "Ver todas as noticias" navega para `/news` **And** referencias das fontes visiveis em todos os cards **And** skeleton loading durante carregamento **And** secao carrega sem impactar o tempo do dashboard (< 3s total, NFR)

2. **Given** nenhuma noticia disponivel **When** o dashboard carrega **Then** secao Klarifeed exibe estado vazio discreto sem quebrar o layout

## Tasks / Subtasks

- [x] Task 1: Frontend - Criar componente KlarifeedSection (AC: #1, #2)
  - [x] 1.1 Criar `frontend/src/components/dashboard/KlarifeedSection.tsx`
  - [x] 1.2 Fetch `GET /api/v1/news?limit=4` com `apiRequest` + `useState/useEffect` com cancel flag
  - [x] 1.3 Card de capa: thumbnail, titulo (serif), theme, fonte(s), link para artigo
  - [x] 1.4 3 chamadas compactas: titulo, theme, fonte(s), link para artigo
  - [x] 1.5 Link "Ver todas" para `/news` no header da secao
  - [x] 1.6 Skeleton loading (1 grande + 3 pequenos)
  - [x] 1.7 Estado vazio discreto quando nenhuma noticia disponivel

- [x] Task 2: Frontend - Integrar KlarifeedSection no dashboard (AC: #1)
  - [x] 2.1 Importar e adicionar `<KlarifeedSection />` no `dashboard/page.tsx`
  - [x] 2.2 Posicionar entre o "Ecossistema de IAs" e o divider/Performance
  - [x] 2.3 Ocupar full-width (fora do grid de 3 colunas)

## Dev Notes

### Padrao de Data Fetching do Projeto

O projeto NAO usa TanStack Query. Usa `apiRequest()` de `lib/api-client.ts` com `useState + useEffect`:

```typescript
import { apiRequest } from "@/lib/api-client";

// apiRequest retorna payload.data diretamente
const data = await apiRequest<NewsListPayload>("/api/v1/news?limit=4");
```

### API Endpoint

```
GET /api/v1/news?limit=4
  Response.data: { items: NewsItem[], cursor_next: string | null }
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
  published_at: string;
  year: number;
  month: number;
  day: number;
  liked: boolean;
  like_count: number;
  title_references?: { source_name: string; source_logo: string | null; source_news_title: string; source_news_url: string; }[];
}
```

### Correlacao com Carteira — BLOQUEADA

A AC original menciona "correlacionadas com os ativos da carteira do usuario" mas Story 9-3 esta bloqueada (fonte de dados da carteira nao definida). Implementar com as noticias mais recentes (sem filtro de correlacao) ate que 9-3 seja desbloqueada.

### Layout no Dashboard

O dashboard usa grid `lg:grid-cols-3` para agents (2 cols) + sidebar (1 col). A secao Klarifeed deve ficar FORA desse grid, como secao full-width abaixo, antes do Performance.

```tsx
// Em dashboard/page.tsx, adicionar APOS o grid de agents/sidebar:
{/* ═══ KLARIFEED ═══ */}
<KlarifeedSection />

{/* ═══ GRADIENT DIVIDER ═══ */}
```

### Design da Secao

**Referencia**: Estilo editorial consistente com `/news` (Spectral serif para titulos, fontes como pills).

```
┌──────────────────────────────────────────────────┐
│ 📰 KLARIFEED                    Ver todas →      │
├──────────────────────────────────────────────────┤
│ ┌──────────────────────┬───────────────────────┐ │
│ │      THUMBNAIL       │ ECONOMIA              │ │
│ │                      │ Titulo Grande em      │ │
│ │                      │ Spectral Serif        │ │
│ │                      │ Fontes: [UOL] [Folha] │ │
│ └──────────────────────┴───────────────────────┘ │
│                                                  │
│ ┌──────────────┐ ┌──────────────┐ ┌────────────┐ │
│ │ CRYPTO       │ │ MACRO        │ │ FOREX      │ │
│ │ Titulo curto │ │ Titulo curto │ │ Titulo     │ │
│ │ [Reuters]    │ │ [Bloomberg]  │ │ [UOL]      │ │
│ └──────────────┘ └──────────────┘ └────────────┘ │
└──────────────────────────────────────────────────┘
```

### Componentes UI Disponiveis

Usar de `@/components/ui/`: Card, Skeleton, Button
Icones de `lucide-react`: Newspaper, ArrowRight
Tipo `NewsItem` de `@/hooks/use-feed` (reusar a interface)
Fonte `Spectral` de `next/font/google`

### Scope — O que NAO implementar

- **Correlacao com carteira** (Story 9-3 bloqueada)
- **Like no dashboard** — nao necessario aqui, redirecionar para artigo
- **Carregar mais** — apenas 4 noticias fixas

### Estrutura de Arquivos

```
frontend/src/
  components/dashboard/
    KlarifeedSection.tsx    # Componente da secao (novo)
  app/(auth)/dashboard/
    page.tsx                # Integrar KlarifeedSection (modificar)
```

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.6]
- [Source: _bmad-output/implementation-artifacts/9-4-frontend-pagina-dedicada-klarifeed.md]
- [Source: _bmad-output/implementation-artifacts/9-5-frontend-pagina-de-artigo-individual.md]
- [Source: frontend/src/app/(auth)/dashboard/page.tsx - Dashboard layout]
- [Source: frontend/src/hooks/use-feed.ts - NewsItem type]
- [Source: frontend/src/components/news/NewsCard.tsx - Card patterns]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- KlarifeedSection component with self-contained data fetching (GET /api/v1/news?limit=4)
- Featured card: horizontal layout with thumbnail left, title (Spectral serif), macrotheme label, source pills right
- 3 compact cards in 3-column grid: macrotheme label, title, source pills
- Section header matching dashboard style: Newspaper icon, "KLARIFEED" label, gradient divider, "Ver todas" link to /news
- Skeleton loading state (1 large + 3 small placeholders)
- Empty state: returns null (no visual break in dashboard)
- Integrated in dashboard/page.tsx between agent ecosystem grid and gradient divider
- TypeScript clean

### File List

- `frontend/src/components/dashboard/KlarifeedSection.tsx` (new)
- `frontend/src/app/(auth)/dashboard/page.tsx` (modified — added KlarifeedSection import and placement)
