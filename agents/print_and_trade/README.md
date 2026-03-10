# Print & Trade Agent

O **Print & Trade** é um agente de Inteligência Artificial especializado em análise técnica de curto prazo (Day Trade e Opções Binárias). Seu principal objetivo é receber a imagem de um gráfico financeiro em tempo real, interpretar o contexto do mercado e fornecer uma recomendação embasada em dados históricos e indicadores quantitativos, com latência mínima e alta assertividade.

## Como o Agente Raciocina

Em operações de curtíssimo prazo, analisar apenas a imagem de um candle é arriscado. O *Print & Trade* utiliza uma **Arquitetura Híbrida** para a tomada de decisão:

1. **Visão Computacional (LLM):** O modelo `gemini-2.5-pro` analisa a imagem enviada pelo usuário, identificando o ativo, o *timeframe* e o padrão visual (ex: um martelo se formando).
2. **Contexto Quantitativo (Tools):** O agente não chuta. Ele aciona ferramentas no backend (Python) para buscar o estado exato dos indicadores matemáticos naquele segundo.
3. **Validação Estatística (BigQuery):** O agente consulta o banco de dados histórico para saber: *"Quantas vezes esse padrão funcionou neste ativo, com este volume, nos últimos X dias?"*
4. **Veredito:** O cruzamento do visual com a estatística gera sempre uma recomendação final de Compra (Call) ou Venda (Put). Quando os sinais estiverem mistos, o agente ainda precisa escolher um lado e explicitar a confiança mais baixa.

---

## Ferramentas (Tools) Disponíveis

O agente foi equipado com três ferramentas principais que consultam o Google BigQuery para embasar suas decisões. O uso de ferramentas em código (ao invés de pedir ao LLM para escrever SQL) garante **velocidade**, **redução de custos** e **zero alucinação matemática**.

### 1. `get_current_indicators(symbol: str)`
Retorna o "Raio-X" exato do mercado no minuto atual.
* **O que faz:** Busca os últimos 150 minutos do ativo no BigQuery e calcula em milissegundos os principais indicadores técnicos usando a biblioteca `ta`.
* **Retorno:** RSI (14), MACD (Linha, Sinal e Histograma), Médias Móveis Exponenciais (EMA 20 e 50), Bandas de Bollinger e atributos derivados de regime como inclinação das médias, posição dentro das bandas, retornos recentes e volatilidade intraday.
* **Por que existe:** O LLM consegue "ver" se o preço subiu na imagem, mas não consegue calcular se o RSI está em 71.5 (sobrecomprado). A tool entrega a matemática pronta.

### 2. `get_key_levels(symbol: str)`
Identifica as trincheiras invisíveis do mercado (Suporte e Resistência).
* **Fonte principal:** `pc-open-capital-dev.sbx.mv_daily_volume_profile`
* **O que faz:** Usa a materialized view de volume profile dos últimos 15 dias para consolidar o volume negociado por nível de preço e cruza isso com o último preço do ativo.
* **Retorno:** As 3 zonas de suporte e 3 zonas de resistência mais fortes e mais próximas do preço atual.
* **Por que existe:** Um "Engolfo de Alta" no meio do nada não significa muito. O mesmo padrão em cima de um suporte com altíssimo volume histórico é uma forte indicação de compra.

### 3. `get_pattern_winrate(symbol: str, pattern_name: str)`
A "bola de cristal" baseada em probabilidade real para **Opções Binárias**.
* **Fonte principal:** `pc-open-capital-dev.sbx.vw_candles_with_patterns`
* **O que faz:** Consulta a view lógica de candles com padrões pré-calculados, filtra as ocorrências do padrão solicitado nos últimos 60 dias e verifica o que aconteceu no candle seguinte.
* **Padrões suportados:** `hammer`, `inverted_hammer`, `engulfing_bullish`, `engulfing_bearish`, `harami_bullish`, `harami_bearish`, `piercing_line`, `dark_cloud_cover`, `morning_star`, `evening_star`, `doji_dragonfly`, `doji_gravestone`, `shooting_star` (com aliases em PT/EN).
* **Retorno:** A taxa de vitória (*Win Rate*), total de ocorrências, quantidade de acertos históricos, direção esperada do padrão, `probability_of_success`, `confidence_score`, `statistical_confidence` e uma recomendação sempre direcional (`buy` ou `sell`).
* **Por que existe:** Para validar teses de curtíssimo prazo (como a próxima vela vai se comportar).

### 4. `get_trade_recommendation(symbol: str, pattern_name: str, visual_direction: str | None = None)`
Scorer determinístico do backend para **Day Trade**.
* **Fonte principal:** `pc-open-capital-dev.sbx.vw_pattern_future_candles` + indicadores atuais + níveis de preço.
* **O que faz:** Consolida, em uma única chamada, os indicadores atuais, a proximidade de suportes/resistências e o backtest do padrão em múltiplos cenários de risco/retorno (`1.5`, `1.7`, `1.85`, `2.0`).
* **Retorno:** Direção recomendada (`buy`, `sell` ou `stay_out`), `probability`, nível de confiança, melhor `risk_reward_ratio`, componentes do score, snapshot contextual e matriz histórica dos cenários testados.
* **Por que existe:** Para tirar do LLM a responsabilidade de arbitrar a confiança final e evitar que uma estatística crua e generalista derrube sinais com contexto técnico forte.

### 5. `get_day_trade_backtest(symbol: str, pattern_name: str, risk_reward_ratio: float)`
Simulador individual de operações institucionais para **Day Trade**.
* **Fonte principal:** `pc-open-capital-dev.sbx.vw_pattern_future_candles`
* **O que faz:** Mantém a simulação por cenário isolado para debug, auditoria e comparação.
* **Retorno:** Total de entradas acionadas, Wins, Losses, Win Rate real e a **Expectativa Matemática** daquele `risk_reward_ratio`.

## Regra de Decisão

A saída final do agente deve ser uma destas:

* **COMPRAR / Call**
* **VENDER / Put**
* **FICAR DE FORA**

Quando houver conflito entre leitura visual e dados quantitativos, o agente deve:

1. Priorizar a direção com maior probabilidade histórica.
2. Usar RSI, MACD, médias e suporte/resistência para desempatar.
3. Responder `FICAR DE FORA` caso o gráfico não permita identificar o ativo/timeframe com precisão ou a confiança final ficar abaixo de 65%.

## Contrato de Resposta

O payload final normalizado pelo agente segue este contrato JSON:

```json
{
  "decision": "compra",
  "probability": 71,
  "symbol": "PETR4",
  "identified_patterns": ["martelo"],
  "thesis": "Martelo em suporte com confirmacao."
}
```

Regras:
* `symbol` sai normalizado em maiúsculas.
* `identified_patterns` sai sempre em pt-BR, mesmo que o modelo responda em inglês (`morning star` -> `estrela da manhã`, `hammer` -> `martelo`).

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
