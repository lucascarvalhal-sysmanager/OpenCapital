---
title: 'Financial News Ecosystem: Extractor, Curator & Analyst'
slug: 'financial-news-agent'
created: '2026-03-10'
updated: '2026-03-12'
status: 'done'
stepsCompleted: [1, 2, 3, 4, 5, 6, 7]
tech_stack: ['Python', 'google-adk', 'Firebase/Firestore', 'Google Cloud Run Jobs', 'Google Cloud Scheduler', 'Trafilatura']
files_to_modify: ['jobs/financial_news_extractor/job.py', 'agents/financial_news_curator/workflow.py', 'agents/financial_news_curator/agents.py', 'agents/financial_news_curator/callbacks.py', 'agents/financial_news_curator/prompts/classifier_prompts.py', 'agents/financial_news_curator/prompts/redator_prompts.py', 'agents/klarifeed_analyst/agent.py', 'agents/klarifeed_analyst/tools.py', 'agents/klarifeed_analyst/prompts/klarifeed_analyst.py']
code_patterns: ['ADK SequentialAgent Pattern', 'ADK Callbacks (Handoff State)', 'Cloud Run Job execution', 'Firestore Batch Repository Pattern', 'ADK Tool Use Pattern', 'ADK Session State Pattern']
test_patterns: ['pytest for sequential agents', 'unit tests for data extraction']
---

# Tech-Spec: Financial News Ecosystem — Extractor, Curator & Analyst

**Created:** 2026-03-10
**Updated:** 2026-03-12 (KlariFeed Analyst Agent — Etapa 3 do News Workflow)

## Overview

### Problem Statement

Usuários precisam sair do app para buscar informações e notícias financeiras. O app precisa aumentar o tempo de retenção consolidando-se como fonte única de informação sobre o mercado financeiro. O fluxo deve ser resiliente, atômico e lidar perfeitamente com picos de volume de notícias, agrupando assuntos de maneira jornalística para evitar alucinações.

### Solution

Uma arquitetura de agentes autônoma baseada no diagrama `News Workflow`, totalmente isolada do backend principal. A solução é composta por três etapas:

1. **Financial News Extractor (Job):** Busca todos os Feeds RSS, extrai o conteúdo integral via `trafilatura` (lidando com proteções de site), captura a foto de capa (`og:image`) e os metadados do jornal (`source_name`, `source_logo`) e salva as notícias no Firestore como `raw` na coleção `news_raw`.
2. **KlariFeed News Creator Agent Workflow (Agent):** Uma orquestração sequencial nativa do `google-adk`. Um **Classifier Agent** lê as notícias `raw`, categoriza por assunto (declarando `macrotheme`) e exporta o resultado estruturado em disco (`news_classifier.md`). Um **Redator Agent** redige artigos com citações inline para cada assunto. O workflow parseia o Markdown em estrutura de parágrafos com referências resolvidas e persiste via transação atômica (`db.batch()`) na coleção `news`.
3. **KlariFeed Analyst Agent (Agent):** Agente conversacional que recebe um artigo curado no state da sessão e permite que o usuário converse sobre ele — similar à interface do Perplexity. Usa a tool `read_article` para navegar pelas fontes referenciadas sob demanda, mantendo a janela de contexto enxuta via lazy loading.

### Scope

**In Scope:**
- `jobs/financial_news_extractor/job.py`: Job independente que varre RSS feeds, extrai full-text, `og:image` e metadados do canal RSS. Garante idempotência por `link`.
- `agents/financial_news_curator/workflow.py`: Orquestrador que lê do Firebase, constrói o `raw_news_index` para resolução de referências e dispara os agentes.
- `agents/financial_news_curator/agents.py`: Definição de `classifier_agent` e `redator_agent` com schemas Pydantic (`CuratedNewsSchema`, `Paragraph`, `SourceReference`, `Thumbnail`).
- `agents/financial_news_curator/callbacks.py`: Callbacks (`after_model_callback`) que gerenciam a transição segura de estado entre agentes usando `news_classifier.md`.
- `agents/financial_news_curator/prompts/`: Prompts especializados para classifier (com `Macrotema`) e redator (com instrução de citações inline por parágrafo).
- Persistência atômica no Firestore — coleções `news_raw` (input) e `news` (output).

- `agents/klarifeed_analyst/agent.py`: Definição do `root_agent` com `BuiltInPlanner` e tool `read_article`.
- `agents/klarifeed_analyst/tools.py`: Tool `read_article(url)` — trafilatura + fallback requests, truncagem em 4.000 chars.
- `agents/klarifeed_analyst/prompts/klarifeed_analyst.py`: Instrução com perfil do usuário, regras de uso da tool e padrão de citação de fontes.

**Out of Scope:**
- Alterações profundas no backend da aplicação (FastAPI).
- Persistência do histórico de conversas (responsabilidade do backend/ADK session service).

---

## Visão Geral do Ecossistema

```
[RSS Feeds]
     │
     ▼
[financial_news_extractor]  ──→  Firestore: news_raw
     │                                  │
     │ (Cloud Scheduler)                │ (processed=False)
                                        ▼
                           [financial_news_curator]  ──→  Firestore: news
                                                                 │
                                                    (backend injeta no state)
                                                                 ▼
                                                    [klarifeed_analyst]  ◄──► usuário
```

---

## Coleções Firestore

| Coleção | Responsável | Papel |
|---|---|---|
| `news_raw` | `financial_news_extractor` | Notícias brutas extraídas dos RSS feeds |
| `news` | `financial_news_curator` | Artigos curados prontos para consumo e conversação |

---

## Modelo de Dados

### `news_raw`

```json
{
  "title": "string",
  "link": "string — chave de idempotência",
  "published": "string",
  "content": "string — texto integral (máx. 15.000 chars)",
  "thumbnail": "string | null — URL og:image",
  "source": "string — URL do feed RSS",
  "source_name": "string — nome do jornal (canal RSS)",
  "source_logo": "string | null — logo do jornal (canal RSS)",
  "status": "raw",
  "processed": false,
  "createdAt": "timestamp (UTC)"
}
```

### `news`

```json
{
  "type": "curated_article",
  "status": "published",
  "title": "string",
  "slug": "string — título lowercase com hífens",
  "theme": "string — header ## do classifier",
  "macrotheme": "economy | education | lifestyle | sports | entertainment | health",
  "thumbnail": {
    "url": "string",
    "source_name": "string",
    "source_news_url": "string"
  },
  "title_references": [
    {
      "source_name": "string",
      "source_logo": "string | null",
      "source_news_title": "string",
      "source_news_url": "string"
    }
  ],
  "paragraphs": [
    {
      "text": "string",
      "references": [
        {
          "source_name": "string",
          "source_logo": "string | null",
          "source_news_title": "string",
          "source_news_url": "string"
        }
      ]
    }
  ],
  "published_at": "string — ISO-8601",
  "year": "number",
  "month": "number",
  "day": "number",
  "createdAt": "timestamp (UTC)"
}
```

**ID do documento:** `curadoria_YYYYMMDD_HHMMSS_<índice>`

---

## Context for Development

### Codebase Patterns

- **Agentes Sequenciais (Curator):** Uso nativo do `google-adk` integrando `gemini-2.5-flash` (classificação) e `gemini-2.5-pro` (redação profunda).
- **Handoff State (Curator):** Uso de Callbacks para transitar os dados em formato puramente Markdown via arquivo de disco, prevenindo alucinações geradas por JSON em contexto contínuo longo.
- **raw_news_index (Curator):** Índice em memória `{url → reference_object}` construído no workflow para resolver citações inline do redator em referências estruturadas sem chamadas adicionais ao banco.
- **Transações Atômicas (Curator):** Uso de `db.batch()` do Firestore para garantir que as notícias sejam marcadas como `processed = True` apenas se o artigo curado correspondente for gerado e salvo com sucesso.
- **Lazy Loading via Tool (Analyst):** O artigo curado é injetado no state da sessão. Fontes referenciadas só são buscadas quando o modelo decide chamar `read_article(url)`, mantendo o contexto enxuto ao longo de toda a conversa.
- **ADK Session State (Analyst):** Perfil do usuário e artigo em contexto são injetados no state pelo backend antes do primeiro turno, permitindo personalização sem re-envio a cada mensagem.

### Technical Decisions

| Decisão | Componente | Justificativa |
|---|---|---|
| Coleções planas `news_raw` e `news` | Extractor/Curator | Eliminam hierarquia de subcoleções, simplificando queries do backend e do frontend |
| Parse de Markdown → estrutura `paragraphs` | Curator | Frontend e backend consomem um contrato JSON limpo sem precisar renderizar Markdown |
| Citações inline obrigatórias por parágrafo | Curator | Permite vincular cada afirmação à(s) fonte(s) que a embasam |
| `raw_news_index` para resolução de referências | Curator | Lookup O(1) por URL sem queries adicionais ao Firestore durante o parse |
| `macrotheme` declarado pelo classifier | Curator | Categorização controlada (6 valores) feita pelo agente mais próximo do conteúdo |
| `thumbnail` como objeto `{url, source_name, source_news_url}` | Curator | Frontend exibe a foto de capa com atribuição correta à fonte de origem |
| `og:image` via regex no HTML já baixado | Extractor | Sem dependência adicional — aproveita o HTML já em memória |
| `source_name`/`source_logo` do canal RSS | Extractor | Metadados estáveis do feed, sem mapeamento manual por URL |
| `slug`, `year`, `month`, `day` | Curator | URLs amigáveis e queries de listagem por data sem range queries em timestamp |
| Lazy loading via `read_article` tool | Analyst | Fontes só entram no contexto quando o modelo decide buscá-las — janela de contexto enxuta em conversas longas |
| Truncagem em 4.000 chars por `read_article` | Analyst | Suficiente para responder com precisão; evita que um único artigo domine o contexto |
| `gemini-2.5-flash` + `BuiltInPlanner` | Analyst | Flash para latência conversacional; planner para raciocínio explícito antes de decidir usar a tool |
| State da sessão para perfil + artigo | Analyst | Injetado uma vez pelo backend — não re-enviado a cada turno, reduzindo tokens por mensagem |

---

## Implementation Plan

### Tasks

- [x] Task 1: Setup da estrutura do Extractor (Job)
  - Criar `jobs/financial_news_extractor/job.py` e seu `.env`. Usar `trafilatura` e `feedparser`. Garantir que ele salva tudo como `raw` em `news_raw`.
- [x] Task 2: Setup do Orquestrador de Agentes (Curator)
  - Criar `agents/financial_news_curator/workflow.py` para consultar o banco (`processed == False`) e acionar a arquitetura de agentes.
- [x] Task 3: Implementar os Agentes e os Callbacks (State)
  - Criar `agents.py` com `classifier_agent` e `redator_agent`.
  - Criar `callbacks.py` para salvar/ler o `news_classifier.md` durante o handoff.
- [x] Task 4: Criar os Prompts Especializados
  - Classifier: agrupa notícias e declara `**Macrotema:**` por seção.
  - Redator: gera artigos com parágrafos separados por linha em branco e citações inline obrigatórias.
- [x] Task 5: Transações Firestore e Retentativas
  - Implementar o `db.batch()` para salvar artigos e marcar raws como processadas atomicamente. Injetar `HttpRetryOptions`.
- [x] Task 6: Contrato Estruturado e Novos Campos
  - Renomear coleções para `news_raw` e `news`.
  - Extrator: adicionar `thumbnail` (og:image), `source_name`, `source_logo`.
  - Curator: substituir `content`/`references` por `paragraphs`/`title_references` com referências resolvidas. Adicionar `macrotheme`, `slug`, `year`, `month`, `day`, `thumbnail` (objeto com source).
- [x] Task 7: KlariFeed Analyst Agent
  - Criar `agents/klarifeed_analyst/tools.py` com `read_article(url)` usando trafilatura + fallback requests, truncagem em 4.000 chars.
  - Atualizar `agents/klarifeed_analyst/prompts/klarifeed_analyst.py` com instruções de uso da tool e padrão de citação de fontes.
  - Atualizar `agents/klarifeed_analyst/agent.py` registrando a tool e mantendo `BuiltInPlanner`.

### Acceptance Criteria

- [x] AC 1: Extractor captura todas as notícias inéditas de um feed sem limitação de top N, usando o banco como barreira de idempotência.
- [x] AC 2: Workflow consome as notícias não processadas em sua totalidade.
- [x] AC 3: A transição de estado entre o Classifier e o Redator deve ser feita de forma física (Markdown).
- [x] AC 4: A atualização do estado da notícia no banco deve ocorrer atrelada à inserção dos artigos curados em um único `commit` atômico.
- [x] AC 5: Caso ocorram falhas de requisição à API do Google, o agente deve re-tentar nativamente com backoff configurado.
- [x] AC 6: Cada artigo curado deve seguir o contrato estruturado com `paragraphs`, `title_references`, `thumbnail`, `macrotheme`, `slug`, `year`, `month` e `day`.
- [x] AC 7: O Analyst deve receber o artigo curado via state da sessão e ser capaz de navegar pelas fontes referenciadas via tool, mantendo a janela de contexto enxuta por lazy loading.
