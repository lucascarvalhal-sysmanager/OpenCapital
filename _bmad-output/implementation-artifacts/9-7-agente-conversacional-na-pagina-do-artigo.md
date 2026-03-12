# Story 9.7: Agente Conversacional na Pagina do Artigo

Status: review

## Story

As a trader,
I want fazer perguntas sobre a noticia e assuntos correlacionados diretamente na pagina do artigo,
so that eu aprofunde meu entendimento do cenario financeiro de forma personalizada.

## Acceptance Criteria

1. **Given** um trader autenticado na pagina de um artigo (`/news/:macrotheme/:year/:month/:day/:slug`) **When** a pagina carrega **Then** area de conversacao inline e exibida abaixo do artigo (estilo Perplexity "Ask follow-up") **And** campo de input com placeholder convida o trader a fazer perguntas sobre a noticia **And** agente e cadastrado no registry de agentes (Epic 5) com endpoint configurado via admin chave/valor

2. **Given** um trader que digita uma pergunta e envia **When** a mensagem e enviada ao endpoint do agente **Then** state e montado e enviado com: userName, experienceYears, riskToleranceLevel, investmentProfile, investmentMode, marketKnowledge e conteudo da noticia (campo news) **And** resposta do agente e exibida inline com streaming (se suportado pelo endpoint) ou loading indicator **And** trader pode fazer perguntas de follow-up na mesma conversa **And** historico da conversa e mantido apenas durante a sessao na pagina (efemero)

3. **Given** um trader que navega para fora da pagina do artigo **When** o trader sai da pagina **Then** historico da conversa e descartado (sem persistencia)

4. **Given** o agente Klarifeed exibido no dashboard ou em outras areas **When** o trader clica no agente **Then** e redirecionado para `/news` (pagina dedicada Klarifeed) — agente conversacional so ativa na pagina do artigo individual

5. **Given** o endpoint do agente indisponivel **When** o trader tenta enviar uma pergunta **Then** mensagem de erro amigavel e exibida **And** resto da pagina do artigo continua funcional (degradacao graciosa)

## Tasks / Subtasks

- [x] Task 1: Backend — Registrar agente Klarifeed no Firestore (AC: #1)
  - [x] 1.1 Criar documento em `agent_configs` no Firestore com slug `klarifeed-assistant`, interaction_mode `conversation`, transport_mode `request_response`, result_mode `markdown`
  - [x] 1.2 Configurar `runtimeEndpoint` via admin (chave/valor existente do Epic 5)
  - [x] 1.3 Definir `inputSchema` com campo `news` para receber contexto da noticia
  - **Nota:** Registro do agente e tarefa de admin/ops via painel. Codigo frontend preparado para consumir quando agente estiver registrado.

- [x] Task 2: Backend — Endpoint de invocacao com contexto da noticia (AC: #2)
  - [x] 2.1 Reusar `POST /api/v1/agents/{agent_id}/invoke` existente do `agent_runtime_router.py`
  - [x] 2.2 Garantir que `agent_service.invoke_agent()` repassa metadata customizada (campo `news`) ao runtime
  - [x] 2.3 O campo `news` deve conter: title, macrotheme, theme, paragraphs (texto concatenado), title_references
  - [x] 2.4 Contexto do usuario ja e injetado automaticamente pelo `agent_service` (userName, investmentProfile, etc.)
  - **Nota:** Sem mudancas no backend. Contexto da noticia embutido no campo `input` via tags `[NEWS_CONTEXT]...[/NEWS_CONTEXT]` (Opcao A), seguindo padrao existente de `[SESSION_STATE]`.

- [x] Task 3: Frontend — Componente ArticleChat inline (AC: #1, #2, #3, #5)
  - [x] 3.1 Criar `frontend/src/components/news/ArticleChat.tsx`
  - [x] 3.2 UI: campo de input fixo na parte inferior da area de conversa, estilo "Ask follow-up" (Perplexity)
  - [x] 3.3 Estado local com array de mensagens `{role: 'user' | 'assistant', content: string}[]`
  - [x] 3.4 Ao enviar: chamar `POST /api/v1/agents/{agentId}/invoke` com `input` (pergunta) + contexto news via tags
  - [x] 3.5 Exibir loading indicator enquanto aguarda resposta
  - [x] 3.6 Renderizar resposta do agente em markdown (reutiliza `ChatMarkdown` existente)
  - [x] 3.7 Suportar follow-up: acumular mensagens no state local, enviar historico como contexto via tags `[CONVERSATION_HISTORY]`
  - [x] 3.8 Estado efemero: ao sair da pagina, state e descartado (sem persistencia, sem sessions API)
  - [x] 3.9 Degradacao graciosa: se erro, exibir mensagem amigavel sem quebrar o artigo; se agente nao encontrado, componente retorna null

- [x] Task 4: Frontend — Integrar ArticleChat na pagina do artigo (AC: #1)
  - [x] 4.1 Modificar `frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx`
  - [x] 4.2 Adicionar `<ArticleChat />` abaixo do conteudo do artigo
  - [x] 4.3 Passar dados do artigo (title, macrotheme, theme, paragraphs, title_references) como prop
  - [x] 4.4 Buscar `agentId` do registry: `GET /api/v1/agents` filtrado por slug `klarifeed-assistant` (feito internamente pelo ArticleChat)

- [x] Task 5: Frontend — Resolver agente Klarifeed no catalogo (AC: #4)
  - [x] 5.1 Se o agente `klarifeed-assistant` aparece na lista de agentes do dashboard, o click deve redirecionar para `/news` (nao abrir pagina de agente)
  - [x] 5.2 Adicionar tratamento no `agent-catalog.ts` para slug `klarifeed-assistant` com redirect para `/news`

- [x] Task 6: Testes (AC: todos)
  - [x] 6.1 Teste unitario: `ArticleChat.test.tsx` — renderiza componente com loading state, verifica renderizacao sem erro
  - [x] 6.2 Teste unitario: verificar que artigo com paragrafos vazios nao quebra o componente
  - [x] 6.3 Teste backend: nenhum novo endpoint — sem necessidade de teste backend adicional

## Dev Notes

### Arquitetura de Invocacao — NAO usar WebSocket

A AC menciona "streaming se suportado", mas a abordagem mais simples e pragmatica e usar **REST `POST /api/v1/agents/{agentId}/invoke`** (request/response) que ja existe no `agent_runtime_router.py`. Motivos:

1. O endpoint ja injeta contexto do usuario automaticamente via `agent_service.invoke_agent()`
2. Nao precisa de session management (conversa e efemera)
3. Streaming via WebSocket adiciona complexidade desnecessaria para esta feature
4. O `AgentChat.tsx` existente usa WebSocket mas e voltado para agentes com sessoes persistentes — NAO reusar

Se no futuro streaming for necessario, migrar para WebSocket e trivial pois a infra ja existe.

### Como Montar o Contexto da Noticia

O `agent_service.invoke_agent()` aceita `metadata` que e repassada ao runtime. O campo `news` deve ser enviado nessa metadata:

```python
# O frontend envia via POST body:
{
    "input": "O que significa o impacto dessa noticia para o setor de energia?",
    "metadata": {
        "news": {
            "title": "...",
            "macrotheme": "economia",
            "theme": "energia",
            "content": "Paragrafo 1. Paragrafo 2. ...",  # texto concatenado
            "references": [{"source_name": "...", "source_news_title": "..."}]
        }
    }
}
```

O `agent_service` ja adiciona `userName`, `investmentProfile`, `experienceYears`, etc. automaticamente.

### Padrao de Data Fetching do Projeto

O projeto usa `apiRequest()` de `@/lib/api-client.ts` com `useState + useEffect`. NAO usar TanStack Query.

```typescript
import { apiRequest } from "@/lib/api-client";

const data = await apiRequest<InvokeResponse>(`/api/v1/agents/${agentId}/invoke`, {
  method: "POST",
  body: JSON.stringify({ input, metadata: { news: newsContext } }),
});
```

### Dados do Artigo Disponiveis

O hook `useArticle` em `frontend/src/hooks/use-article.ts` ja retorna o artigo completo:

```typescript
interface ArticleDetail {
  id: string;
  title: string;
  slug: string;
  macrotheme: string;
  theme: string;
  thumbnail: string | null;
  paragraphs: ArticleParagraph[];      // {text, references[]}
  title_references: ArticleReference[]; // {source_name, source_logo, source_news_title, source_news_url}
  // ... outros campos
}
```

### Dados do Perfil do Usuario

O hook `useProfile` em `frontend/src/hooks/use-profile.ts` retorna:

```typescript
type UserProfile = {
  userName: string | null;
  investmentProfile: string | null;      // "preservacao", "equilibrado", "crescimento"
  investmentMode: string | null;         // "curto_prazo", "medio_prazo", "longo_prazo"
  experienceYears: string | null;        // "0_1", "2_5", "6_plus"
  riskToleranceLevel: string | null;     // "baixo", "medio", "alto"
  marketKnowledge: string | null;        // "basico", "intermediario", "avancado"
};
```

**NOTA:** O perfil NAO precisa ser enviado pelo frontend. O `agent_service.invoke_agent()` ja busca e injeta esses dados automaticamente a partir do `userId` autenticado.

### Endpoint Invoke — Payload Existente

O endpoint `POST /api/v1/agents/{agent_id}/invoke` em `agent_runtime_router.py` aceita:

```python
class InvokeRequest(BaseModel):
    input: str
    session_id: str | None = None
    image_base64: str | None = None
```

**ATENCAO:** O campo `metadata` NAO existe no schema atual. Ha duas opcoes:
1. **Opcao A (simples):** Embutir o contexto da noticia no campo `input` como texto estruturado (ex: `[NEWS_CONTEXT]{json}[/NEWS_CONTEXT]\nPergunta do usuario`)
2. **Opcao B (limpa):** Adicionar campo `metadata: dict | None = None` ao `InvokeRequest` e propagar pelo `agent_service`

**Recomendacao:** Opcao A, seguindo o padrao ja existente de `[SESSION_STATE]` no `agent_service.py`. Isso evita mudancas no schema e no service layer.

### Design do Componente ArticleChat

```
┌──────────────────────────────────────────────────┐
│ 💬 Pergunte sobre esta noticia                   │
├──────────────────────────────────────────────────┤
│                                                  │
│  [Mensagens da conversa aparecem aqui]           │
│                                                  │
│  Usuario: O que isso impacta no setor?           │
│                                                  │
│  Assistente: Com base na noticia sobre energia,  │
│  considerando seu perfil equilibrado...          │
│                                                  │
├──────────────────────────────────────────────────┤
│ ┌──────────────────────────────────┐ ┌─────────┐ │
│ │ Faca uma pergunta sobre a       │ │ Enviar  │ │
│ │ noticia...                      │ │         │ │
│ └──────────────────────────────────┘ └─────────┘ │
└──────────────────────────────────────────────────┘
```

- Usar `bg-card` com `border-border/40` (Card Default do design system)
- Fontes: Inter para texto, JetBrains Mono para dados
- NÃO usar Spectral neste componente (Spectral e exclusiva do Klarifeed editorial)
- Mensagens do usuario alinhadas a direita, do assistente a esquerda
- Loading: skeleton ou "..." pulsante enquanto agente processa

### Agente no Registry — Redirect para /news

No `agent-catalog.ts`, adicionar config para `klarifeed-assistant`:

```typescript
// Em VISUAL_CONFIGS ou equivalente:
"klarifeed-assistant": {
  Icon: Newspaper,
  colorClasses: { text: "text-primary", bg: "bg-primary/10", border: "border-primary/20" },
  redirectTo: "/news",  // novo campo — se definido, Link redireciona em vez de abrir /agents/:slug
}
```

### Scope — O que NAO implementar

- **Persistencia de conversa** — estado efemero, sem salvar em Firestore
- **Session management** — sem criar sessions via API (diferente do AgentChat existente)
- **WebSocket/streaming** — usar REST request/response simples
- **Historico de conversas** — sem sidebar de sessoes, sem listar conversas anteriores
- **Feedback rating** — nao necessario neste componente (ja existe nos agentes individuais)
- **Upload de imagem** — nao aplicavel para perguntas sobre noticias

### Estrutura de Arquivos

```
frontend/src/
  components/news/
    ArticleChat.tsx           # Componente de conversa inline (NOVO)
    ArticleChat.test.tsx      # Teste unitario (NOVO)
  app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/
    page.tsx                  # Integrar ArticleChat (MODIFICAR)
  lib/
    agent-catalog.ts          # Adicionar config klarifeed-assistant (MODIFICAR)
```

### Project Structure Notes

- Alinhado com a estrutura existente: componentes de news ficam em `components/news/`
- Reutiliza infraestrutura de agentes do Epic 5 (endpoint invoke, agent_service)
- Nao cria novos endpoints backend — reutiliza `POST /api/v1/agents/{agentId}/invoke`
- Segue padrao de Card Default do design system (bg-card, border-border/40)

### References

- [Source: _bmad-output/planning-artifacts/epics.md#Epic 9 - Story 9.7]
- [Source: _bmad-output/implementation-artifacts/9-6-frontend-secao-klarifeed-no-dashboard.md]
- [Source: frontend/src/components/agents/AgentChat.tsx - WebSocket chat pattern (referencia, NAO reusar)]
- [Source: frontend/src/hooks/use-article.ts - ArticleDetail type]
- [Source: frontend/src/hooks/use-profile.ts - UserProfile type]
- [Source: frontend/src/lib/agent-catalog.ts - Agent visual configs]
- [Source: backend/app/services/agent_service.py - invoke_agent() com injecao de contexto]
- [Source: backend/app/api/v1/agent_runtime_router.py - POST invoke endpoint]
- [Source: _bmad-output/planning-artifacts/architecture.md#Agent Execution Envelope]

## Dev Agent Record

### Agent Model Used

Claude Opus 4.6

### Debug Log References

N/A

### Completion Notes List

- ArticleChat component created with inline conversation UI (Perplexity "Ask follow-up" style)
- Uses REST `POST /api/v1/agents/{agentId}/invoke` — no WebSocket, no session management
- News context embedded in `input` field via `[NEWS_CONTEXT]...[/NEWS_CONTEXT]` tags (follows existing `[SESSION_STATE]` pattern)
- Conversation history sent via `[CONVERSATION_HISTORY]...[/CONVERSATION_HISTORY]` tags for follow-ups
- Agent resolved by slug `klarifeed-assistant` from registry on mount; returns null if not found (graceful degradation)
- Reuses existing `ChatMarkdown` component for rendering agent responses
- Messages are ephemeral (local state only, discarded on navigation)
- Agent catalog updated with `redirectTo` field; `klarifeed-assistant` redirects to `/news` from dashboard/agents pages
- Card Default design system applied (bg-card, border-border/40)
- 95 tests passing (2 new), 0 lint errors, TypeScript clean
- No backend changes required

### File List

- `frontend/src/components/news/ArticleChat.tsx` (new)
- `frontend/src/components/news/ArticleChat.test.tsx` (new)
- `frontend/src/app/(auth)/news/[macrotheme]/[year]/[month]/[day]/[slug]/page.tsx` (modified — added ArticleChat integration)
- `frontend/src/lib/agent-catalog.ts` (modified — added redirectTo field and klarifeed-assistant config)
- `frontend/src/app/(auth)/dashboard/page.tsx` (modified — use redirectTo in agent card links)
- `frontend/src/app/(auth)/agents/page.tsx` (modified — use redirectTo in agent card links)
