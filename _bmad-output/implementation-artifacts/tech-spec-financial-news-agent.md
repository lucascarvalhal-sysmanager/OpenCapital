---
title: 'Financial News Agent & Extractor Workflow'
slug: 'financial-news-agent'
created: '2026-03-10'
status: 'done'
stepsCompleted: [1, 2, 3, 4, 5]
tech_stack: ['Python', 'google-adk', 'Firebase/Firestore', 'Google Cloud Run Jobs', 'Google Cloud Scheduler', 'Trafilatura']
files_to_modify: ['jobs/financial_news_extractor/job.py', 'agents/financial_news_curator/workflow.py', 'agents/financial_news_curator/agents.py', 'agents/financial_news_curator/callbacks.py']
code_patterns: ['ADK SequentialAgent Pattern', 'ADK Callbacks (Handoff State)', 'Cloud Run Job execution', 'Firestore Batch Repository Pattern']
test_patterns: ['pytest for sequential agents', 'unit tests for data extraction']
---

# Tech-Spec: Financial News Agent & Extractor Workflow

**Created:** 2026-03-10
**Updated:** 2026-03-10 (Refactored to match KlariFeed Architecture)

## Overview

### Problem Statement

Usuários precisam sair do app para buscar informações e notícias financeiras. O app precisa aumentar o tempo de retenção consolidando-se como fonte única de informação sobre o mercado financeiro. O fluxo deve ser resiliente, atômico e lidar perfeitamente com picos de volume de notícias, agrupando assuntos de maneira jornalística para evitar alucinações.

### Solution

Uma arquitetura de agentes autônoma baseada no diagrama `News Workflow`, totalmente isolada do backend principal. A solução foi separada em duas etapas independentes:
1. **Financial News Extractor (Job):** Busca todos os Feeds RSS, extrai o conteúdo integral via `trafilatura` (lidando com proteções de site) e salva as notícias no Firestore como `raw` (cruas).
2. **KlariFeed News Creator Agent Workflow (Agent):** Uma orquestração sequencial nativa do `google-adk`. Um **Classifier Agent** lê as notícias `raw`, categoriza por assunto e exporta o resultado estruturado em disco (`news_classifier.md`). Um **Redator Agent** lê este arquivo de disco via `callbacks` (Single Source of Truth) e redige artigos únicos e curados para cada assunto. O resultado é salvo via transação atômica (`db.batch()`) no Firestore.

### Scope

**In Scope:**
- `jobs/financial_news_extractor/job.py`: Job independente que varre RSS feeds, cruza com o banco para garantir idempotência (delta) e faz extração full-text.
- `agents/financial_news_curator/workflow.py`: Orquestrador que lê do Firebase e dispara o agente sequencial.
- `agents/financial_news_curator/agents.py`: Definição de `classifier_agent` e `redator_agent` agrupados num `SequentialAgent`.
- `agents/financial_news_curator/callbacks.py`: Callbacks (`after_model_callback` e `before_agent_callback`) que gerenciam a transição segura de estado entre agentes usando um arquivo de Markdown (`news_classifier.md`).
- Persistência atômica no Firestore (coleção `news_collection`).

**Out of Scope:**
- Alterações profundas no backend da aplicação (FastAPI).
- Interface de chat em tempo real para notícias (o consumo será feito pelos clientes lendo os documentos de `news_collection` com status `published`).

## Context for Development

### Codebase Patterns

- **Agentes Sequenciais:** Uso nativo do `SequentialAgent` do `google-adk` integrando `gemini-2.5-flash` (classificação) e `gemini-2.5-pro` (redação profunda).
- **Handoff State:** Uso de Callbacks para transitar os dados em formato puramente Markdown via arquivo de disco, prevenindo alucinações geradas por JSON em contexto contínuo longo.
- **Transações Atômicas:** Uso de `db.batch()` do Firestore para garantir que as notícias sejam marcadas como `processed = True` apenas se o artigo curado correspondente for gerado e salvo com sucesso.

### Technical Decisions

- **Coleta de Dados:** O extrator ignora paginações e varre todo o RSS (sem limite numérico), usando a verificação direta no Firestore para não processar links duplicados. 
- **Trafilatura:** Biblioteca escolhida por sua superioridade em relação ao BeautifulSoup na limpeza de boilerplates de HTML de portais de notícias complexos (como CNBC, Valor Econômico).
- **Modelo Híbrido:** Gemini 2.5 Flash para ordenação e classificação (rápido/barato). Gemini 2.5 Pro para geração do artigo final (inteligência criativa robusta).
- **Retries Nativos:** Adoção de `HttpRetryOptions` (5 tentativas automáticas, com backoff máximo de 60s) diretamente no `generate_content_config` dos agentes, conferindo estabilidade máxima de rede contra quotas e delays da API do Google.

## Implementation Plan

### Tasks

- [x] Task 1: Setup da estrutura do Extractor (Job)
  - Criar `jobs/financial_news_extractor/job.py` e seu `.env`. Usar `trafilatura` e `feedparser`. Garantir que ele salva tudo como `raw`.
- [x] Task 2: Setup do Orquestrador de Agentes (Curator)
  - Criar `agents/financial_news_curator/workflow.py` para consultar o banco (`processed == False`) e acionar a arquitetura de agentes.
- [x] Task 3: Implementar o SequentialAgent e os Callbacks (State)
  - Criar `agents.py` com `SequentialAgent`.
  - Criar `callbacks.py` para salvar/ler o `news_classifier.md` durante o handoff entre o Classifier e o Redator.
- [x] Task 4: Criar os Prompts Especializados
  - Definir que o Classifier agrupa as notícias e o Redator emite uma Lista (`CuratedNewsListSchema`) com um artigo consolidado para cada agrupamento (assunto).
- [x] Task 5: Transações Firestore e Retentativas
  - Implementar o `db.batch()` para salvar a lista de notícias e assinar os `raw` originais simultaneamente. Injetar `HttpRetryOptions` na config do ADK.

### Acceptance Criteria

- [x] AC 1: Extractor captura todas as notícias inéditas de um feed sem limitação de top N, usando o banco como barreira de idempotência.
- [x] AC 2: Workflow consome as notícias não processadas em sua totalidade (sem restrição arbitrária de caracteres para o LLM).
- [x] AC 3: A transição de estado entre o Classifier e o Redator deve ser feita de forma física (Markdown), mitigando perda de contexto.
- [x] AC 4: A atualização do estado da notícia no banco deve ocorrer atrelada à inserção dos artigos curados em um único `commit` atômico.
- [x] AC 5: Caso ocorram falhas de requisição à API do Google, o agente deve re-tentar nativamente com um *backoff* configurado.

## Additional Context

- A solução foi concebida para funcionar em total sincronia com o diagrama `News Workflow`.
- Todos os testes no novo diretório de `jobs/` e na refatoração da pasta `agents/` foram validados, testando Mocks de Firebase, ADK Callbacks e retornos JSON via Pydantic (`CuratedNewsListSchema`).
