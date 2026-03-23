# KlariFeed News Creator Agent Workflow

Este componente é o **cérebro intelectual** do pipeline de curadoria de notícias do KlariFeed. Ele é a **Etapa 2** no fluxo `News Workflow` — transformando notícias brutas em artigos jornalísticos completos, autorais e estruturados, prontos para consumo pelo front-end e pelo KlariFeed Agent.

```
[Firestore: news_raw] → [workflow.py] → [Firestore: news]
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
                                        [editor_agent]
                                      (gemini-2.5-flash)
                                               │
                                               ▼
                                       batch.commit()
                                       cleanup news_*.md
```

> Ver: `docs/News Workflow.png` para o diagrama completo de arquitetura.

---

## Responsabilidade

- Ler de `news_raw` todas as notícias com `processed = False`.
- Classificar e agrupar por assunto via `classifier_agent`, salvando `news_classifier.md`.
- Parsear o arquivo por seções `##` e chamar o `redator_agent` **uma vez por tópico**.
- Cada artigo gerado é salvo em `news_{n}.md` antes de ser persistido.
- Parsear o Markdown gerado em estrutura de **parágrafos com referências inline** por artigo.
- Definir a prioridade de exibição de cada artigo via `editor_agent`.
- Persistir atomicamente os artigos em `news` e marcar as notícias originais como processadas.
- Deletar todos os `news_*.md` após o commit.

---

## Arquitetura e Funcionamento

### Fluxo de Execução

```
1. workflow.py consulta news_raw WHERE processed=False
   → monta raw_news_index {link → {source_name, source_logo, source_news_title, source_news_url}}
2. Classifier Agent (gemini-2.5-flash):
   - Analisa todas as notícias brutas
   - Agrupa por assunto/tema com sentimento, resumo, setores e empresas atingidas
   - Declara **Macrotema:** (economy | education | lifestyle | sports | entertainment | health)
   - [after_model_callback] salva a saída em news_classifier.md (disco)
3. workflow.py faz split de news_classifier.md por seções `## `
4. Para cada seção (tópico):
   a. Extrai theme (header ##) e macrotheme (**Macrotema:**)
   b. Busca thumbnail da primeira notícia raw da seção que possua og:image
   c. Redator Agent (gemini-2.5-pro) recebe a seção isolada
   d. Gera artigo em Markdown com # título, parágrafos com citações inline e ## Referências
   e. workflow.py salva em news_{n}.md
5. workflow.py lê cada news_{n}.md e parseia em estrutura JSON:
   - title       ← primeira linha `# `
   - paragraphs  ← blocos separados por linha em branco, com referências inline resolvidas
   - title_references ← união deduplicada de todas as referências do artigo
   - theme / macrotheme / thumbnail ← da seção do classifier
6. Editor Agent (gemini-2.5-flash):
   - Recebe a contagem de notícias (news_count) e a lista de metadados (news_items) via ADK State.
   - Define prioridade determinística (1 a N) baseada em relevância para o investidor.
   - Retorna JSON estruturado via response_schema do Pydantic.
7. db.batch() — transação atômica:
   - Salva cada artigo em news (status=published, priority=int)
   - Marca cada notícia raw como processed=True
8. batch.commit() — persiste tudo ou nada
9. Deleta todos os news_{n}.md gerados
```

### Parse de Parágrafos com Referências

O Markdown produzido pelo redator usa citações inline obrigatórias no padrão `[texto âncora](url)`. O workflow resolve cada URL citada contra o `raw_news_index` para enriquecer o parágrafo com `source_name`, `source_logo`, `source_news_title` e `source_news_url`. O resultado é um array de parágrafos estruturados prontos para renderização direta pelo frontend.

### Por que um artigo por tópico?

Pedir ao redator N artigos de uma vez em um único JSON aumenta a chance de o modelo "sair do schema" com respostas longas. Quebrando em chamadas individuais:

- Contexto reduzido por chamada → artigo único, fácil de validar
- Falha em um tópico não cancela os demais (erro é isolado com `warning`)
- Markdown puro elimina completamente o risco de JSON malformado

### Por que o Handoff do Classifier é Físico?

O `classifier_agent` produz um Markdown estruturado e um `after_model_callback` o salva em `news_classifier.md`. O workflow lê o arquivo e faz o `split` por `##` — cada seção vira o prompt isolado do redator. Isso evita passar o contexto completo de todas as notícias para o redator e elimina o risco de perda de contexto em sessões longas.

### Modelo Híbrido

| Agente | Modelo | Motivo |
|---|---|---|
| `classifier_agent` | `gemini-2.5-flash` | Tarefa analítica/categórica. Rápido e econômico. |
| `redator_agent` | `gemini-2.5-pro` | Tarefa criativa com impacto de mercado. Requer raciocínio de alta qualidade. |
| `editor_agent` | `gemini-2.5-flash` | Ordenação lógica e determinística. Rápido e focado em schema. |

### Resiliência — Retentativas Nativas

Os agentes têm `HttpRetryOptions` no `GenerateContentConfig`:

```python
retry_options=types.HttpRetryOptions(
    initial_delay=20,
    attempts=5,
    max_delay=60
)
```

---

## Modelo de Dados (Firestore)

### Input — `news_raw`

```json
{
  "processed": false,
  "title": "string",
  "content": "string",
  "link": "string",
  "thumbnail": "string | null",
  "source_name": "string",
  "source_logo": "string | null"
}
```

### Output — `news`

```json
{
  "type": "curated_article",
  "status": "published",
  "priority": "number (1 a N)",
  "title": "string — extraído do primeiro # do Markdown",
  "slug": "string — título em lowercase separado por hífens",
  "theme": "string — header ## da seção do classifier",
  "macrotheme": "economy | education | lifestyle | sports | entertainment | health",
  "thumbnail": {
    "url": "string — URL da og:image",
    "source_name": "string — nome do jornal de origem",
    "source_news_url": "string — URL do artigo de origem"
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
      "text": "string — texto limpo do parágrafo",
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

### Formato do Artigo Gerado pelo Redator (Markdown)

```markdown
# Título do Artigo

Parágrafo de abertura com [citação inline](https://url-fonte-1) referenciando a notícia.

## Subtítulo opcional

Parágrafo de desenvolvimento com [outra citação](https://url-fonte-2) embasando a afirmação.

## Referências
- https://url-fonte-1
- https://url-fonte-2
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
- `parse_article_to_structured`: valida extração de título (`#`), parágrafos, referências inline e limpeza de texto.
- `build_raw_news_index`: valida construção correta do índice a partir de raw_news_data.
- Workflow end-to-end: valida `batch.commit()` com documentos no novo contrato e limpeza dos `news_*.md`.
- Caso sem notícias: valida encerramento silencioso sem chamar os agentes.

---

## Dependências Principais

| Pacote | Versão | Uso |
|---|---|---|
| `google-adk` | ≥1.26 | Framework de agentes (Agent, InMemoryRunner, Callbacks) |
| `google-genai` | ≥0.2 | Tipos Gemini (HttpRetryOptions, Content, Part) |
| `firebase-admin` | ≥6.0 | SDK do Firestore (leitura e batch writes) |
| `pydantic` | ≥2.0 | Schemas `CuratedNewsSchema`, `Paragraph`, `SourceReference`, `Thumbnail` |
| `python-dotenv` | ≥1.0 | Carregamento das variáveis de ambiente |

---

## Troubleshooting

**`priority` sempre crescente (1, 2, 3...)**
- Indica falha no `editor_agent`, ativando o fallback determinístico por índice. Verifique os `audit_logs`.

**Erro de schema no Editor**
- O `editor_agent` usa `response_schema` do Pydantic, o que minimiza alucinações de formato. Se ocorrer, verifique a cota da API.

**"No new raw news to process."**
- Normal se o `financial_news_extractor` ainda não rodou ou não encontrou notícias hoje.
- Execute o extrator primeiro e verifique `news_raw` no Firestore.

**"No sections found in news_classifier.md"**
- O classifier não produziu seções `##`. Verifique o conteúdo do arquivo gerado.
- Pode indicar que as notícias brutas não tinham conteúdo suficiente para classificação.

**Artigo sem título (`No title found`)**
- O redator não começou a resposta com `# Título`. O artigo é ignorado com `warning`.
- Verifique os logs para ver o conteúdo bruto retornado pelo modelo.

**Parágrafos sem referências (`references: []`)**
- O redator não inseriu citações inline `[texto](url)` no parágrafo.
- Verifique se o prompt do redator foi aplicado corretamente e se as URLs das fontes estavam presentes na seção do classifier.

**`macrotheme` sempre `"economy"`**
- O classifier não incluiu o campo `**Macrotema:**` na seção. Verifique o `news_classifier.md` gerado.
- O valor `"economy"` é o fallback padrão para macrotemas ausentes ou inválidos.

**`thumbnail` sempre `null` nos artigos**
- Nenhuma das notícias raw referenciadas na seção possui `thumbnail`. Verifique se o extrator está salvando `og:image` corretamente em `news_raw`.

**Erro de quota da API do Google**
- Os retries nativos tentarão até 5 vezes com backoff de até 60s.
- Se persistir, verifique os limites da `GOOGLE_API_KEY` no AI Studio.

**`news_classifier.md` ou `news_*.md` não são criados**
- Verifique permissão de escrita na pasta `agents/financial_news_curator/`.
- Em ambientes containerizados, certifique-se de que o diretório de trabalho é gravável.
