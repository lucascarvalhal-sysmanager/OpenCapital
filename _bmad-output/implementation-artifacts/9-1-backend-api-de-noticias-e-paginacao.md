# Story 9.1: Backend — API de Noticias e Paginacao

Status: review

## Story

As a plataforma,
I want endpoints REST para listar e detalhar noticias da colecao `news` do Firestore,
so that o frontend consuma noticias de forma paginada e performatica.

## Acceptance Criteria

1. **Given** a colecao `news` no Firestore com documentos publicados (status: "published") **When** o frontend chama `GET /api/v1/news` **Then** endpoint retorna lista paginada de noticias ordenadas por `published_at` desc **And** paginacao por cursor (campo `published_at`) para suportar volume alto **And** parametros opcionais: `macrotheme`, `day`, `month`, `year`, `limit` (default 20, max 50) **And** response inclui para cada noticia: id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day **And** response NAO inclui paragraphs (otimizacao — corpo carregado apenas no detalhe) **And** response wrapper padronizado `{data, meta}` com meta contendo cursor para proxima pagina

2. **Given** um slug e parametros de rota validos **When** o frontend chama `GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug}` **Then** endpoint retorna noticia completa: title, slug, macrotheme, theme, paragraphs (com references), thumbnail, title_references, published_at, type, createdAt **And** retorna 404 se noticia nao encontrada ou status != "published"

3. **Given** um usuario autenticado **When** qualquer endpoint de news e chamado **Then** autenticacao e verificada via Firebase Auth token **And** usuario nao autenticado recebe 401

## Tasks / Subtasks

- [x] Task 1: Backend - Criar news_service.py (AC: #1, #2)
  - [x] 1.1 Criar NewsService com `__init__(self, db_client=None)` seguindo padrao existente
  - [x] 1.2 Metodo list_news(limit, cursor, macrotheme, day, month, year) — query Firestore `news` collection onde status="published", ordered by published_at DESC, cursor-based pagination
  - [x] 1.3 Response da listagem: excluir campo `paragraphs` de cada doc (otimizacao). Retornar: id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day
  - [x] 1.4 Cursor: usar `published_at` do ultimo item como cursor_next. Se cursor fornecido, filtrar `published_at < cursor`
  - [x] 1.5 Filtros opcionais: macrotheme (where), year/month/day (where)
  - [x] 1.6 Metodo get_news_by_route(macrotheme, year, month, day, slug) — busca noticia unica por campos de rota
  - [x] 1.7 Retornar noticia completa com paragraphs, title_references, etc. Retornar None se nao encontrada ou status != "published"

- [x] Task 2: Backend - Criar news_router.py (AC: #1, #2, #3)
  - [x] 2.1 GET /api/v1/news com query params: limit (default 20, max 50), cursor (optional), macrotheme (optional), day/month/year (optional)
  - [x] 2.2 Response inclui `cursor_next` no meta (ou null se ultima pagina)
  - [x] 2.3 GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug} retorna noticia completa ou 404
  - [x] 2.4 Proteger ambos com `Depends(get_current_user)` — aceita todos os roles autenticados
  - [x] 2.5 Criar schemas Pydantic em backend/app/schemas/news.py
  - [x] 2.6 Registrar router em main.py

- [x] Task 3: Testes (AC: #1, #2, #3)
  - [x] 3.1 Testes unitarios do news_service: listagem vazia, listagem com filtros, paginacao cursor, detalhe por rota, noticia nao publicada retorna None
  - [x] 3.2 Testes do router: autenticacao obrigatoria (401), listagem default, listagem com filtros, detalhe 200, detalhe 404, cursor pagination

## Dev Notes

### Colecao Firestore `news`

Documentos ja existem no Firestore, populados por sistema externo de IA. Campos do documento:

```
{
  title: string,
  slug: string,
  macrotheme: string,          // ex: "macro", "equities", "crypto", "fixed-income"
  theme: string,               // ex: "b3", "selic", "bitcoin"
  paragraphs: [                // array de objetos
    {
      text: string,
      references: [
        { source_name: string, source_logo: string, link: string, title: string }
      ]
    }
  ],
  thumbnail: string,           // URL da imagem de capa
  title_references: [          // referencias do titulo
    { source_name: string, source_logo: string, link: string, title: string }
  ],
  status: string,              // "published" | "draft" | "archived"
  published_at: timestamp,     // Firestore Timestamp
  created_at: timestamp,
  type: string,                // tipo do artigo
  year: number,                // ex: 2026
  month: number,               // ex: 3
  day: number                  // ex: 11
}
```

**IMPORTANTE**: Os campos `year`, `month`, `day` ja existem como campos separados nos documentos (nao precisam ser extraidos de `published_at`). Usar esses campos para filtros e rota.

### Paginacao por Cursor

**Nao usar offset/page** — usar cursor-based pagination no `published_at`:
1. Primeira pagina: query sem cursor, limit N
2. Proximas paginas: query com `published_at < cursor_value`, limit N
3. `cursor_next` no response meta = `published_at` do ultimo item retornado (ISO string)
4. Se retornou menos que `limit` itens, `cursor_next = null` (ultima pagina)

Exemplo Firestore query:
```python
query = self.db.collection("news").where("status", "==", "published").order_by("published_at", direction=firestore.Query.DESCENDING)
if cursor:
    query = query.where("published_at", "<", cursor_datetime)
query = query.limit(limit)
```

### Rota de Detalhe

A rota `GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug}` usa path params para matching direto com os campos do documento. Query:
```python
query = (
    self.db.collection("news")
    .where("macrotheme", "==", macrotheme)
    .where("year", "==", year)
    .where("month", "==", month)
    .where("day", "==", day)
    .where("slug", "==", slug)
    .where("status", "==", "published")
    .limit(1)
)
```

### Performance

- NFR: Listagem < 2s, detalhe < 1.5s
- Excluir `paragraphs` da listagem (campo grande, desnecessario para cards)
- Cursor pagination evita scan de offset
- Indices Firestore compostos necessarios (adicionar ao firestore.indexes.json se aplicavel)

### Patterns do Projeto a Seguir

**Backend:**
- Router: seguir `education_router.py` — usar `require_role("trader")` (aceita qualquer role autenticado), `success_response(data, request_id=request_id)`
- Service: seguir `admin_metrics_service.py` — `self.db = db_client or firestore.client(app=get_firebase_app())`
- Response: `success_response(data, request_id=request_id)` de `core/response.py`
- Schemas: criar em `backend/app/schemas/news.py` com Pydantic BaseModel
- Registrar em `main.py`: `from app.api.v1 import news_router` + `app.include_router(news_router.router)`
- Para cursor no meta, pode retornar como campo extra no dict: `{"items": [...], "cursor_next": "..."}` e deixar o success_response wrappear

**Autenticacao:**
- `require_role("trader")` aceita TODOS os roles autenticados (trader, operador, admin, suporte)
- Verificar: o `require_role` pode aceitar qualquer role? Se nao, talvez precise de um `get_current_user` simples sem filtro de role
- Alternativa: usar `get_current_user` de `deps.py` se existir, que valida token sem filtrar role

### Schemas Pydantic

```python
class NewsReference(BaseModel):
    source_name: str
    source_logo: str | None = None
    link: str
    title: str

class NewsParagraph(BaseModel):
    text: str
    references: list[NewsReference] = []

class NewsListItem(BaseModel):
    id: str
    title: str
    slug: str
    macrotheme: str
    theme: str
    thumbnail: str | None = None
    published_at: str
    year: int
    month: int
    day: int

class NewsDetail(NewsListItem):
    paragraphs: list[NewsParagraph] = []
    title_references: list[NewsReference] = []
    type: str | None = None
    created_at: str | None = None

class NewsListResponse(BaseModel):
    items: list[NewsListItem]
    cursor_next: str | None = None
```

### Indices Firestore Necessarios

Adicionar ao `firebase/firestore.indexes.json` se aplicavel:
- Collection `news`: composite index (`status` ASC, `published_at` DESC)
- Collection `news`: composite index (`macrotheme` ASC, `status` ASC, `published_at` DESC)

### Scope — O que NAO implementar nesta story

- **Like/unlike** (Story 9.2)
- **Noticias correlacionadas/recommended** (Story 9.3)
- **Frontend** (Stories 9.4, 9.5, 9.6)
- Campo `liked` no response (adicionado na Story 9.2)
- Campo `like_count` no response (adicionado na Story 9.2)

### Project Structure Notes

- Backend router: `backend/app/api/v1/news_router.py` (novo)
- Backend service: `backend/app/services/news_service.py` (novo)
- Backend schemas: `backend/app/schemas/news.py` (novo)
- Backend main.py: registrar news_router
- Nenhum conflito com estrutura existente — path `/api/v1/news` e novo

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.1]
- [Source: _bmad-output/planning-artifacts/prd.md#FR55 - Klarifeed artigos com referencias]
- [Source: _bmad-output/planning-artifacts/prd.md#FR58 - Pagina dedicada Klarifeed]
- [Source: _bmad-output/planning-artifacts/prd.md#FR61 - Klarifeed autenticado fase 1]
- [Source: _bmad-output/planning-artifacts/prd.md#Integration Requirements - colecao news]
- [Source: backend/app/api/v1/education_router.py - Router pattern]
- [Source: backend/app/services/admin_metrics_service.py - Service pattern]
- [Source: backend/app/core/response.py - Response wrapper]
- [Source: backend/app/api/deps.py - require_role, get_current_user]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- Used `Depends(get_current_user)` instead of `require_role("trader")` since news endpoints should be accessible to all authenticated roles (trader, admin, operador, suporte)
- Cursor-based pagination uses `published_at` ISO string as cursor value
- List endpoint excludes `paragraphs` field for optimization (only loaded on detail)
- Timestamp serialization handles both Firestore `.isoformat()` and `.timestamp()` patterns
- 19 tests: 11 service tests + 7 router tests + 1 response structure test — all passing

### File List

- `backend/app/schemas/news.py` (new)
- `backend/app/services/news_service.py` (new)
- `backend/app/api/v1/news_router.py` (new)
- `backend/app/main.py` (modified — registered news_router)
- `backend/tests/services/test_news_service.py` (new)
- `backend/tests/api/test_news_router.py` (new)
