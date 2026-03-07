# Extrator Histórico de Cotações (Cedro Socket -> BigQuery)

Este diretório contém o motor de extração de dados históricos intraday (1 minuto) integrado à API de Socket da Cedro Technologies (Crystal Data Feed). Ele foi desenhado para alimentar o Data Lakehouse (BigQuery) de uma aplicação de Inteligência Artificial Financeira.

---

## Objetivo

O objetivo principal deste extrator é realizar o **Backfill** (carga histórica) massivo de cotações financeiras, capturando dados em formato de *Candlesticks* (Abertura, Máxima, Mínima, Fechamento  e Volume) minuto a minuto, durante um longo período de tempo (ex: 1 ano), e persistindo essas informações de forma estruturada, particionada e clusterizada no Google BigQuery.

Estes dados servem como base de conhecimento "fria" para análises de tendências, backtesting de estratégias e para prover contexto histórico a Agentes de IA baseados em LLMs.

---

## Arquitetura e Funcionalidades Técnicas

A comunicação com a API da Cedro é feita via **Socket TCP bruto (Telnet)**. Como o volume de dados para 1 ano de histórico minuto a minuto é gigantesco (potencialmente milhões de linhas), o extrator implementa padrões de resiliência e engenharia de dados de nível de produção:

1. **Time Chunking (Fatiamento de Tempo):** 
   * Pedir 365 dias de dados de uma vez causa *Buffer Overflow* e *Timeout* no servidor da Cedro.
   * O script divide o período total em **blocos (chunks) de 5 dias**. Ele solicita, processa e salva os dados de 5 dias no BQ antes de pedir os próximos 5 dias, garantindo estabilidade.
2. **Resiliência de Rede (Anti-Queda TCP):**
   * O servidor da Cedro pode desconectar o cliente por inatividade, limite de requisições ou manutenção.
   * O extrator possui um mecanismo de **Retentativas (Retry)**. Se a conexão cair no meio de um bloco (ex: bloco 42 de 73), o script recria o socket, refaz o login e retoma a extração exatamente do bloco onde parou.
3. **Google BigQuery Batch Insert (Anti-413):**
   * O BigQuery possui limites rigorosos para o tamanho do payload JSON em inserções de streaming/batch (Erro `HTTP 413 Payload Too Large`).
   * Para evitar isso, o script fatia internamente a lista de registros de cada bloco em lotes menores (ex: 5.000 linhas) antes de enviá-los para a API do Google Cloud.
4. **Parsing e Tipagem (Inglês):**
   * Os dados brutos da Cedro (Ex: `H:PETR4:99:31.6:31.59:31.6:31.59:31.6:42:31200:985830:202308011000:0`) são processados e convertidos para o schema padrão do BQ (nomes em inglês, tratamento de datas e conversão de strings para Float/Int).

---

## Nuances da Extração: Volumetria e Liquidez

Ao analisar os dados extraídos no BigQuery, é comum notar que ativos diferentes possuem **quantidades diferentes de candles** no mesmo período analisado. 

**Isso é um comportamento esperado e reflete a realidade do mercado financeiro.**

### Por que a quantidade de candles varia?

No padrão de dados *Tick-by-Tick* ou agrupamento Intraday, **um candle de 1 minuto só é gerado e registrado no banco de dados se houver ocorrido pelo menos 1 negócio (trade) naquele minuto exato.**

* **Liquidez (PETR4 vs ENEV3):** Ativos altamente líquidos (ex: Petrobras - PETR4, Vale - VALE3) possuem dezenas de negócios a cada segundo. Portanto, é quase garantido que eles gerem 1 candle para cada minuto do pregão (aprox. 420 candles por dia). Ativos de média ou baixa liquidez (ex: Eneva - ENEV3) podem passar minutos inteiros sem nenhuma transação. Nestes casos, a B3/Cedro não emite um candle "vazio" (com volume zero); o minuto simplesmente não existirá na base de dados.
* **Leilões (Auctions):** O horário de abertura varia. Ações muito negociadas podem abrir exatamente às 10h00, enquanto outras podem ficar em leilão até 10h15. Isso gera uma diferença na contagem de candles no início do dia.
* **Suspensões (Halts):** Notícias relevantes podem fazer a B3 congelar a negociação de um ativo específico por vários minutos durante o dia (Fato Relevante). Durante esse congelamento, não há emissão de candles para aquele ativo, criando um "buraco" temporal natural no histórico.

> 💡 **Impacto para a IA:** Ao processar esses dados (Backtesting ou ML), se o sistema não encontrar um candle no minuto `11:24`, ele deve assumir a técnica de *Forward Fill*, considerando que o preço no minuto `11:24` se manteve igual ao fechamento (close) do último candle conhecido (ex: `11:23`).

---

## Como Executar

### Pré-requisitos
1. Python 3.9+ instalado.
2. Variáveis de ambiente configuradas no arquivo `.env` (credenciais da Cedro e do GCP).
3. Chave da Service Account do Google Cloud exportada no ambiente:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/caminho/para/chave-gcp.json"
   ```

### Instalação
Acesse a pasta do extrator e instale as dependências:
```bash
cd assets_extractor_backfill
pip install -r requirements.txt
```

### Execução
Rode o script principal:
```bash
python extracao_cedro_bq.py
```

---

## 🗺️ Próximos Passos (Roadmap)
- [ ] **Múltiplos Tickers Dinâmicos:** Modificar o script para ler uma lista externa ou uma tabela no banco de dados contendo todos os símbolos desejados, e iterar a extração sequencialmente (`for ticker in lista_ativos:`).
- [ ] **Parametrização de Tempo:** Permitir passar as datas de início e fim via argumentos de linha de comando (CLI).
- [ ] **Migração para Real-Time:** Após o término do Backfill histórico, implementar a arquitetura de escuta contínua via Socket (Subscribe `SQT`) para manter o banco de dados atualizado minuto a minuto.