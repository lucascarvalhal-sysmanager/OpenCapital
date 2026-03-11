# Financial News Extractor Job

Este componente é um **Cron Job** autônomo e sem estado responsável por alimentar o pipeline de curadoria de notícias do KlariFeed. Ele é a **Etapa 1** no fluxo `News Workflow` — extraindo o conteúdo bruto das fontes RSS e persistindo-o no Firestore para posterior processamento pelos Agentes de IA.

```
[RSS Feeds] → (CRON) → [financial_news_extractor] → [Firestore: news_collection / status=raw]
```

> Ver: `docs/News Workflow.png` para o diagrama completo de arquitetura.

---

## Responsabilidade

- Varrer todos os feeds RSS configurados sem limite de quantidade de itens.
- Garantir **idempotência**: nunca salvar uma notícia cujo link já existe no banco.
- Extrair o **texto integral** da página (limpando menus, anúncios e rodapés) via `trafilatura`.
- Persistir cada notícia no Firestore com status `raw` e `processed = False`.

## Arquitetura e Funcionamento

### Fluxo de Execução

```
1. Lê a variável RSS_FEEDS (lista de URLs separadas por vírgula)
2. Para cada feed:
   a. Parseia os itens via feedparser
   b. Para cada item, consulta o Firestore: link já existe? → pula
   c. Tenta extração full-text via trafilatura.fetch_url()
   d. Se trafilatura falhar (site com bloqueio), faz fallback com requests + User-Agent
   e. trafilatura.extract() limpa o HTML e retorna somente o corpo textual
   f. Persiste no Firestore (news_collection) com status=raw, processed=False
```

### Decisões de Design

| Decisão | Justificativa |
|---|---|
| `trafilatura` em vez de BeautifulSoup | Superior na limpeza de boilerplates de portais complexos (CNBC, Valor Econômico, InfoMoney) |
| Fallback `requests` + User-Agent | Contorna sites que bloqueiam o fetch nativo do trafilatura |
| Idempotência por `link` no Firestore | Permite re-execuções sem gerar duplicatas, sem necessidade de estado local |
| Sem limite top-N de itens | Todos os itens inéditos do feed são capturados a cada execução |
| Truncamento em 15.000 caracteres | Protege contra artigos excepcionalmente longos que possam estourar a janela de contexto dos agentes downstream |

---

## Modelo de Dados (Firestore)

**Coleção:** `news_collection`

Cada documento salvo pelo extrator tem o seguinte formato:

```json
{
  "title": "string — título original da notícia no feed",
  "link": "string — URL canônica (chave de idempotência)",
  "published": "string — data de publicação conforme o feed RSS",
  "content": "string — texto integral extraído (máx. 15.000 chars)",
  "source": "string — URL do feed RSS de origem",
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
| `GOOGLE_APPLICATION_CREDENTIALS` | Opcional | Caminho para o JSON da Service Account (somente local, se não usar ADC) |

**Exemplo de `RSS_FEEDS`:**
```env
RSS_FEEDS="https://www.infomoney.com.br/feed/,https://feeds.a.dj.com/rss/RSSMarketsMain.xml,https://cnbc.com/id/100003114/device/rss/rss.html"
```

### Autenticação GCP

- **Local (recomendado):** `gcloud auth application-default login`
- **Service Account (alternativa):** Defina `GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa.json`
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
# 1. Crie e ative o ambiente virtual (se ainda não existir)
python -m venv .venv
source .venv/bin/activate

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure o .env
cp .env.sample .env
# edite .env com suas variáveis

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
- Idempotência: links já existentes no mock do Firestore são ignorados.
- Fallback de extração: simula falha do `trafilatura.fetch_url` e valida ativação do `requests`.
- Persistência: valida que o payload salvo contém todos os campos obrigatórios com os tipos corretos.

---

## Dependências Principais

| Pacote | Versão | Uso |
|---|---|---|
| `feedparser` | ≥6.0 | Parse de feeds RSS/Atom |
| `trafilatura` | ≥1.6 | Extração full-text de páginas web |
| `requests` | ≥2.31 | Fallback HTTP com User-Agent customizado |
| `firebase-admin` | ≥6.0 | SDK do Firestore |
| `python-dotenv` | ≥1.0 | Carregamento das variáveis de ambiente |

---

## Troubleshooting

**Job não salva nenhuma notícia:**
- Verifique se `RSS_FEEDS` está preenchido no `.env`.
- Confirme que as credenciais GCP têm permissão de escrita no Firestore (`roles/datastore.user`).
- Verifique os logs — feeds inválidos geram `WARNING` mas não interrompem o Job.

**Conteúdo de notícias vazio (`content = None`):**
- O site pode ter proteção anti-bot. O fallback com `requests` e User-Agent tenta contornar isso.
- Notícias sem conteúdo extraível são silenciosamente ignoradas (não persistidas).

**Notícias duplicadas no banco:**
- A consulta de idempotência verifica `link`. Certifique-se de que o campo `link` está indexado no Firestore para performance em produção.
