# KlariFeed News Creator Agent Workflow

Este componente é o **cérebro intelectual** do pipeline de curadoria de notícias do KlariFeed. Ele é a **Etapa 2** no fluxo `News Workflow` — transformando notícias brutas em artigos jornalísticos completos, autorais e estruturados, prontos para consumo pelo front-end e pelo KlariFeed Agent.

```
[Firestore: news_collection/raw/items] → [workflow.py] → [Firestore: news_collection/curated/items]
                                               │
                                    ┌──────────┴──────────┐
                                    ▼                     ▼
                            [classifier_agent]     loop por tópico:
                            (gemini-2.5-flash)     [redator_agent]
                                    │              (gemini-2.5-pro)
                                    ▼                     │
                            news_classifier.md      news_1.md ... news_n.md
                            (split por ## )               │
                                    └──────────┬──────────┘
                                               ▼
                                       batch.commit()
                                       cleanup news_*.md
```

> Ver: `docs/News Workflow.png` para o diagrama completo de arquitetura.

---

## Responsabilidade

- Ler de `news_collection/raw/items` todas as notícias com `processed = False`.
- Classificar e agrupar por assunto via `classifier_agent`, salvando `news_classifier.md`.
- Parsear o arquivo por seções `##` e chamar o `redator_agent` **uma vez por tópico**.
- Cada artigo gerado é salvo em `news_{n}.md` antes de ser persistido.
- Persistir atomicamente os artigos em `news_collection/curated/items` e marcar as notícias originais como processadas.
- Deletar todos os `news_*.md` após o commit.

---

## Arquitetura e Funcionamento

### Fluxo de Execução

```
1. workflow.py consulta news_collection/raw/items WHERE processed=False
2. Classifier Agent (gemini-2.5-flash):
   - Analisa todas as notícias brutas
   - Agrupa por assunto/tema correlacionado com sentimento, resumo,
     setores e empresas atingidas
   - [after_model_callback] salva a saída em news_classifier.md (disco)
3. workflow.py faz split de news_classifier.md por seções `## `
4. Para cada seção (tópico):
   a. Redator Agent (gemini-2.5-pro) recebe a seção isolada
   b. Gera um artigo em Markdown puro com # título e ## Referências
   c. workflow.py salva em news_{n}.md
5. workflow.py lê cada news_{n}.md:
   - título  ← primeira linha `# `
   - content ← Markdown completo
   - references ← regex na seção `## Referências`
   - theme ← header `## ` da seção do classifier
6. db.batch() — transação atômica:
   - Salva cada artigo em news_collection/curated/items (status=published)
   - Marca cada notícia raw como processed=True
7. batch.commit() — persiste tudo ou nada
8. Deleta todos os news_{n}.md gerados
```

### Por que um artigo por tópico?

Pedir ao redator N artigos de uma vez em um único JSON aumenta a chance de o modelo "sair do schema" com respostas longas. Quebrando em chamadas individuais:

- Contexto reduzido por chamada → JSON de artigo único, fácil de validar
- Falha em um tópico não cancela os demais (erro é isolado com `warning`)
- Markdown puro elimina completamente o risco de JSON malformado

### Por que o Handoff do Classifier é Físico?

O `classifier_agent` produz um Markdown estruturado e um `after_model_callback` o salva em `news_classifier.md`. O workflow lê o arquivo e faz o `split` por `##` — cada seção vira o prompt isolado do redator. Isso evita passar o contexto completo de todas as notícias para o redator e elimina o risco de perda de contexto em sessões longas.

### Modelo Híbrido

| Agente | Modelo | Motivo |
|---|---|---|
| `classifier_agent` | `gemini-2.5-flash` | Tarefa analítica/categórica. Rápido e econômico. |
| `redator_agent` | `gemini-2.5-pro` | Tarefa criativa com impacto de mercado. Requer raciocínio de alta qualidade. |

### Resiliência — Retentativas Nativas

Ambos os agentes têm `HttpRetryOptions` no `GenerateContentConfig`:

```python
retry_options=types.HttpRetryOptions(
    initial_delay=20,
    attempts=5,
    max_delay=60
)
```

---

## Modelo de Dados (Firestore)

### Input — `news_collection/raw/items`

```json
{
  "processed": false,
  "title": "string",
  "content": "string",
  "link": "string"
}
```

### Output — `news_collection/curated/items`

```json
{
  "type": "curated_article",
  "status": "published",
  "title": "string — extraído do primeiro # do Markdown",
  "theme": "string — header ## da seção do classifier",
  "content": "string — artigo completo em Markdown",
  "references": ["url1", "url2"],
  "published_at": "string — ISO-8601",
  "createdAt": "timestamp (UTC)"
}
```

**ID do documento:** `curadoria_YYYYMMDD_HHMMSS_<índice>`

### Formato do Artigo Gerado (Markdown)

```markdown
# Título do Artigo

Corpo com subtítulos ## e ###, citações inline [texto](url)...

## Referências
- https://url-original-1
- https://url-original-2
```

---

## Configuração

### Variáveis de Ambiente

```bash
cp .env.sample .env
```

| Variável | Obrigatória | Descrição |
|---|---|---|
| `GOOGLE_API_KEY` | ✅ | Chave de acesso ao Google AI Studio (Gemini) |
| `GOOGLE_CLOUD_PROJECT` | ✅ | ID do projeto GCP onde o Firestore está instanciado |
| `FIREBASE_SERVICE_ACCOUNT_PATH` | Opcional | Caminho para o JSON da Service Account. Se vazio, usa ADC |

### Autenticação GCP

- **Local (recomendado):** `gcloud auth application-default login` — deixe `FIREBASE_SERVICE_ACCOUNT_PATH` vazio.
- **Service Account explícita:** Defina `FIREBASE_SERVICE_ACCOUNT_PATH=/path/to/sa.json`.
- **Cloud Run:** Nenhuma configuração necessária — herda permissões da Service Account vinculada ao serviço.

---

## Como Executar

### Localmente

```bash
cd agents/financial_news_curator

# Com uv (recomendado — instala deps automaticamente)
uv run python workflow.py

# Ou com pip
pip install -r requirements.txt
python workflow.py
```

### Ordem de Execução no Pipeline

Este agente **deve ser executado após** o `financial_news_extractor`:

```
financial_news_extractor  → roda em: 6h, 8h, 10h, 14h, 16h, 18h
klarifeed_news_curator    → roda ~15 minutos depois de cada execução do extrator
```

### Como Google Cloud Run (Produção)

```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/klarifeed-news-curator

gcloud run deploy klarifeed-news-curator \
  --image gcr.io/PROJECT_ID/klarifeed-news-curator \
  --region us-central1 \
  --set-env-vars "GOOGLE_API_KEY=...,GOOGLE_CLOUD_PROJECT=..."
```

---

## Testes

```bash
PYTHONPATH=$(pwd) agents/.venv/bin/pytest agents/financial_news_curator/tests/ -v
```

**Cobertura dos testes:**
- `save_markdown_callback`: valida que `news_classifier.md` é criado com o conteúdo correto.
- Parser de seções: valida split por `##` com casos edge (seção vazia, sem header).
- Parser de artigo: valida extração de título (`#`), referências e theme.
- Workflow end-to-end: valida `batch.commit()` com documentos corretos e limpeza dos `news_*.md`.
- Caso sem notícias: valida encerramento silencioso sem chamar os agentes.

---

## Dependências Principais

| Pacote | Versão | Uso |
|---|---|---|
| `google-adk` | ≥1.26 | Framework de agentes (Agent, InMemoryRunner, Callbacks) |
| `google-genai` | ≥0.2 | Tipos Gemini (HttpRetryOptions, Content, Part) |
| `firebase-admin` | ≥6.0 | SDK do Firestore (leitura e batch writes) |
| `pydantic` | ≥2.0 | Schema `CuratedNewsSchema` para tipagem interna |
| `python-dotenv` | ≥1.0 | Carregamento das variáveis de ambiente |

---

## Troubleshooting

**"No new raw news to process."**
- Normal se o `financial_news_extractor` ainda não rodou ou não encontrou notícias hoje.
- Execute o extrator primeiro e verifique `news_collection/raw/items` no Firestore.

**"No sections found in news_classifier.md"**
- O classifier não produziu seções `##`. Verifique o conteúdo do arquivo gerado.
- Pode indicar que as notícias brutas não tinham conteúdo suficiente para classificação.

**Artigo sem título (`No title found`)**
- O redator não começou a resposta com `# Título`. O artigo é ignorado com `warning`.
- Verifique os logs para ver o conteúdo bruto retornado pelo modelo.

**Erro de quota da API do Google**
- Os retries nativos tentarão até 5 vezes com backoff de até 60s.
- Se persistir, verifique os limites da `GOOGLE_API_KEY` no AI Studio.

**`news_classifier.md` ou `news_*.md` não são criados**
- Verifique permissão de escrita na pasta `agents/financial_news_curator/`.
- Em ambientes containerizados, certifique-se de que o diretório de trabalho é gravável.
