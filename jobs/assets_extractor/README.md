# Extrator Real-Time de Cotações (Cedro Socket -> BigQuery)

Este diretório contém o motor de extração de dados em tempo real integrado à API de Socket da Cedro Technologies (Crystal Data Feed). Ele foi desenhado para alimentar o Data Lakehouse (BigQuery) de uma aplicação de Inteligência Artificial Financeira.

---

## Objetivo

O objetivo principal deste extrator é realizar a **captura contínua** de cotações financeiras em tempo real, recebendo ticks via streaming (comando `SQT`) e agregando-os em *Candlesticks* de 1 minuto (Abertura, Máxima, Mínima, Fechamento e Volume), persistindo essas informações de forma estruturada, particionada e clusterizada no Google BigQuery.

Estes dados servem como base de conhecimento "quente" para monitoramento de mercado, alimentação de Agentes de IA baseados em LLMs e detecção de padrões em tempo real.

---

## Arquitetura e Funcionalidades Técnicas

A comunicação com a API da Cedro é feita via **Socket TCP bruto (Telnet)**. O extrator opera com múltiplas conexões simultâneas e implementa padrões de resiliência de nível de produção:

1. **Multi-Servidor com Failover Automático:**
   * O extrator mantém conexões em dois grupos de servidores: **B3** (ações, futuros, índices, ETFs) e **Forex/Moedas** (pares cambiais e moedas BACEN).
   * Cada grupo possui um servidor primário e um servidor de failover. Se o primário cair, a reconexão é feita automaticamente no servidor secundário.
   * B3: `cd302.cedrotech.com` → failover `cd102.cedrotech.com` (modo delay)
   * Forex/Moedas: `datafeed1.cedrotech.com` → failover `datafeed2.cedrotech.com` (modo real-time)
2. **Threads Independentes por Mercado:**
   * Cada grupo de servidores opera em sua própria thread de escuta (`socket_listener_thread`), isolando falhas de rede entre mercados.
   * Uma thread dedicada (`bq_writer_thread`) gerencia a persistência no BigQuery a cada virada de minuto.
3. **Agregação de Candles em Memória:**
   * Os ticks recebidos via `SQT` são agregados em candles OHLCV de 1 minuto em um dicionário compartilhado (`candles_atuais`), protegido por lock para thread-safety.
   * Na virada de cada minuto, os candles são "fotografados", enviados ao BigQuery e resetados para o próximo minuto.
4. **Deduplicação no BQ Writer:**
   * Reconexões TCP podem causar reenvio de snapshots pelo servidor da Cedro, gerando candles duplicados.
   * O writer mantém um conjunto (`candles_ja_salvos`) que rastreia cada `symbol+timestamp` já enviado ao BigQuery, filtrando duplicatas antes da inserção.
   * Chaves com mais de 5 minutos são automaticamente removidas para evitar consumo excessivo de memória.
5. **Parsing e Tipagem:**
   * Os dados brutos da Cedro (Ex: `T:PETR4:101758:2:35.50:8:1500:9:50000:10:1750000.0:13:34.8!`) são processados e convertidos para o schema padrão do BQ (nomes em inglês, tratamento de datas e conversão de strings para Float/Int).

---

## Nuances da Extração: Volumetria e Liquidez

Ao analisar os dados extraídos no BigQuery, é comum notar que ativos diferentes possuem **quantidades diferentes de candles** no mesmo período analisado.

**Isso é um comportamento esperado e reflete a realidade do mercado financeiro.**

### Por que a quantidade de candles varia?

No padrão de dados *Tick-by-Tick* ou agrupamento Intraday, **um candle de 1 minuto só é gerado e registrado no banco de dados se houver ocorrido pelo menos 1 negócio (trade) naquele minuto exato.**

* **Liquidez (PETR4 vs ENEV3):** Ativos altamente líquidos (ex: Petrobras - PETR4, Vale - VALE3) possuem dezenas de negócios a cada segundo. Portanto, é quase garantido que eles gerem 1 candle para cada minuto do pregão (aprox. 420 candles por dia). Ativos de média ou baixa liquidez (ex: Eneva - ENEV3) podem passar minutos inteiros sem nenhuma transação. Nestes casos, a B3/Cedro não emite um candle "vazio" (com volume zero); o minuto simplesmente não existirá na base de dados.
* **Leilões (Auctions):** O horário de abertura varia. Ações muito negociadas podem abrir exatamente às 10h00, enquanto outras podem ficar em leilão até 10h15. Isso gera uma diferença na contagem de candles no início do dia.
* **Suspensões (Halts):** Notícias relevantes podem fazer a B3 congelar a negociação de um ativo específico por vários minutos durante o dia (Fato Relevante). Durante esse congelamento, não há emissão de candles para aquele ativo, criando um "buraco" temporal natural no histórico.
* **Forex 24h:** Os pares Forex operam 24 horas de segunda a sexta, gerando significativamente mais candles por dia (~1.440) em comparação com ações da B3 (~420). Nos fins de semana, o mercado Forex fecha e os servidores da Cedro desativam os objetos.

> 💡 **Impacto para a IA:** Ao processar esses dados (Backtesting ou ML), se o sistema não encontrar um candle no minuto `11:24`, ele deve assumir a técnica de *Forward Fill*, considerando que o preço no minuto `11:24` se manteve igual ao fechamento (close) do último candle conhecido (ex: `11:23`).

---

## Ativos Monitorados

### B3 — Ações, Futuros, Índices e ETFs (84 ativos)
* **69 Ações:** PETR4, VALE3, ITUB4, BBDC4, BBAS3, ABEV3, WEGE3, entre outras.
* **7 Futuros BM&F:** WINJ26, WINM26, DOLJ26, DOLK26, WDOJ26, WDOK26, WDOM26.
* **4 Índices:** IBOV, IFIX, SMLL, IDIV.
* **4 ETFs:** BOVA11, SMAL11, IVVB11, HASH11.

### Forex e Moedas (42 ativos)
* **28 Pares Forex:** EURUSD, GBPUSD, USDJPY, AUDUSD, entre outros.
* **14 Moedas:** DOLCM, EURCM, GBPCM, USD, GBP, JPY, CHF, AUD, CAD, NZD, CNY, MXN, ARS, ZAR.

---

## Como Executar

### Pré-requisitos
1. Python 3.9+ instalado.
2. Variáveis de ambiente configuradas no arquivo `.env` (credenciais da Cedro e do GCP). Consulte o `.env.sample` para referência.
3. Chave da Service Account do Google Cloud exportada no ambiente:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/caminho/para/chave-gcp.json"
   ```

### Instalação
Acesse a pasta do extrator e instale as dependências:
```bash
cd assets_extractor
pip install -r requirements.txt
```

### Execução
Rode o script principal:
```bash
python job.py
```

O script irá conectar nos servidores da Cedro, assinar todos os ativos configurados e começar a persistir candles de 1 minuto no BigQuery continuamente. Para parar, pressione `Ctrl+C`.

---

## 🗺️ Próximos Passos (Roadmap)
- [ ] **Integração Crypto:** Implementar fonte alternativa para dados de criptomoedas em tempo real (Binance API, CoinGecko), visto que o feed da Cedro para crypto não possui streaming ativo.
- [ ] **Upgrade Real-Time B3:** Avaliar migração dos dados B3 de delay (~15 min) para real-time quando a permissão for liberada pela Cedro.
- [ ] **Monitoramento e Alertas:** Implementar alertas automáticos para gaps > 5 minutos, falhas de conexão persistentes e anomalias de volume.
- [ ] **Validação Automática:** Implementar rotina periódica de validação OHLC, deduplicação e consistência de transições close→open.


