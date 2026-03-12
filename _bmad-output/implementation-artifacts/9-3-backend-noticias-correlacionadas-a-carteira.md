# Story 9.3: Backend — Noticias Correlacionadas a Carteira

Status: blocked  <!-- aguardando definicao da fonte de dados de carteira do usuario -->

## Story

As a trader,
I want ver noticias correlacionadas com minha carteira no dashboard,
so that eu receba informacoes relevantes aos meus investimentos.

## Acceptance Criteria

1. **Given** um trader autenticado com ativos na carteira **When** o frontend chama `GET /api/v1/news/recommended` **Then** endpoint retorna ate 4 noticias (1 capa + 3 chamadas) do dia atual **And** logica de correlacao cruza macrotheme/theme das noticias com os setores/ativos da carteira do usuario **And** se nao houver correlacao suficiente, complementa com noticias mais recentes do dia **And** response inclui: id, title, slug, macrotheme, theme, thumbnail, published_at, year, month, day **And** primeira noticia e marcada como `featured: true` (capa)

2. **Given** um trader sem ativos na carteira **When** o endpoint e chamado **Then** retorna as 4 noticias mais recentes do dia sem correlacao

3. **Given** nenhuma noticia publicada no dia **When** o endpoint e chamado **Then** retorna as 4 noticias mais recentes disponiveis

## Tasks / Subtasks

- [ ] Task 1: Backend - Criar mapeamento ativo-para-tema e logica de correlacao (AC: #1)
  - [ ] 1.1 Criar constante `ASSET_THEME_MAP` em news_service.py mapeando mercados/ativos conhecidos para macrotheme/theme das noticias (ex: market "b3" -> macrotheme "equities", asset "PETR4" -> theme "petrobras")
  - [ ] 1.2 Metodo `_extract_user_themes(operations)` — recebe lista de operacoes do usuario, extrai set de (macrotheme, theme) usando o mapeamento
  - [ ] 1.3 Se mercado e "b3" -> macrotheme "equities"; se mercado contem "crypto" -> macrotheme "crypto"; se mercado contem "forex" -> macrotheme "forex"; default -> macrotheme "macro"

- [ ] Task 2: Backend - Metodo get_recommended_news no news_service.py (AC: #1, #2, #3)
  - [ ] 2.1 Metodo `get_recommended_news(user_id)` que busca operacoes do usuario via collection `operations`
  - [ ] 2.2 Extrair temas do usuario com `_extract_user_themes()`
  - [ ] 2.3 Buscar noticias do dia atual (today) com status "published", ordered by published_at DESC
  - [ ] 2.4 Se usuario tem temas: priorizar noticias cujo macrotheme/theme cruza com temas do usuario, completar ate 4 com noticias recentes
  - [ ] 2.5 Se usuario nao tem operacoes: retornar 4 noticias mais recentes do dia
  - [ ] 2.6 Se nenhuma noticia do dia: buscar 4 mais recentes disponiveis (sem filtro de data)
  - [ ] 2.7 Marcar primeira noticia com `featured: true`, demais com `featured: false`
  - [ ] 2.8 Incluir `liked` e `like_count` em cada item (reutilizar logica da story 9-2)

- [ ] Task 3: Backend - Adicionar endpoint GET /api/v1/news/recommended (AC: #1, #2, #3)
  - [ ] 3.1 `GET /api/v1/news/recommended` protegido com `Depends(get_current_user)`
  - [ ] 3.2 Chamar `service.get_recommended_news(user_id=user.uid)` e retornar com success_response
  - [ ] 3.3 IMPORTANTE: Registrar ANTES da rota `/{macrotheme}/...` para evitar conflito de path matching

- [ ] Task 4: Testes (AC: #1, #2, #3)
  - [ ] 4.1 Testes do mapeamento: mercado "b3" -> equities, crypto -> crypto, desconhecido -> macro
  - [ ] 4.2 Testes do get_recommended_news: usuario com operacoes correlaciona, sem operacoes retorna recentes, sem noticias do dia retorna recentes gerais
  - [ ] 4.3 Testes do featured: primeira noticia featured=true, demais featured=false
  - [ ] 4.4 Testes do router: endpoint retorna 200, autenticacao obrigatoria (401)

## Dev Notes

### Correlacao Carteira-Noticia

A correlacao cruza dados de duas collections Firestore:

**Collection `operations`** (carteira do usuario):
```python
# Campos relevantes:
{
    "user_id": "uid-1",
    "asset": "PETR4",       # ou "ativo"
    "market": "b3",         # ou "mercado" — normalizado lowercase
    ...
}
```
Ref: `dashboard_service.py` linhas 119-150 — `_normalize_operation()` normaliza `asset`/`ativo` para `asset` e `market`/`mercado` para `market`.

**Collection `news`** (noticias):
```python
{
    "macrotheme": "equities",   # ex: "equities", "crypto", "macro", "fixed-income"
    "theme": "b3",              # ex: "b3", "selic", "bitcoin", "petrobras"
    ...
}
```

### Mapeamento Mercado/Ativo -> Tema

Como nao existe mapeamento explicito no Firestore, criar constante no service:

```python
MARKET_TO_MACROTHEME = {
    "b3": "equities",
    "bovespa": "equities",
    "crypto": "crypto",
    "bitcoin": "crypto",
    "forex": "forex",
    "renda_fixa": "fixed-income",
    "tesouro": "fixed-income",
}
```

Logica:
1. Para cada operacao do usuario, extrair `market` (lowercase)
2. Mapear market -> macrotheme usando `MARKET_TO_MACROTHEME`
3. Se market nao mapeado, usar "macro" como fallback
4. Coletar set de macrothemes do usuario
5. Buscar noticias do dia cujo `macrotheme` esta no set do usuario
6. Completar ate 4 com noticias recentes se necessario

### Query de Operacoes do Usuario

Reutilizar padrao do `dashboard_service.py`:
```python
ops = [doc.to_dict() for doc in self.db.collection("operations").where("user_id", "==", user_id).stream()]
```

### Busca de Noticias do Dia

```python
from datetime import date
today = date.today()
query = (
    self.db.collection("news")
    .where("status", "==", "published")
    .where("year", "==", today.year)
    .where("month", "==", today.month)
    .where("day", "==", today.day)
    .order_by("published_at", direction=firestore.Query.DESCENDING)
    .limit(20)  # buscar mais que 4 para permitir filtragem por correlacao
)
```

### Algoritmo de Selecao

1. Buscar ate 20 noticias do dia
2. Se usuario tem temas: separar correlacionadas (macrotheme match) e nao-correlacionadas
3. Preencher resultado: primeiro correlacionadas, depois nao-correlacionadas, ate 4
4. Se nenhuma noticia do dia: repetir busca sem filtro de data (limit 4)
5. Marcar items[0] como `featured: true`

### Rota — Cuidado com Path Matching

A rota `GET /api/v1/news/recommended` DEVE ser registrada ANTES de `GET /api/v1/news/{macrotheme}/{year}/{month}/{day}/{slug}` no router. Caso contrario, FastAPI interpreta "recommended" como valor do path param `macrotheme`.

**Solucao**: Mover a definicao do endpoint `recommended` para ANTES da rota de detalhe no `news_router.py`.

### Patterns do Projeto a Seguir

- Auth: `Depends(get_current_user)` — mesmo padrao das stories 9-1 e 9-2
- Response: `success_response(data, request_id=request_id)`
- Service: Estender `NewsService` existente com novo metodo `get_recommended_news()`
- Likes: Reutilizar `_check_user_liked()` e `like_count` da story 9-2

### Scope — O que NAO implementar nesta story

- **Frontend** da secao Klarifeed no dashboard (Story 9.6)
- **Cache** de recomendacoes (otimizacao futura)
- **Machine learning** para correlacao (usar mapeamento simples por macrotheme)
- **Personalizacao** baseada em historico de leitura (fora do escopo)

### Project Structure Notes

- `backend/app/services/news_service.py` (modificar — adicionar MARKET_TO_MACROTHEME, _extract_user_themes, get_recommended_news)
- `backend/app/api/v1/news_router.py` (modificar — adicionar GET /recommended ANTES da rota de detalhe)
- `backend/tests/services/test_news_service.py` (modificar — adicionar testes de correlacao e recommended)
- `backend/tests/api/test_news_router.py` (modificar — adicionar testes do endpoint recommended)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.3]
- [Source: _bmad-output/planning-artifacts/prd.md#FR57 - Dashboard Klarifeed capa + chamadas]
- [Source: _bmad-output/planning-artifacts/prd.md#FR60 - Correlacao carteira-noticia]
- [Source: _bmad-output/implementation-artifacts/9-1-backend-api-de-noticias-e-paginacao.md]
- [Source: _bmad-output/implementation-artifacts/9-2-backend-like-em-noticias.md]
- [Source: backend/app/services/dashboard_service.py - Operations query pattern]
- [Source: backend/app/services/news_service.py - NewsService existente]

## Dev Agent Record

### Agent Model Used

{{agent_model_name_version}}

### Debug Log References

### Completion Notes List

### File List
