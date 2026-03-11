# KlariFeed News Creator Agent Workflow

Este componente é o **cérebro intelectual** do pipeline de curadoria de notícias do KlariFeed. Ele é a **Etapa 2** no fluxo `News Workflow` — transformando notícias brutas (`raw`) em artigos jornalísticos completos, autorais e estruturados, prontos para consumo pelo front-end e pelo KlariFeed Agent.

```
[Firestore: status=raw] → [klarifeed_workflow (SequentialAgent)] → [Firestore: status=published]
                                        │
                               ┌────────┴────────┐
                               ▼                 ▼
                       [classifier_agent]  [redator_agent]
                       (gemini-2.5-flash)  (gemini-2.5-pro)
                               │                 ▲
                               └── news_classifier.md ──┘
                                   (handoff físico em disco)
```

> Ver: `docs/News Workflow.png` para o diagrama completo de arquitetura.

---

## Responsabilidade

- Ler do Firestore todas as notícias com `status = raw` e `processed = False`.
- Classificar e agrupar por assunto via `classifier_agent`.
- Redigir um artigo curado por assunto via `redator_agent`.
- Persistir atomicamente os artigos finais e marcar as notícias originais como processadas.

---

## Arquitetura e Funcionamento

### Fluxo de Execução

```
1. workflow.py consulta o Firestore: news_collection WHERE status=raw AND processed=False
2. Monta o prompt inicial com os dados brutos em JSON
3. Dispara klarifeed_workflow.run(prompt)
   ├── Passo 1 — classifier_agent (gemini-2.5-flash):
   │     ├── Analisa todas as notícias brutas
   │     ├── Agrupa por assunto/tema correlacionado
   │     ├── Extrai polaridade/sentimento de cada grupo
   │     └── [after_model_callback] salva a saída em news_classifier.md (disco)
   │
   └── Passo 2 — redator_agent (gemini-2.5-pro):
         ├── [before_agent_callback] lê news_classifier.md e injeta no contexto
         ├── Para cada assunto identificado, redige um artigo analítico completo
         └── Retorna resposta em JSON estrito (CuratedNewsListSchema)
4. workflow.py parseia o JSON retornado
5. db.batch() — transação atômica:
   ├── Salva cada artigo curado em news_collection (status=published)
   └── Marca cada notícia raw original como processed=True
6. batch.commit() — persiste tudo ou nada
```

### Por que o Handoff é Físico (arquivo em disco)?

Contextos muito longos passados em memória de sessão tendem a causar **alucinações** — o LLM pode "esquecer" itens ou inventar informações não presentes no input. A solução:

1. O `classifier_agent` produz um Markdown bem estruturado.
2. Um `after_model_callback` intercepta a resposta e a salva em `news_classifier.md` (na pasta do agente).
3. Um `before_agent_callback` lê fisicamente o arquivo e o injeta como parte do prompt do `redator_agent`.
4. O `redator_agent` recebe explicitamente o conteúdo completo do arquivo, garantindo fidelidade total.

### Modelo Híbrido

| Agente | Modelo | Motivo |
|---|---|---|
| `classifier_agent` | `gemini-2.5-flash` | Tarefa analítica/categórica. Rápido e econômico; não requer criatividade profunda. |
| `redator_agent` | `gemini-2.5-pro` + Thinking | Tarefa criativa e de síntese jornalística complexa. Requer raciocínio de alta qualidade. |

### Resiliência — Retentativas Nativas

Ambos os agentes têm `HttpRetryOptions` configurados diretamente no `GenerateContentConfig`:

```python
retry_options=types.HttpRetryOptions(
    initial_delay=20,
    attempts=5,
    max_delay=60
)
```

Isso protege contra erros transitórios de quota e instabilidade de rede da API do Google sem nenhuma lógica manual de retry.

---

## Modelo de Dados (Firestore)

**Coleção:** `news_collection`

### Input (lido pelo workflow)

```json
{
  "status": "raw",
  "processed": false,
  "title": "string",
  "content": "string",
  "link": "string"
}
```

### Output (salvo pelo workflow após curadoria)

```json
{
  "type": "curated_article",
  "status": "published",
  "title": "string — título do artigo curado",
  "theme": "string — tema/assunto do agrupamento",
  "content": "string — artigo completo em Markdown",
  "references": ["url1", "url2", "..."],
  "published_at": "string — ISO-8601",
  "createdAt": "timestamp (UTC)"
}
```

**ID do documento:** `curadoria_YYYYMMDD_HHMMSS_<índice>` (gerado automaticamente).

### Schema Pydantic (`CuratedNewsListSchema`)

```python
class CuratedNewsSchema(BaseModel):
    title: str
    theme: str
    content: str           # Markdown completo
    references: List[str]  # URLs originais das notícias-fonte
    published_at: str      # ISO-8601

class CuratedNewsListSchema(BaseModel):
    articles: List[CuratedNewsSchema]
```

---

## Configuração

### Variáveis de Ambiente

Crie o arquivo `.env` a partir do modelo:

```bash
cp .env.sample .env
```

| Variável | Obrigatória | Descrição |
|---|---|---|
| `GOOGLE_API_KEY` | ✅ | Chave de acesso ao Google AI Studio (Gemini) |
| `GOOGLE_CLOUD_PROJECT` | ✅ | ID do projeto GCP onde o Firestore está instanciado |
| `GOOGLE_APPLICATION_CREDENTIALS` | Opcional | Caminho para o JSON da Service Account (somente local, se não usar ADC) |

### Autenticação GCP

- **Local (recomendado):** `gcloud auth application-default login`
- **Service Account (alternativa):** Defina `GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa.json`
- **Cloud Run:** Nenhuma configuração necessária — herda permissões da Service Account vinculada ao serviço.

---

## Como Executar

### Localmente

```bash
# 1. Crie e ative o ambiente virtual (se ainda não existir)
python -m venv .venv
source .venv/bin/activate

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure o .env
cp .env.sample .env
# edite .env com suas variáveis

# 4. Execute
python workflow.py
```

### Ordem de Execução no Pipeline

Este agente **deve ser executado após** o `financial_news_extractor`. O agendamento recomendado via Cloud Scheduler:

```
financial_news_extractor  → roda em: 6h, 8h, 10h, 14h, 16h, 18h
klarifeed_news_curator    → roda ~15 minutos depois de cada execução do extrator
```

### Como Google Cloud Run (Produção)

```bash
# Build e push da imagem
gcloud builds submit --tag gcr.io/PROJECT_ID/klarifeed-news-curator

# Deploy
gcloud run deploy klarifeed-news-curator \
  --image gcr.io/PROJECT_ID/klarifeed-news-curator \
  --region us-central1 \
  --set-env-vars "GOOGLE_API_KEY=...,GOOGLE_CLOUD_PROJECT=..."
```

---

## Testes

Os testes utilizam `pytest` e Mocks para validar o fluxo sequencial, o handoff físico via Markdown e a persistência atômica no Firestore. Execute a partir da **raiz do projeto**:

```bash
PYTHONPATH=$(pwd) agents/.venv/bin/pytest agents/financial_news_curator/tests/ -v
```

**Cobertura dos testes:**
- `after_model_callback`: valida que o arquivo `news_classifier.md` é criado com o conteúdo correto.
- `before_agent_callback`: valida que o conteúdo do arquivo é injetado no contexto antes do `redator_agent`.
- Workflow end-to-end: valida que o `batch.commit()` é chamado com os documentos corretos quando o `redator_agent` retorna uma `CuratedNewsListSchema` válida.
- Caso sem notícias: valida que o workflow encerra silenciosamente sem chamar os agentes.

---

## Dependências Principais

| Pacote | Versão | Uso |
|---|---|---|
| `google-adk` | ≥0.5 | Framework de agentes sequenciais (SequentialAgent, Callbacks) |
| `google-genai` | ≥0.5 | Tipos e configurações do Gemini (HttpRetryOptions, ThinkingConfig) |
| `firebase-admin` | ≥6.0 | SDK do Firestore (leitura e batch writes) |
| `pydantic` | ≥2.0 | Schema de validação do output JSON (`CuratedNewsListSchema`) |
| `python-dotenv` | ≥1.0 | Carregamento das variáveis de ambiente |

---

## Troubleshooting

**"No new raw news to process."**
- Normal se o `financial_news_extractor` ainda não rodou ou não encontrou notícias novas.
- Execute o extrator primeiro e verifique o Firestore.

**`Sequential workflow failed`**
- Erro de quota da API do Google: os retries nativos tentarão até 5 vezes com backoff. Verifique os limites da sua chave `GOOGLE_API_KEY`.
- Erro de autenticação GCP: confirme que as credenciais têm o papel `roles/aiplatform.user` e `roles/datastore.user`.

**`Failed to parse Redator response as JSON`**
- O `redator_agent` retornou uma resposta malformada. O `output_schema=CuratedNewsListSchema` força o Pydantic a validar, mas falhas de rede podem corromper a resposta. Os logs exibem o texto bruto para diagnóstico.

**`news_classifier.md` não é criado**
- Verifique se o processo tem permissão de escrita na pasta `agents/financial_news_curator/`.
- Em ambientes containerizados, certifique-se de que o volume/diretório de trabalho é gravável.
