# KlariFeed Analyst Agent

Este componente é o **motor de conversação** do KlariFeed. Ele é a **Etapa 3** no fluxo `News Workflow` — permitindo que o usuário converse com uma notícia curada, onde o agente aprofunda análises navegando pelas fontes referenciadas.

```
[Firestore: news] → (backend injeta no state) → [klarifeed_analyst] → conversa com o usuário
                                                         │
                                              [tool: read_article(url)]
                                                         │
                                              trafilatura.fetch_url()
                                                         │
                                              conteúdo truncado (4.000 chars)
```

---

## Responsabilidade

- Receber o artigo curado no **state da sessão** como variável `{news}`.
- Conversar com o usuário sobre o artigo, considerando seu perfil de investidor.
- Navegar pelas fontes referenciadas sob demanda, usando a tool `read_article`.
- Citar as fontes de forma natural nas respostas.

---

## Arquitetura e Funcionamento

### Fluxo de Execução

```
1. Backend inicializa a sessão ADK com o state:
   - news         ← artigo curado formatado como texto
   - userName, experienceYears, riskToleranceLevel,
     investmentProfile, investmentMode, marketKnowledge ← perfil do usuário

2. Usuário envia mensagem sobre o artigo

3. KlariFeed Analyst (gemini-2.5-flash):
   - Responde com base no artigo em contexto (state)
   - Se precisar de detalhes de uma fonte referenciada:
       a. Chama read_article(url) com a URL da referência
       b. Recebe trecho de até 4.000 chars
       c. Incorpora a informação na resposta com citação
```

### Gestão da Janela de Contexto

O principal desafio conversacional é não sobrecarregar o contexto do modelo. A estratégia adotada é **lazy loading via tool**:

| O que fica no contexto inicial | O que é carregado sob demanda |
|---|---|
| Artigo curado completo (texto estruturado) | Conteúdo de fontes referenciadas |
| Lista de referências (título + URL) | Máx. 4.000 chars por artigo buscado |
| Perfil do usuário | Somente quando o modelo decide chamar a tool |

O agente só busca uma fonte quando o usuário ou o raciocínio do modelo exige — nunca de forma especulativa. Isso mantém o contexto enxuto mesmo em conversas longas.

### Tool: `read_article`

```python
read_article(url: str) -> dict
```

**Funcionamento:**
1. Chama `trafilatura.fetch_url(url)` para baixar a página
2. Se o trafilatura falhar (site com bloqueio), faz fallback com `requests` + User-Agent
3. Extrai o corpo textual com `trafilatura.extract()` (sem comentários, sem tabelas)
4. Retorna o conteúdo truncado em **4.000 caracteres**

**Retorno:**
```json
{ "url": "https://...", "content": "texto extraído..." }
```
ou em caso de falha:
```json
{ "url": "https://...", "error": "Falha ao acessar o artigo: ..." }
```

**Quando o agente usa:**
- Usuário pede detalhes além do artigo em contexto
- Confirmar ou aprofundar um dado citado nas fontes
- Usuário pergunta especificamente sobre o que uma fonte disse

**Quando o agente NÃO usa:**
- Perguntas gerais de mercado que o modelo já sabe
- Especulações sem razão clara
- URLs fora das referências do artigo em contexto

### Modelo e Configuração

| Parâmetro | Valor | Motivo |
|---|---|---|
| Modelo | `gemini-2.5-flash` | Conversacional, rápido, custo-efetivo para múltiplos turnos |
| Temperature | `0.8` | Respostas analíticas com personalidade |
| BuiltInPlanner | `include_thoughts=True` | Raciocínio explícito antes de decidir chamar a tool |
| Retries | 10 tentativas | Alta resiliência para sessões longas |

---

## State da Sessão

O backend é responsável por inicializar a sessão ADK com as seguintes variáveis de estado:

| Variável | Tipo | Descrição |
|---|---|---|
| `news` | `string` | Artigo curado formatado como texto (título + parágrafos + referências) |
| `userName` | `string` | Nome do usuário |
| `experienceYears` | `number` | Anos de experiência em investimento |
| `riskToleranceLevel` | `number (1-5)` | Tolerância a risco (1 = conservador, 5 = arrojado) |
| `investmentProfile` | `string` | Perfil de investimento (ex: conservador, moderado, arrojado) |
| `investmentMode` | `string` | Modo de investir (ex: ativo, passivo) |
| `marketKnowledge` | `string` | Nível de conhecimento de mercado |

### Formatação do campo `news`

O backend deve formatar o documento da coleção `news` do Firestore em texto antes de inserir no state. Exemplo de formatação recomendada:

```
# Título do Artigo

Parágrafo 1 do artigo...

Parágrafo 2 do artigo...

## Referências
- [Nome da Fonte 1](https://url-1): Título da notícia fonte 1
- [Nome da Fonte 2](https://url-2): Título da notícia fonte 2
```

---

## Configuração

### Variáveis de Ambiente

```bash
cp .env.sample .env
```

```env
# Agent Configurations
GOOGLE_GENAI_USE_VERTEXAI=   # True para usar Vertex AI; deixe vazio para usar Google AI Studio
GOOGLE_CLOUD_LOCATION=       # Região GCP (ex: us-central1). Obrigatório se VERTEXAI=True
GOOGLE_CLOUD_PROJECT=        # ID do projeto GCP. Obrigatório se VERTEXAI=True
```

| Variável | Obrigatória | Descrição |
|---|---|---|
| `GOOGLE_GENAI_USE_VERTEXAI` | Condicional | `True` para autenticar via Vertex AI. Se vazio, usa Google AI Studio (requer `GOOGLE_API_KEY` no ambiente) |
| `GOOGLE_CLOUD_LOCATION` | Se Vertex AI | Região do endpoint Vertex AI (ex: `us-central1`) |
| `GOOGLE_CLOUD_PROJECT` | Se Vertex AI | ID do projeto GCP onde o Vertex AI está habilitado |

---

## Como Executar

### Localmente (ADK Dev UI)

```bash
cd agents

# Com uv
uv run adk web

# Ou com pip
pip install -r klarifeed_analyst/requirements.txt
adk web
```

Acesse `http://localhost:8000`, selecione `klarifeed_analyst` e inicialize a sessão com o state do artigo.

## Teste de Integração (Cloud Run)

Arquivos:
- `klarifeed_analyst/test_agent_engine_interaction.py`
- `klarifeed_analyst/test_agent.py`

O teste valida a criação de sessão com estado (artigo e perfil do usuário) e o fluxo de resposta via `/run` no serviço deployed.

### Como rodar
Na pasta `ia-finance-app/agents`:

```bash
# Se o serviço exigir autenticação
export CLOUD_RUN_ID_TOKEN="$(gcloud auth print-identity-token)"

uv run python -m pytest -q klarifeed_analyst/test_agent.py -s
```

### Integração com o Backend (FastAPI)

O agente é exposto via ADK como um serviço. O backend inicializa a sessão com o state do artigo e do perfil do usuário antes de encaminhar as mensagens:

```python
# Exemplo de inicialização de sessão no backend
session = await runner.session_service.create_session(
    app_name="klarifeed_analyst",
    user_id=user_id,
    state={
        "news": formatted_article,
        "userName": user.name,
        "experienceYears": user.experience_years,
        "riskToleranceLevel": user.risk_tolerance,
        "investmentProfile": user.investment_profile,
        "investmentMode": user.investment_mode,
        "marketKnowledge": user.market_knowledge,
    }
)
```

---

## Dependências Principais

| Pacote | Versão | Uso |
|---|---|---|
| `google-adk` | ≥1.26 | Framework de agentes (Agent, BuiltInPlanner, InMemoryRunner) |
| `google-genai` | ≥1.65 | Tipos Gemini (ThinkingConfig, HttpRetryOptions) |
| `trafilatura` | ≥2.0 | Extração full-text das páginas referenciadas |
| `requests` | ≥2.32 | Fallback HTTP com User-Agent customizado |
| `python-dotenv` | ≥1.0 | Carregamento das variáveis de ambiente |
| `aiohttp` | ≥3.12 | Cliente HTTP assíncrono (ADK) |

---

## Troubleshooting

**Agente não encontra as referências do artigo**
- Verifique se o campo `news` no state inclui a seção `## Referências` com as URLs formatadas.
- O agente lê as URLs disponíveis diretamente do texto do artigo em contexto.

**`read_article` retorna `error`**
- O site pode ter proteção anti-bot que bloqueia tanto o trafilatura quanto o requests.
- O agente recebe o erro descritivo e continua a conversa informando o usuário sobre a limitação.

**Respostas muito longas ou desconexas**
- O `BuiltInPlanner` com `include_thoughts=True` pode aumentar a latência em trocas simples.
- Para casos de uso de resposta rápida, considere desabilitar o planner.

**Sessão sem state correto**
- Confirme que o backend está injetando todos os campos obrigatórios no state antes de iniciar a sessão.
- Campos ausentes resultam em substituição pela string vazia no prompt.

