# Financial News Extractor Job

Este componente é um **Cron Job** autônomo e sem estado responsável por alimentar o pipeline de curadoria de notícias do KlariFeed. Ele é a **Etapa 1** no fluxo `News Workflow` — extraindo o conteúdo bruto das fontes RSS e persistindo-o no Firestore para posterior processamento pelos Agentes de IA.

```
[RSS Feeds] → (CRON) → [financial_news_extractor] → [Firestore: news_raw]
```

> Ver: `docs/News Workflow.png` para o diagrama completo de arquitetura.

---

## Responsabilidade

- Varrer os feeds RSS configurados filtrando **apenas notícias do dia atual** (UTC).
- Garantir **idempotência**: nunca salvar uma notícia cujo link já existe no banco.
- Extrair o **texto integral** da página (limpando menus, anúncios e rodapés) via `trafilatura`.
- Extrair a **foto de capa** (`og:image`) do HTML já baixado de cada artigo.
- Extrair o **nome** e o **logo** do jornal a partir dos metadados de canal do feed RSS.
- Persistir cada notícia em `news_raw` com `processed = False`.

## Arquitetura e Funcionamento

### Fluxo de Execução

```
1. Lê a variável RSS_FEEDS (lista de URLs separadas por vírgula)
2. Calcula today = data atual em UTC
3. Para cada feed:
   a. Parseia os metadados do canal via feedparser (source_name, source_logo)
   b. Para cada item:
      i.  published_parsed != today → pula  (filtro de data)
      ii. link já existe em news_raw → pula  (delta/idempotência)
      iii. Tenta extração full-text via trafilatura.fetch_url()
      iv. Se trafilatura falhar (site com bloqueio), faz fallback com requests + User-Agent
      v.  trafilatura.extract() limpa o HTML e retorna somente o corpo textual
      vi. extract_thumbnail() extrai og:image do HTML baixado via regex
      vii. Persiste em news_raw com processed=False
```

### Decisões de Design

| Decisão | Justificativa |
|---|---|
| Filtro por `published_parsed == today` | Impede que execuções do job varram histórico inteiro do feed — apenas notícias do dia são relevantes |
| Idempotência por `link` no Firestore | Permite re-execuções no mesmo dia sem gerar duplicatas |
| `trafilatura` em vez de BeautifulSoup | Superior na limpeza de boilerplates de portais complexos (CNBC, Valor Econômico, InfoMoney) |
| Fallback `requests` + User-Agent | Contorna sites que bloqueiam o fetch nativo do trafilatura |
| Truncamento em 15.000 caracteres | Protege contra artigos excepcionalmente longos que possam estourar a janela de contexto dos agentes downstream |
| `og:image` via regex no HTML | Extrai a foto de capa sem dependência adicional — o HTML já está baixado para extração de texto |
| `source_name`/`source_logo` do canal RSS | Os metadados do canal (`<title>`, `<image>`) identificam o jornal de origem sem necessidade de mapeamento manual |

---

## Modelo de Dados (Firestore)

**Coleção:** `news_raw`

Cada documento salvo pelo extrator tem o seguinte formato:

```json
{
  "title": "string — título original da notícia no feed",
  "link": "string — URL canônica (chave de idempotência)",
  "published": "string — data de publicação conforme o feed RSS",
  "content": "string — texto integral extraído (máx. 15.000 chars)",
  "thumbnail": "string | null — URL da og:image da página do artigo",
  "source": "string — URL do feed RSS de origem",
  "source_name": "string — nome do jornal extraído do canal RSS",
  "source_logo": "string | null — URL do logo do jornal extraído do canal RSS",
  "status": "raw",
  "processed": false,
  "createdAt": "timestamp (UTC)"
}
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
| `RSS_FEEDS` | ✅ | Lista de URLs de feeds RSS, separadas por vírgula |
| `GOOGLE_CLOUD_PROJECT` | ✅ | ID do projeto GCP onde o Firestore está instanciado |
| `FIREBASE_SERVICE_ACCOUNT_PATH` | Opcional | Caminho para o JSON da Service Account. Se vazio, usa ADC |

**Exemplo de `RSS_FEEDS`:**
```env
RSS_FEEDS="https://www.infomoney.com.br/feed/,https://feeds.a.dj.com/rss/RSSMarketsMain.xml,https://cnbc.com/id/100003114/device/rss/rss.html"
```

### Autenticação GCP

- **Local (recomendado):** `gcloud auth application-default login` — deixe `FIREBASE_SERVICE_ACCOUNT_PATH` vazio.
- **Service Account explícita:** Defina `FIREBASE_SERVICE_ACCOUNT_PATH=/path/to/sa.json`.
- **Cloud Run:** Nenhuma configuração necessária — herda permissões da Service Account vinculada ao Job.

---

## Fontes Monitoradas (Padrão)

### Nacionais (Brasil)

| Fonte | Foco |
|---|---|
| G1 Economia | Notícias econômicas gerais |
| UOL Economia | Mercado e finanças pessoais |
| Folha de S.Paulo (Mercado) | Negócios e economia corporativa |
| Agência Brasil (Economia) | Notícias institucionais e oficiais |
| InfoMoney (Mercados) | Bolsa de valores e ativos |
| MoneyTimes | Notícias de última hora para investidores |
| Valor Econômico (Finanças) | Referência em finanças e banking |
| Investing.com Brasil | Dados e análises de mercado |

### Internacionais (Inglês)

| Fonte | Foco |
|---|---|
| CNBC News | Negócios e mercados globais |
| Yahoo Finance | Cobertura de mercados e portfólios |
| MarketWatch | Insights e movimentos de mercado |

---

## Como Executar

### Localmente

```bash
# 1. Instale as dependências
pip install -r requirements.txt

# 2. Configure o .env
cp .env.sample .env
# edite .env com suas variáveis

# 3. Autentique no GCP (se não usar Service Account)
gcloud auth application-default login

# 4. Execute
python job.py
```

### Como Google Cloud Run Job (Produção)

O Job é containerizado e acionado via **Cloud Scheduler** nos horários: `6, 8, 10, 14, 16, 18h` (conforme diagrama de arquitetura).

```bash
# Build e push da imagem
gcloud builds submit --tag gcr.io/PROJECT_ID/financial-news-extractor

# Deploy como Cloud Run Job
gcloud run jobs create financial-news-extractor \
  --image gcr.io/PROJECT_ID/financial-news-extractor \
  --region us-central1 \
  --set-env-vars "RSS_FEEDS=...,GOOGLE_CLOUD_PROJECT=..."

# Execução manual (teste)
gcloud run jobs execute financial-news-extractor --region us-central1
```

---

## Testes

Os testes unitários validam a extração, a idempotência e a persistência no banco com Mocks do Firebase. Execute a partir da **raiz do projeto**:

```bash
PYTHONPATH=$(pwd) agents/.venv/bin/pytest jobs/financial_news_extractor/tests/ -v
```

**Cobertura dos testes:**
- Filtro de data: entradas com `published_parsed` de dias anteriores são ignoradas.
- Idempotência: links já existentes no mock do Firestore são ignorados.
- Fallback de extração: simula falha do `trafilatura.fetch_url` e valida ativação do `requests`.
- Persistência: valida que o payload salvo contém todos os campos obrigatórios com os tipos corretos.

---

## Dependências Principais

| Pacote | Versão | Uso |
|---|---|---|
| `feedparser` | ≥6.0 | Parse de feeds RSS/Atom (inclui `published_parsed`, metadados do canal) |
| `trafilatura` | ≥1.6 | Extração full-text de páginas web |
| `requests` | ≥2.31 | Fallback HTTP com User-Agent customizado |
| `firebase-admin` | ≥6.0 | SDK do Firestore |
| `python-dotenv` | ≥1.0 | Carregamento das variáveis de ambiente |

---

## Troubleshooting

**Job não salva nenhuma notícia:**
- Verifique se os feeds têm notícias publicadas hoje — o filtro de data é estrito.
- Confirme que `RSS_FEEDS` está preenchido no `.env`.
- Confirme que as credenciais GCP têm permissão de escrita no Firestore (`roles/datastore.user`).

**Conteúdo de notícias vazio (`content = None`):**
- O site pode ter proteção anti-bot. O fallback com `requests` e User-Agent tenta contornar isso.
- Notícias sem conteúdo extraível são silenciosamente ignoradas (não persistidas).

**`thumbnail` sempre `null`:**
- O site pode não ter meta tag `og:image`, ou pode usar atributos em ordem não convencional.
- O campo é opcional — a ausência não impede a persistência da notícia.

**`source_name` ou `source_logo` vazios:**
- O feed RSS não inclui os metadados de canal `<title>` ou `<image>`. Comportamento normal para alguns feeds menores.

**Notícias duplicadas no banco:**
- A consulta de idempotência verifica `link`. Certifique-se de que o campo `link` está indexado no Firestore para performance em produção.
 