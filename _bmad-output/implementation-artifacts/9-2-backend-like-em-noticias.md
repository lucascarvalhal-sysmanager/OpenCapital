# Story 9.2: Backend — Like em Noticias

Status: review

## Story

As a trader,
I want dar like em noticias para validar a qualidade do conteudo,
so that a plataforma saiba quais noticias sao mais relevantes para os usuarios.

## Acceptance Criteria

1. **Given** um trader autenticado visualizando uma noticia **When** o trader chama `POST /api/v1/news/{newsId}/like` **Then** like e registrado em subcollection `news/{newsId}/likes/{userId}` no Firestore **And** contador de likes da noticia e incrementado atomicamente **And** response confirma o like com status 201

2. **Given** um trader que ja deu like na noticia **When** o trader chama `POST /api/v1/news/{newsId}/like` novamente **Then** like e removido (toggle) e contador decrementado **And** response confirma a remocao com status 200

3. **Given** um trader autenticado visualizando uma lista de noticias **When** o frontend chama `GET /api/v1/news` ou detalhe **Then** response inclui campo `liked: true/false` indicando se o usuario atual deu like **And** response inclui campo `like_count: int` com total de likes

## Tasks / Subtasks

- [x] Task 1: Backend - Estender news_service.py com metodos de like (AC: #1, #2)
  - [x] 1.1 Metodo `toggle_like(news_id, user_id)` — verifica se like existe em `news/{newsId}/likes/{userId}`, se sim remove (toggle off), se nao cria (toggle on)
  - [x] 1.2 Ao criar like: setar doc em subcollection `news/{newsId}/likes/{userId}` com `{liked_at: SERVER_TIMESTAMP}` e incrementar `like_count` no doc pai com `firestore.Increment(1)`
  - [x] 1.3 Ao remover like: deletar doc da subcollection e decrementar `like_count` com `firestore.Increment(-1)`
  - [x] 1.4 Retornar `{"liked": true/false, "like_count": int}` apos toggle
  - [x] 1.5 Validar que a noticia existe e esta publicada antes de permitir like (404 se nao encontrada)

- [x] Task 2: Backend - Estender news_service.py para incluir liked/like_count nos responses (AC: #3)
  - [x] 2.1 Metodo auxiliar `_check_user_liked(news_id, user_id)` — verifica se doc existe em subcollection
  - [x] 2.2 Modificar `list_news()` para aceitar parametro opcional `user_id` e incluir `liked` e `like_count` em cada item
  - [x] 2.3 Modificar `get_news_by_route()` para aceitar parametro opcional `user_id` e incluir `liked` e `like_count` no resultado

- [x] Task 3: Backend - Adicionar endpoint de like no news_router.py (AC: #1, #2)
  - [x] 3.1 `POST /api/v1/news/{news_id}/like` — toggle like, retorna 201 (liked) ou 200 (unliked)
  - [x] 3.2 Proteger com `Depends(get_current_user)`, extrair `user.uid`
  - [x] 3.3 Atualizar endpoints existentes (list_news, get_news_detail) para passar `user_id=user.uid` ao service

- [x] Task 4: Backend - Atualizar schemas (AC: #1, #2, #3)
  - [x] 4.1 Adicionar `liked: bool` e `like_count: int` ao `NewsListItem` e `NewsDetail`
  - [x] 4.2 Criar schema `LikeResponse` com `liked: bool` e `like_count: int`

- [x] Task 5: Testes (AC: #1, #2, #3)
  - [x] 5.1 Testes do toggle_like: like cria doc + incrementa, unlike remove doc + decrementa, noticia inexistente retorna 404
  - [x] 5.2 Testes do list_news com liked: verifica `liked: true` para usuario que deu like, `liked: false` para usuario que nao deu
  - [x] 5.3 Testes do get_news_by_route com liked: mesma logica
  - [x] 5.4 Testes do router: POST toggle like 201/200, autenticacao obrigatoria (401), noticia inexistente (404)

## Dev Notes

### Subcollection Pattern — `news/{newsId}/likes/{userId}`

Usar subcollection do Firestore para armazenar likes individuais. Cada like e um documento com ID = userId:

```python
# Referencia ao doc de like
like_ref = self.db.collection("news").document(news_id).collection("likes").document(user_id)

# Verificar se existe
like_doc = like_ref.get()
if like_doc.exists:
    # Unlike: remover doc + decrementar contador
    like_ref.delete()
    news_ref.update({"like_count": firestore.Increment(-1)})
else:
    # Like: criar doc + incrementar contador
    like_ref.set({"liked_at": firestore.SERVER_TIMESTAMP})
    news_ref.update({"like_count": firestore.Increment(1)})
```

### Incremento Atomico

Usar `firestore.Increment(n)` para operacao atomica no campo `like_count` do documento da noticia:

```python
from firebase_admin import firestore

news_ref = self.db.collection("news").document(news_id)
news_ref.update({"like_count": firestore.Increment(1)})   # +1
news_ref.update({"like_count": firestore.Increment(-1)})  # -1
```

**IMPORTANTE**: O campo `like_count` pode nao existir inicialmente nos documentos `news`. O `firestore.Increment` cria o campo com valor 0 + increment se nao existir. Tratar `like_count` como `data.get("like_count", 0)` ao ler.

### Verificacao de Like do Usuario na Listagem

Para `list_news()` e `get_news_by_route()`, verificar se o usuario atual deu like em cada noticia:

```python
def _check_user_liked(self, news_id: str, user_id: str) -> bool:
    like_ref = self.db.collection("news").document(news_id).collection("likes").document(user_id)
    return like_ref.get().exists
```

**Consideracao de Performance**: Na listagem, isso gera N queries extras (1 por noticia). Com limit max de 50, sao no maximo 50 queries de subcollection — aceitavel para Firestore. Se performance se tornar problema, considerar batch get ou denormalizacao futura (fora do escopo desta story).

### Modificacao dos Endpoints Existentes (story 9-1)

Os endpoints `list_news` e `get_news_detail` da story 9-1 precisam ser ESTENDIDOS (nao reescritos):

**Router** — Passar `user_id=user.uid` para os metodos do service:
```python
data = service.list_news(limit=limit, cursor=cursor, ..., user_id=user.uid)
```

**Service `list_news()`** — Adicionar campos em cada item:
```python
item["like_count"] = data.get("like_count", 0)
item["liked"] = self._check_user_liked(doc.id, user_id) if user_id else False
```

**Service `get_news_by_route()`** — Adicionar campos no resultado:
```python
result["like_count"] = data.get("like_count", 0)
result["liked"] = self._check_user_liked(doc.id, user_id) if user_id else False
```

### Patterns do Projeto a Seguir

**Subcollection**: Mesmo padrao de `users/{user_id}/xp_events` em `gamification_service.py`:
```python
self.db.collection(f"users/{user_id}/xp_events").document()
```

**Service init**: Manter `self.db = db_client or firestore.client(app=get_firebase_app())`

**Auth**: Usar `Depends(get_current_user)` — `user.uid` para identificar o trader (mesmo padrao da story 9-1)

**Response**: `success_response(data, request_id=request_id)` com status_code adequado:
- 201 para like criado
- 200 para like removido
- 404 para noticia nao encontrada

**Toggle pattern**: Endpoint unico `POST /like` que faz toggle (cria ou remove) — nao precisa de DELETE separado

### Schemas Atualizados

```python
# Adicionar aos schemas existentes em news.py
class NewsListItem(BaseModel):
    # campos existentes...
    liked: bool = False
    like_count: int = 0

class LikeResponse(BaseModel):
    liked: bool
    like_count: int
```

### Validacao da Noticia

Antes de permitir like, verificar que:
1. Documento `news/{newsId}` existe
2. Campo `status` == "published"

Se nao atender, retornar 404 com code `NEWS_NOT_FOUND` (mesmo padrao da story 9-1).

### Scope — O que NAO implementar nesta story

- **Frontend** de likes (Stories 9.4, 9.5)
- **Contagem de likes por periodo** (analytics — nao previsto)
- **Rate limiting** de likes (prevencao de spam — considerar futuramente)
- **Notificacoes** de likes (nao previsto)

### Project Structure Notes

- `backend/app/services/news_service.py` (modificar — adicionar toggle_like, _check_user_liked, estender list_news e get_news_by_route)
- `backend/app/api/v1/news_router.py` (modificar — adicionar POST endpoint, passar user_id nos endpoints existentes)
- `backend/app/schemas/news.py` (modificar — adicionar liked/like_count aos schemas, criar LikeResponse)
- `backend/tests/services/test_news_service.py` (modificar — adicionar testes de like)
- `backend/tests/api/test_news_router.py` (modificar — adicionar testes do endpoint de like)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.2]
- [Source: _bmad-output/planning-artifacts/prd.md#FR59 - Like em noticias]
- [Source: _bmad-output/implementation-artifacts/9-1-backend-api-de-noticias-e-paginacao.md - Story anterior]
- [Source: backend/app/services/news_service.py - Service existente]
- [Source: backend/app/api/v1/news_router.py - Router existente]
- [Source: backend/app/schemas/news.py - Schemas existentes]
- [Source: backend/app/services/gamification_service.py - Subcollection pattern]
- [Source: backend/app/api/deps.py - get_current_user, UserContext.uid]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- Toggle like via single POST endpoint — creates or removes like based on current state
- Subcollection `news/{newsId}/likes/{userId}` for individual like records with `liked_at: SERVER_TIMESTAMP`
- Atomic increment/decrement of `like_count` on parent news doc via `firestore.Increment()`
- Validates news exists and is published before allowing like (returns None -> 404)
- Extended `list_news()` and `get_news_by_route()` with optional `user_id` param for `liked` status
- `like_count` defaults to 0 when field doesn't exist in Firestore doc
- Unlike returns `max(count - 1, 0)` to prevent negative counts
- Router returns 201 for like, 200 for unlike via JSONResponse with custom status_code
- 35 tests total: 23 service tests (10 existing + 13 new) + 12 router tests (8 existing + 4 new)
- Full suite: 390 tests passing, 0 failures

### File List

- `backend/app/services/news_service.py` (modified — added toggle_like, _check_user_liked, extended list_news and get_news_by_route with user_id/liked/like_count)
- `backend/app/api/v1/news_router.py` (modified — added POST /{news_id}/like endpoint, pass user_id to service methods)
- `backend/app/schemas/news.py` (modified — added liked/like_count to NewsListItem, created LikeResponse)
- `backend/tests/services/test_news_service.py` (modified — added TestToggleLike, TestCheckUserLiked, like_count/liked tests in list/detail)
- `backend/tests/api/test_news_router.py` (modified — added toggle like 201/200/404/auth tests)
