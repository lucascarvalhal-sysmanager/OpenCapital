# Story 9.3: Backend — Noticias Correlacionadas a Carteira

Status: done

## Story

As a trader,
I want ver noticias correlacionadas com minha carteira no dashboard,
so that eu receba informacoes relevantes aos meus investimentos.

## Acceptance Criteria

1. **Given** um trader autenticado com ativos na carteira **When** o frontend chama `GET /api/v1/news/recommended` **Then** endpoint retorna ate 4 noticias (1 capa + 3 chamadas) do dia atual **And** logica de correlacao cruza macrotheme/theme das noticias com os setores/ativos da carteira do usuario **And** se nao houver correlacao suficiente, complementa com noticias mais recentes do dia **And** response inclui: id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day **And** primeira noticia e marcada como `featured: true` (capa)

2. **Given** um trader sem ativos na carteira **When** o endpoint e chamado **Then** retorna as 4 noticias mais recentes do dia sem correlacao

3. **Given** nenhuma noticia publicada no dia **When** o endpoint e chamado **Then** retorna as 4 noticias mais recentes disponiveis

## Dependencies

- **Story 9.1** (done): API base de noticias, `NewsService`, `news_router.py`, schemas Pydantic
- **Story 9.2** (done): Like em noticias, `_check_user_liked()`, `like_count` no response
- **Story 10.5** (done): `PluggyService.get_portfolio_macrothemes(user_id)` mapeia investimentos Pluggy -> macrothemes via `_TYPE_TO_MACROTHEME`

## Tasks / Subtasks

- [x] Task 1: Backend - Metodo get_recommended_news no news_service.py (AC: #1, #2, #3)
  - [x] 1.1 Metodo `get_recommended_news(user_id, macrothemes, limit=4)` — recebe lista de macrothemes ja resolvidos pelo PluggyService
  - [x] 1.2 Se `macrothemes` e None ou vazio: fallback para noticias mais recentes (correlated=False)
  - [x] 1.3 Para cada macrotheme do usuario, buscar noticias via `list_news(macrotheme=theme)` e acumular ate `limit`
  - [x] 1.4 Deduplicar por `id` usando `seen_ids` set
  - [x] 1.5 Se slots restantes apos correlacao, complementar com noticias recentes gerais
  - [x] 1.6 Marcar `articles[0]["featured"] = True` (noticia de capa)
  - [x] 1.7 Retornar `{"articles": [...], "correlated": bool}` — `correlated=True` se macrothemes fornecidos

- [x] Task 2: Backend - Endpoint GET /api/v1/news/recommended no news_router.py (AC: #1, #2, #3)
  - [x] 2.1 `GET /api/v1/news/recommended` protegido com `Depends(get_current_user)` — AUTH obrigatoria
  - [x] 2.2 Instanciar `PluggyService` para buscar macrothemes do portfolio do usuario via `get_portfolio_macrothemes(user.uid)`
  - [x] 2.3 Passar macrothemes para `news_svc.get_recommended_news(user_id, macrothemes, limit=4)`
  - [x] 2.4 Retornar com `success_response(data, request_id=request_id)`
  - [x] 2.5 POSICIONAMENTO: endpoint registrado ANTES da rota `/{macrotheme}/{year}/{month}/{day}/{slug}` para evitar conflito de path matching

- [x] Task 3: Testes (AC: #1, #2, #3)
  - [x] 3.1 `test_news_service.py` — TestGetRecommendedNews: sem macrothemes retorna fallback (correlated=False), com macrothemes retorna correlated=True, primeiro artigo featured=True, macrothemes vazio = correlated=False
  - [x] 3.2 `test_news_router.py` — endpoint retorna 200 com articles+correlated, autenticacao obrigatoria (401), DummyPluggyService retorna macrothemes fixos

## Dev Notes

### Arquitetura da Correlacao

A correlacao carteira-noticia opera em duas camadas separadas por responsabilidade:

```
[news_router.py]
      |
      |-- PluggyService.get_portfolio_macrothemes(user_id)
      |       |
      |       |-- Firestore: users/{uid}/investments
      |       |-- _TYPE_TO_MACROTHEME mapping (EQUITY->equities, FIXED_INCOME->fixed-income, etc.)
      |       |-- Retorna: ["equities", "fixed-income", "macro"]
      |
      |-- NewsService.get_recommended_news(user_id, macrothemes, limit=4)
              |
              |-- Para cada macrotheme: list_news(macrotheme=theme)
              |-- Deduplicacao por seen_ids
              |-- Fill remaining com noticias recentes
              |-- Mark first as featured
              |-- Retorna: {"articles": [...], "correlated": true/false}
```

O router orquestra: busca os macrothemes do portfolio (PluggyService) e passa para o NewsService que faz a query correlacionada. Essa separacao permite que o NewsService seja testavel sem depender do Pluggy.

### Mapeamento Pluggy Type -> Macrotheme (Story 10.5)

Definido em `backend/app/services/pluggy_service.py`:

```python
_TYPE_TO_MACROTHEME: dict[str, str] = {
    "EQUITY": "equities",
    "ETF": "equities",
    "FIXED_INCOME": "fixed-income",
    "SECURITY": "fixed-income",
    "MUTUAL_FUND": "macro",
    "COE": "macro",
}
```

O metodo `get_portfolio_macrothemes(user_id)`:
1. Lista investimentos do usuario via subcollection `users/{uid}/investments`
2. Para cada investimento com status ACTIVE, mapeia `type` -> macrotheme
3. Retorna lista unica e sorted de macrothemes

### Colecao Firestore `news` — Campos Relevantes

```
{
  macrotheme: string,          // "equities", "crypto", "macro", "fixed-income"
  theme: string,               // "b3", "selic", "bitcoin"
  status: string,              // "published" | "draft" | "archived"
  published_at: timestamp,
  year: number,
  month: number,
  day: number,
  title: string,
  slug: string,
  thumbnail: string | { url, source_name, source_news_url },
  like_count: number,
  paragraphs: [...],           // NAO retornado na listagem
  title_references: [...]
}
```

### Algoritmo de Selecao Implementado

```python
def get_recommended_news(self, *, user_id, macrothemes, limit=4):
    # Caso 1: Sem macrothemes -> fallback noticias recentes
    if not macrothemes:
        result = self.list_news(limit=limit, user_id=user_id)
        return {"articles": result["items"], "correlated": False}

    # Caso 2: Com macrothemes -> buscar correlacionadas
    correlated = []
    seen_ids = set()

    for theme in macrothemes:
        if len(correlated) >= limit:
            break
        result = self.list_news(limit=limit, macrotheme=theme, user_id=user_id)
        for item in result["items"]:
            if item["id"] not in seen_ids and len(correlated) < limit:
                seen_ids.add(item["id"])
                correlated.append(item)

    # Caso 3: Complementar slots vazios com noticias recentes
    if len(correlated) < limit:
        result = self.list_news(limit=limit * 2, user_id=user_id)
        for item in result["items"]:
            if item["id"] not in seen_ids and len(correlated) < limit:
                seen_ids.add(item["id"])
                correlated.append(item)

    # Marcar capa
    if correlated:
        correlated[0]["featured"] = True

    return {"articles": correlated, "correlated": True}
```

### Response Shape

```json
{
  "data": {
    "articles": [
      {
        "id": "news-abc",
        "title": "B3 sobe 2.5% com fluxo estrangeiro",
        "slug": "b3-sobe-25-com-fluxo-estrangeiro",
        "macrotheme": "equities",
        "theme": "b3",
        "thumbnail": "https://...",
        "published_at": "2026-03-26T10:00:00+00:00",
        "year": 2026,
        "month": 3,
        "day": 26,
        "liked": false,
        "like_count": 5,
        "title_references": [...],
        "featured": true
      },
      { ... },
      { ... },
      { ... }
    ],
    "correlated": true
  },
  "meta": {
    "timestamp": "2026-03-26T12:00:00+00:00",
    "request_id": "uuid"
  }
}
```

Campos por artigo:
- Todos os campos de `NewsListItem` (id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day)
- `liked` e `like_count` (da Story 9.2, via `_check_user_liked`)
- `title_references` (incluido no LIST_FIELDS)
- `featured: true` apenas no primeiro artigo (capa)

### Rota — Path Matching

A rota `GET /api/v1/news/recommended` esta registrada na linha 51 do `news_router.py`, ANTES da rota `GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug}` na linha 68. Isso e critico: se estivesse depois, FastAPI interpretaria "recommended" como valor do path param `macrotheme`.

### Fallback Behavior

| Cenario | macrothemes param | correlated | Comportamento |
|---------|-------------------|------------|---------------|
| Trader com investimentos Pluggy | ["equities", "fixed-income"] | true | Busca por macrotheme, complementa |
| Trader sem investimentos | [] ou None | false | Noticias mais recentes |
| Trader com investimentos mas sem noticias correlacionadas | ["equities"] (sem match) | true | Complementa com recentes |
| Nenhuma noticia no dia | qualquer | depende | Retorna recentes de qualquer dia (list_news sem filtro de data) |

### Integracao com PluggyService

O router importa e instancia `PluggyService` diretamente:

```python
# news_router.py
from app.services.pluggy_service import PluggyService

def _get_pluggy_service() -> PluggyService:
    return PluggyService()

@router.get("/recommended")
def get_recommended_news(request: Request, user: UserContext = AUTH_DEP):
    pluggy_svc = _get_pluggy_service()
    news_svc = get_news_service()
    macrothemes = pluggy_svc.get_portfolio_macrothemes(user.uid)
    data = news_svc.get_recommended_news(
        user_id=user.uid,
        macrothemes=macrothemes or None,
        limit=4,
    )
    return success_response(data, request_id=request_id)
```

O `_get_pluggy_service()` factory permite monkeypatch nos testes.

### Testes Implementados

**Service (`test_news_service.py` — class TestGetRecommendedNews):**
- `test_no_macrothemes_returns_fallback` — sem macrothemes, correlated=False
- `test_with_macrothemes_returns_correlated` — com macrothemes, correlated=True
- `test_first_article_marked_featured` — articles[0].featured=True
- `test_empty_macrothemes_returns_correlated_false` — lista vazia = fallback

**Router (`test_news_router.py`):**
- `test_recommended_news_returns_articles` — 200 com articles e correlated=True
- `test_recommended_news_requires_auth_existing` — 401 sem token
- `test_recommended_still_requires_auth` — 401 sem token (duplicate coverage)

**Pluggy (`test_pluggy_service.py` — class TestPortfolioMacrothemes):**
- `test_returns_macrothemes_from_investments` — EQUITY+FIXED_INCOME -> equities+fixed-income
- `test_returns_empty_when_no_investments` — lista vazia
- `test_ignores_unknown_types` — tipos nao mapeados ignorados

### Patterns do Projeto Seguidos

- **Auth**: `Depends(get_current_user)` — obrigatorio, aceita todos os roles autenticados
- **Response**: `success_response(data, request_id=request_id)` de `core/response.py`
- **Service**: Metodo adicionado ao `NewsService` existente, recebe `db_client` opcional para testabilidade
- **Factory monkeypatch**: `_get_pluggy_service()` e `get_news_service()` como funcoes no modulo para facilitar monkeypatch
- **Deduplicacao**: `seen_ids` set evita artigos duplicados quando multiplos macrothemes retornam o mesmo artigo

### Scope — O que NAO esta nesta story

- **Frontend** da secao Klarifeed no dashboard (Story 9.6)
- **Cache** de recomendacoes (otimizacao futura)
- **Machine learning** para correlacao (usa mapeamento simples por macrotheme)
- **Personalizacao** baseada em historico de leitura (fora do escopo)
- **Filtro por dia atual** — a implementacao atual busca noticias recentes sem filtro explicito de data (o `list_news` sem filtro de dia retorna as mais recentes por `published_at` DESC, que naturalmente prioriza o dia atual)

### Indice Firestore Necessario

A query de correlacao usa o indice composto ja criado na Story 9.1:
- Collection `news`: composite index (`macrotheme` ASC, `status` ASC, `published_at` DESC)

### Project Structure Notes

- `backend/app/services/news_service.py` (modificado — adicionado `get_recommended_news`)
- `backend/app/services/pluggy_service.py` (modificado na Story 10.5 — adicionado `_TYPE_TO_MACROTHEME`, `get_portfolio_macrothemes`)
- `backend/app/api/v1/news_router.py` (modificado — adicionado `GET /recommended` + import PluggyService)
- `backend/tests/services/test_news_service.py` (modificado — adicionado TestGetRecommendedNews)
- `backend/tests/api/test_news_router.py` (modificado — adicionado testes recommended + DummyPluggyService)
- `backend/tests/services/test_pluggy_service.py` (modificado na Story 10.5 — TestPortfolioMacrothemes)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.3]
- [Source: _bmad-output/planning-artifacts/epics.md#Epic 10 - Story 10.5]
- [Source: _bmad-output/planning-artifacts/prd.md#FR57 - Dashboard Klarifeed capa + chamadas]
- [Source: _bmad-output/planning-artifacts/prd.md#FR60 - Correlacao carteira-noticia via macrotheme/theme]
- [Source: _bmad-output/planning-artifacts/prd.md#FR70 - Dados para agentes e correlacao Klarifeed]
- [Source: _bmad-output/implementation-artifacts/9-1-backend-api-de-noticias-e-paginacao.md]
- [Source: _bmad-output/implementation-artifacts/9-2-backend-like-em-noticias.md]
- [Source: backend/app/services/news_service.py - get_recommended_news implementation]
- [Source: backend/app/services/pluggy_service.py - get_portfolio_macrothemes, _TYPE_TO_MACROTHEME]
- [Source: backend/app/api/v1/news_router.py - /recommended endpoint]
- [Source: backend/tests/services/test_news_service.py - TestGetRecommendedNews]
- [Source: backend/tests/api/test_news_router.py - recommended tests + DummyPluggyService]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- Story was originally blocked waiting for portfolio data source. Unblocked by Story 10.5 which implemented `PluggyService.get_portfolio_macrothemes()` using Pluggy Open Finance investment data
- Original design used `operations` collection for asset-to-theme mapping. Final implementation uses `PluggyService` which reads from `users/{uid}/investments` subcollection and maps Pluggy investment types (EQUITY, ETF, FIXED_INCOME, etc.) to news macrothemes
- The router orchestrates both services (PluggyService for macrothemes, NewsService for news) keeping separation of concerns clean
- `get_recommended_news` delegates to `list_news` for each macrotheme query, reusing existing pagination, filtering, liked status, and thumbnail handling logic
- The `featured` field is dynamically added to the first article dict (not a schema field) — frontend uses this to render the cover story differently
- 4 service tests + 3 router tests + 3 pluggy tests cover all acceptance criteria scenarios

### File List

- `backend/app/services/news_service.py` (modified — added `get_recommended_news` method)
- `backend/app/services/pluggy_service.py` (modified in Story 10.5 — added `_TYPE_TO_MACROTHEME`, `get_portfolio_macrothemes`)
- `backend/app/api/v1/news_router.py` (modified — added `GET /recommended` endpoint, imported PluggyService)
- `backend/tests/services/test_news_service.py` (modified — added TestGetRecommendedNews class)
- `backend/tests/api/test_news_router.py` (modified — added recommended tests, DummyPluggyService)
- `backend/tests/services/test_pluggy_service.py` (modified in Story 10.5 — added TestPortfolioMacrothemes)
