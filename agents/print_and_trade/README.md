# Print & Trade Agent

O **Print & Trade** é um agente de Inteligência Artificial especializado em análise técnica de curto prazo (Day Trade e Opções Binárias). Seu principal objetivo é receber a imagem de um gráfico financeiro em tempo real, interpretar o contexto do mercado e fornecer uma recomendação embasada em dados históricos e indicadores quantitativos, com latência mínima e alta assertividade.

## Como o Agente Raciocina

Em operações de curtíssimo prazo, analisar apenas a imagem de um candle requer precisão. O *Print & Trade* utiliza o modelo **`gemini-2.5-flash`** (otimizado para velocidade) e opera de forma puramente visual:

1. **Visão Computacional (LLM):** Analisa a imagem do gráfico para identificar a estrutura de mercado, tendência atual, níveis de suporte/resistência e padrões de candlestick.
2. **Sem Uso de Ferramentas Externas:** Atualmente, o agente **não utiliza ferramentas (tools) de consulta a banco de dados ou indicadores externos**. Toda a análise é derivada exclusivamente do processamento da imagem enviada e do conhecimento interno do modelo.
3. **Frieza e Objetividade:** Suas recomendações são baseadas na confluência de fatores técnicos identificáveis visualmente e em contexto institucional (tamanho de pavios, volume visual, consolidação ou exaustão).
4. **Posicionamento Obrigatório & Guardrails:** O agente **deve sempre** assumir uma posição direcional clara (`COMPRA` ou `VENDA`). Contudo, o agente utiliza o guardrail de `FOTO_INVALIDA` nos casos em que a análise for inviável (ex: ativo não encontrado, falta de preços ou imagem fora do contexto financeiro).
5. **Cálculo de Incerteza (Edge):** Quando as informações para a operação estão presentes mas o sinal for fraco, o agente reflete a incerteza na probabilidade (`confidence`) do sinal.

---

## Regra de Decisão

O agente segue uma hierarquia de decisão rigorosa antes de fornecer qualquer recomendação:

1. **Validação de Domínio & Suficiência de Dados:** Se a imagem não for um gráfico financeiro (ex: foto de animais, objetos, paisagens) OU se for um gráfico mas faltar informações cruciais para a operação (como não ser possível identificar o ativo ou os níveis de preço), o agente deve retornar **`FOTO_INVALIDA`**.
2. **Análise Técnica:** Somente se os dados estiverem claros, o agente fornece obrigatoriamente uma recomendação de **`COMPRA`** ou **`VENDA`**. A opção de ficar de fora não existe se os dados estiverem visíveis; o agente tem o dever de se posicionar.

Quando o sinal for fraco, o agente reflete isso na probabilidade (`confidence`). 

Escala de confidence recomendada:
* **50-55:** sinal fraco
* **56-65:** sinal moderado
* **66-75:** sinal forte
* **76-90:** sinal muito forte

No caso do guardrail (`FOTO_INVALIDA`), a `confidence` será baixa e a tese (`main_reason`) vai justificar detalhadamente o motivo da recusa (se a foto era de outro domínio ou se faltaram dados como ticker/preços).

## Contrato de Resposta

O payload final normalizado pelo agente segue o contrato `FullTradeAnalysisContract` estruturado em JSON:

```json
{
  "signal": {
    "decision": "COMPRA",
    "confidence": 71,
    "technical_score": 85,
    "confluence": "3/5"
  },
  "market": {
    "symbol": "PETR4",
    "timeframe": "M5",
    "trend": "alta"
  },
  "analysis": {
    "patterns": [
      "martelo"
    ],
    "context": "descrição curta do contexto técnico",
    "main_reason": "motivo técnico principal do sinal"
  },
  "levels": {
    "support": [
      24.5
    ],
    "resistance": [
      26.0
    ]
  },
  "trade_setup": {
    "entry": 25.0,
    "stop_loss": 24.0,
    "targets": [
      {
        "label": "TP1",
        "price": 26.0,
        "probability": 75,
        "risk_reward": "1:1"
      }
    ]
  },
  "risk": {
    "invalidation": "condição que invalida o setup",
    "warnings": [
      "lista de riscos"
    ]
  }
}
```

Regras aplicadas no processamento da resposta:
* O `symbol` sai normalizado em maiúsculas (ex: "PETR4").
* A lista de `analysis.patterns` sai sempre em pt-BR, mesmo que o modelo responda ou identifique o padrão com nomes em inglês (`morning star` -> `estrela da manhã`, `hammer` -> `martelo`).

---

## Repositório de Ferramentas (Extra)

O arquivo `tools.py` no diretório do agente contém implementações de indicadores técnicos e consultas ao BigQuery. Embora estas funções **não estejam sendo chamadas pelo agente Gemini** no momento, elas servem como biblioteca de suporte para validações externas e futuras integrações quantitativas.

As ferramentas disponíveis em código são:
* `get_current_indicators`: Cálculo de RSI, MACD, EMA e Bollinger via dados do BigQuery.
* `get_key_levels`: Identificação de suportes e resistências baseada em volume profile.
* `get_day_trade_backtest`: Simulação de performance histórica de padrões.
* `get_trade_recommendation`: Scorer determinístico de sinais.

---

## Como Configurar e Utilizar

### 1. Pré-requisitos
Certifique-se de que o ambiente virtual está ativado e as dependências instaladas:
```bash
# Na raiz da pasta agents/
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Variáveis de Ambiente (local)
O agente precisa se comunicar com o seu projeto do Google Cloud. Crie ou edite o arquivo `.env` (baseado no `.env.sample` se existir) ou garanta que as variáveis abaixo estão exportadas no seu ambiente:

```env
GOOGLE_GENAI_USE_VERTEXAI=True
GOOGLE_CLOUD_LOCATION=global
GOOGLE_CLOUD_PROJECT=seu-id-do-gcp
CEDRO_DATASET=seu_dataset_no_bq
CEDRO_TABLE=market_candles_1m
```

Importante:
* Não use aspas, quebra de linha ou espaços ocultos no `GOOGLE_CLOUD_PROJECT`.
* Em Cloud Run, configure essas variáveis via `--set-env-vars`.

### 3. Otimização do BigQuery (Crucial)
Para que o agente responda rápido (e para que o GCP não cobre fortunas por varrer tabelas gigantes a cada pergunta), é altamente recomendado criar as Views Materializadas e Lógicas.

Rodar o script SQL fornecido no console do GCP:
* Arquivo: `setup_bq_optimizations.sql`
* **Importante:** Altere `seu-projeto.seu_dataset` para os nomes reais do seu ambiente antes de rodar.

### 4. Executando o Agente localmente
O agente foi construído usando o `google-adk`. Ele pode ser instanciado e invocado localmente:

```python
from agents.print_and_trade.agent import root_agent

# Exemplo de chamada (passando a imagem e a instrução)
# (A implementação exata de passagem de imagem depende do seu framework de frontend/API)
resposta = root_agent.run("Analise este gráfico da PETR4. Devo comprar ou vender?")
print(resposta)
```

## Deploy no Cloud Run

Na pasta `agents/`:

```bash
PROJECT_ID=pc-open-capital-dev \
REGION=us-central1 \
SERVICE_NAME=print-and-trade-dev \
RUNTIME_SA=agents@pc-open-capital-dev.iam.gserviceaccount.com \
ENV_VARS='GOOGLE_GENAI_USE_VERTEXAI=True,GOOGLE_CLOUD_PROJECT=pc-open-capital-dev,GOOGLE_CLOUD_LOCATION=global,CEDRO_DATASET=sbx,CEDRO_TABLE=market_candles_1m' \
DEPLOY_FLAGS='--allow-unauthenticated' \
./deploy_cloud_run.sh print_and_trade
```

## Teste de Integração (Cloud Run)

Os testes remotos do `print_and_trade` estão em:

- `print_and_trade/tests/test_agent_engine_interaction.py`
- `print_and_trade/tests/test_agent.py` (entrypoint curto)

O teste executa o fluxo:

1. Cria sessão em `/apps/print_and_trade/users/{user}/sessions/{id}`.
2. Envia uma imagem de gráfico com a pergunta: *"Com base nessa imagem, devo comprar ou não?"*.
3. Exibe no terminal o `SESSION_ID` e a `AGENT_RESPONSE`.

### Como rodar

Na pasta `ia-finance-app/agents`:

```bash
uv run python -m pytest -q print_and_trade/tests/test_agent.py -s
```

Ou direto no arquivo principal:

```bash
uv run python -m pytest -q print_and_trade/tests/test_agent_engine_interaction.py -s
```

### Configurações usadas no teste

- `ADK_API_BASE_URL` default: `https://print-and-trade-dev-1045153646506.us-central1.run.app`
- Imagem padrão: `ia-finance-app/docs/trades/foto-pc-6.jpeg`.
- Para trocar a imagem:

```bash
TEST_IMAGE_PATH="/caminho/para/imagem.jpg" uv run python -m pytest -q print_and_trade/test_agent.py -s
```

### Pré-requisitos para o teste remoto

- Dependências instaladas no ambiente (`uv` / `.venv`).
- Se o serviço não estiver público, usar token:

```bash
CLOUD_RUN_ID_TOKEN="$(gcloud auth print-identity-token)" \
uv run python -m pytest -q print_and_trade/test_agent.py -s
```

## Próximos Passos (Evolução)
* **Tool de Notícias Macro:** Integrar uma API de calendário econômico para que o agente aborte recomendações minutos antes de notícias de alto impacto (ex: Payroll).
* **Cache em Memória (Redis):** Fazer as tools de indicadores e suporte/resistência baterem em um Redis antes de irem pro BigQuery, reduzindo a latência de ~500ms para ~5ms.