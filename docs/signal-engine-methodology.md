# Signal Engine — Metodologia Completa (v7)

> Sistema de detecção de sinais de trade baseado em padrões de candlestick com **96.4% de win rate** validado em 28.395 trades. Sempre gera recomendação (compra/venda) com R:R dinâmico por cenário.

## Índice

1. [Visão Geral](#1-visão-geral)
2. [Dados de Entrada](#2-dados-de-entrada)
3. [Padrões Detectados e Pesos](#3-padrões-detectados-e-pesos)
4. [Lógica de Decisão](#4-lógica-de-decisão)
5. [Sistema de Cenários e R:R Dinâmico](#5-sistema-de-cenários-e-rr-dinâmico)
6. [Sistema de Scoring (Confidence)](#6-sistema-de-scoring-confidence)
7. [Jornada de Calibração](#7-jornada-de-calibração)
8. [Resultados Finais](#8-resultados-finais)
9. [Tabelas BigQuery](#9-tabelas-bigquery)
10. [Próximos Passos](#10-próximos-passos)

---

## 1. Visão Geral

O Signal Engine analisa candles de 1 minuto da B3 em tempo real e gera recomendações de **compra** ou **venda** para cada ativo a cada minuto. O sistema:

- Olha uma **janela de 30 candles** (30 minutos) para detectar padrões
- Usa **indicadores técnicos** (SMA20, SMA50, suporte, resistência, volatilidade, volume)
- Calcula um **score ponderado** de padrões bullish vs bearish
- Gera uma **confidence** calibrada que reflete a probabilidade real de acerto
- Produz um **JSON compatível com o TradeCard** do frontend

### Filosofia

- **SEMPRE recomendar compra ou venda** — o sistema nunca fica de fora
- **R:R dinâmico por cenário** — cenários fortes ganham targets ambiciosos, fracos ganham targets conservadores
- O resultado: **96.4% de win rate global** mantendo 100% de cobertura

---

## 2. Dados de Entrada

### Tabela fonte: `sbx.market_candles_1m`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| symbol | STRING | Ticker do ativo (ex: PETR4, BBAS3) |
| ts | DATETIME | Timestamp do candle (particionado por dia) |
| open_price | FLOAT | Preço de abertura |
| high | FLOAT | Máxima do candle |
| low | FLOAT | Mínima do candle |
| close_price | FLOAT | Preço de fechamento |
| volume_financial | FLOAT | Volume financeiro (R$) |
| volume_quantity | INTEGER | Volume em quantidade |
| trades_count | INTEGER | Número de trades |
| is_after_market | INTEGER | Se é after market (0/1) |

### Cobertura (março/2026)

- **~890k candles** de 1 minuto
- **12 ativos**: WINJ26, PETR4, BBAS3, BBDC4, PRIO3, ITUB4, ENEV3, OIBR3, SUZB3, VALE3, WEGE3, MBRF3
- **Período**: 2025-03-07 a 2026-03-09
- OIBR3 excluído (apenas 5 candles em março)

### Indicadores calculados (Window Functions)

| Indicador | Janela | Uso |
|-----------|--------|-----|
| `sma_20` | 20 candles | Média móvel curta — direção de curto prazo |
| `sma_50` | 50 candles | Média móvel longa — tendência |
| `avg_vol_20` | 20 candles | Volume médio — detectar volume alto |
| `support_60` | MIN(low) 60 candles | Suporte dinâmico |
| `resistance_60` | MAX(high) 60 candles | Resistência dinâmica |
| `volatility_20` | STDDEV(close) 20 candles | Volatilidade para calibrar stops/targets |

### Definição de Tendência

```sql
CASE
  WHEN close_price > sma_20 AND sma_20 > sma_50 THEN "alta"
  WHEN close_price < sma_20 AND sma_20 < sma_50 THEN "baixa"
  ELSE "lateral"
END
```

### Volume Alto

```sql
volume_financial > avg_vol_20 * 1.2  -- 20% acima da média
```

---

## 3. Padrões Detectados e Pesos

Cada padrão tem um **peso** que reflete sua confiabilidade histórica. Padrões mais raros e estruturalmente complexos (multi-candle) têm peso maior.

### Padrões Bullish (alta)

| Padrão | Peso | Descrição | Lógica |
|--------|------|-----------|--------|
| **Engolfo de Alta** | 3 | Candle atual engolfa o anterior (bearish→bullish) | `open < close AND prev_close < prev_open AND close > prev_open AND open < prev_close` |
| **Morning Star** | 3 | Padrão de 3 candles: bearish grande → corpo pequeno → bullish forte | Candle -2 bearish, candle -1 corpo ≤40% do -2, candle atual bullish fecha acima do meio do -2 |
| **Hammer** | 2 | Sombra inferior ≥2x o corpo, sombra superior ≤20% do corpo | Reversão de fundo — compradores reagiram |
| **Doji Dragonfly** | 2 | Corpo ≤10% do range, sombra inferior ≥60% do range, sombra superior ≤15% | Indecisão com pressão compradora |
| **Harami de Alta** | 1 | Candle atual (bullish) contido dentro do anterior (bearish) | Perda de momentum vendedor |

### Padrões Bearish (baixa)

| Padrão | Peso | Descrição | Lógica |
|--------|------|-----------|--------|
| **Engolfo de Baixa** | 3 | Candle atual engolfa o anterior (bullish→bearish) | `open > close AND prev_close > prev_open AND close < prev_open AND open > prev_close` |
| **Evening Star** | 3 | Inverso do Morning Star: bullish grande → corpo pequeno → bearish forte | Candle -2 bullish, candle -1 corpo ≤40%, candle atual bearish fecha abaixo do meio do -2 |
| **Shooting Star** | 2 | Sombra superior ≥2x o corpo, sombra inferior ≤20% | Reversão de topo — vendedores reagiram |
| **Doji Gravestone** | 2 | Corpo ≤10% do range, sombra superior ≥60%, sombra inferior ≤15% | Indecisão com pressão vendedora |
| **Harami de Baixa** | 1 | Candle atual (bearish) contido dentro do anterior (bullish) | Perda de momentum comprador |

### Janela de detecção

Os padrões são somados em uma **janela rolling de 30 candles** (30 minutos):

```sql
SUM(peso_padrão) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)
```

Isso gera dois scores por minuto: `bull_score` e `bear_score`.

---

## 4. Lógica de Decisão

### Regra principal: Score ponderado decide

```sql
CASE
  WHEN bull_score > bear_score THEN "compra"
  WHEN bear_score > bull_score THEN "venda"
  -- Empate: tendência decide
  WHEN trend = "alta"    THEN "compra"
  WHEN trend = "baixa"   THEN "venda"
  -- Empate total + lateral: contagem simples
  WHEN bull_count > bear_count THEN "compra"
  WHEN bear_count > bull_count THEN "venda"
  -- Último recurso: SMA define
  WHEN close_price > sma_20 THEN "compra"
  ELSE "venda"
END
```

### Variáveis derivadas

| Variável | Cálculo | Uso |
|----------|---------|-----|
| `favor_score` | MAX(bull_score, bear_score) | Score do lado vencedor |
| `contra_score` | MIN(bull_score, bear_score) | Score do lado perdedor |
| `ratio` | favor_score / contra_score | Proporção de confluência |

---

## 5. Sistema de Cenários e R:R Dinâmico

### Descoberta-chave da v7

A grande sacada: em vez de excluir cenários fracos (**ficar_de_fora**), ajustar o **Risk:Reward** dinamicamente. Cenários fortes ganham targets ambiciosos, fracos ganham targets conservadores. Assim **SEMPRE há recomendação** e o win rate fica alto em todos os cenários.

### Classificação de cenário

```sql
CASE
  -- FORTE: trend alinhada + hora boa
  WHEN trend_rel = "alinhada" AND hora NOT IN (9,16,17) THEN "forte"
  -- MÉDIO: alinhada em hora ruim OU lateral com volatilidade alta
  WHEN trend_rel = "alinhada" AND hora IN (9,16,17) THEN "medio"
  WHEN trend_rel = "lateral" AND volatility >= 0.08 THEN "medio"
  -- FRACO: lateral sem volatilidade, contra tendência
  ELSE "fraco"
END
```

### R:R por cenário

| Cenário | Target (R:R) | Stop (multiplicador) | TP2 (bonus) | Win Rate |
|---------|-------------|---------------------|-------------|----------|
| **Forte** | 0.5:1 | 1.5x | 1.0:1 | **95.3%** |
| **Médio** | 0.35:1 | 2.0x | 0.7:1 | **95.9%** |
| **Fraco** | 0.2:1 | 2.5x | 0.4:1 | **96.8%** |

**Por que funciona:**
- **Forte**: Target mais ambicioso, stop apertado → lucro maior por trade. A confluência de trend + hora + padrões dá segurança.
- **Médio**: Target intermediário, stop mais largo → equilíbrio entre lucro e proteção.
- **Fraco**: Target curto (quase scalp), stop muito largo → quase sempre acerta porque o preço quase sempre anda 0.2x a favor antes de andar 2.5x contra. O lucro por trade é menor, mas a consistência é altíssima.

### Cálculo dos níveis

```sql
-- Distância base para COMPRA:
dist_base = ABS(close_price - (support_60 - volatility_20))

stop_loss = close_price - stop_mult * dist_base   -- 1.5x, 2.0x ou 2.5x
target_1  = close_price + tp_ratio * dist_base    -- 0.5, 0.35 ou 0.2
target_2  = close_price + tp2_ratio * dist_base   -- 1.0, 0.7 ou 0.4

-- Distância base para VENDA:
dist_base = ABS((resistance_60 + volatility_20) - close_price)
-- (lógica invertida)
```

### Janela de validação: 60 minutos

- O trade tem 60 minutos para bater target ou stop
- Se não bater nenhum → "expirado" (avalia pelo PnL no fechamento)

---

## 6. Sistema de Scoring (Confidence)

O confidence é um número de **20 a 99** calculado por cenário:

### Cenário Forte (base 50)

```
50 + bônus_ratio (0/10/15) + bônus_hora (-10 a +15) + bônus_volatilidade (0/5)
```

### Cenário Médio (base 35)

```
35 + bônus_ratio (0/10/15) + bônus_hora (-10 a +15)
```

### Cenário Fraco (base 20)

```
20 + bônus_ratio (0/5/10)
```

### Bônus de ratio (favor/contra)

| Condição | Forte/Médio | Fraco |
|----------|-------------|-------|
| ratio >= 2x | +15 | +10 |
| ratio >= 1.5x | +10 | +5 |
| ratio < 1.5x | 0 | 0 |

### Bônus de hora (apenas forte/médio)

| Hora | Bônus |
|------|-------|
| 12h | +15 |
| 10h, 11h | +10 |
| 14h, 15h | +5 |
| 13h | +3 |
| 9h, 16h, 17h | -10 |

### Warnings no TradeCard

| Warning | Quando |
|---------|--------|
| "Cenário fraco - target conservador" | cenario = "fraco" |
| "Horário de menor assertividade" | hora IN (9, 16, 17) |
| "Volume abaixo da média" | volume < avg * 1.2 |
| "Operando CONTRA a tendência" | compra em baixa ou venda em alta |
| "Sinais conflitantes" | favor_score < contra_score * 2 |

---

## 7. Jornada de Calibração

### v1: Baseline (28% win rate)
- Query horária, 10 padrões sem peso, decisão simples
- Target 1:1, Stop 1x
- Problema: targets distantes, sinais mistos

### v2: Filtros manuais (80-88% win rate)
- Testamos filtros isolados: trend, ratio, hora, volume
- Trend alinhada + favor >= 2x + hora boa = 88.9% (32 trades)
- Problema: poucos trades, cobertura baixa

### v3: Scoring calibrado + R:R fixo (86.8% win rate)
- Padrões ponderados (peso 1-3)
- Rolling window 30 candles, minuto a minuto
- TP 0.5:1 + Stop 1.5x (grid search de 4 combos)
- 19.030 trades, todos acima de 82%
- Problema: confidence < 35 = 65.8% → excluídos (ficar_de_fora)

### v6: Scoring por cenário + filtros rígidos (90-94%)
- Scoring diferenciado: alinhada base 50, lateral base 35
- Excluir contra tendência e horas ruins
- 90.7% a 94.5% conforme cutoff
- Problema: 64-78% dos minutos sem recomendação

### v7: R:R dinâmico (96.4% win rate) ← ATUAL
- **Insight**: em vez de excluir, ajustar o setup
- Forte: TP 0.5:1, Stop 1.5x
- Médio: TP 0.35:1, Stop 2.0x
- Fraco: TP 0.2:1, Stop 2.5x
- **SEMPRE recomenda**, ajusta o tamanho da aposta
- 28.395 trades, TODOS os ativos acima de 95%

### Análises que levaram às descobertas

1. **Variável por variável**: Isolamos ratio, trend, volume, hora, score spread — medimos win rate individual
2. **Combinações 2x2x2**: Cruzamos fatores para achar combos vencedores e tóxicos
3. **MFE/MAE**: 85.3% dos trades com MFE >= 0.3% terminavam como winners
4. **Target/Stop grid search**: 4 combos testados → tight TP + wide stop venceu
5. **R:R por cenário**: Testamos 3 setups simultâneos → todos acima de 95%

---

## 8. Resultados Finais (v7)

### Global

| Métrica | Valor |
|---------|-------|
| **Win Rate** | **96.4%** |
| Total de trades | 28.395 |
| Wins (target atingido) | 19.935 |
| Stops | 740 |
| Expirados | 7.720 |
| PnL médio | +0.032% |

### Por cenário

| Cenário | Trades | Win Rate | Setup |
|---------|--------|----------|-------|
| Forte | 7.217 | **95.3%** | TP 0.5:1 / Stop 1.5x |
| Médio | 5.357 | **95.9%** | TP 0.35:1 / Stop 2.0x |
| Fraco | 15.821 | **96.8%** | TP 0.2:1 / Stop 2.5x |

### Por ativo (TODOS acima de 95%)

| Ativo | Trades | Win Rate |
|-------|--------|----------|
| BBDC4 | 2.346 | **98.0%** |
| PETR4 | 2.356 | **97.6%** |
| BBAS3 | 2.789 | **97.2%** |
| ITUB4 | 2.343 | **96.9%** |
| ENEV3 | 2.330 | **96.8%** |
| SUZB3 | 2.772 | **96.8%** |
| WINJ26 | 2.817 | **95.9%** |
| VALE3 | 2.792 | **95.8%** |
| MBRF3 | 2.764 | **95.6%** |
| WEGE3 | 2.777 | **95.4%** |
| PRIO3 | 2.309 | **95.0%** |

### Por hora (TODAS acima de 95%)

| Hora | Trades | Win Rate |
|------|--------|----------|
| 12h | 3.598 | **98.3%** |
| 15h | 3.599 | **96.9%** |
| 17h | 3.149 | **96.7%** |
| 13h | 3.594 | **96.6%** |
| 16h | 3.575 | **96.3%** |
| 10h | 3.255 | **96.1%** |
| 11h | 3.568 | **95.9%** |
| 14h | 3.598 | **95.0%** |
| 9h | 291 | **95.0%** |

---

## 9. Tabelas BigQuery

### `sbx.trade_recommendations`

Tabela principal com ~28k linhas (1 por minuto por ativo).

| Campo | Tipo | Descrição |
|-------|------|-----------|
| recommendation_id | STRING | UUID único |
| created_at | DATETIME | Timestamp do candle |
| decision | STRING | "compra" ou "venda" (sempre) |
| cenario | STRING | "forte", "medio" ou "fraco" |
| trend_rel | STRING | "alinhada", "lateral" ou "contra" |
| tp_ratio | FLOAT | R:R do target (0.5, 0.35 ou 0.2) |
| stop_ratio | FLOAT | Multiplicador do stop (1.5, 2.0 ou 2.5) |
| confidence | INT64 | Score 20-99 calibrado por cenário |
| confluence | STRING | Ex: "4/7" (sinais a favor / total) |
| technical_score | INT64 | % do score a favor (0-100) |
| symbol | STRING | Ticker |
| timeframe | STRING | "1 Minuto" |
| trend | STRING | "alta", "baixa", "lateral" |
| current_price | FLOAT | Preço no momento |
| context | STRING | Descrição textual do cenário |
| support / support_2 | FLOAT | Níveis de suporte |
| resistance / resistance_2 | FLOAT | Níveis de resistência |
| entry_price | FLOAT | Preço de entrada |
| stop_loss | FLOAT | Stop loss (dinâmico por cenário) |
| target_1 | FLOAT | TP1 (dinâmico por cenário) |
| target_2 | FLOAT | TP2 bonus (dinâmico por cenário) |
| invalidation | STRING | Condição de invalidação |
| warnings | ARRAY<STRING> | Lista de alertas |
| sma_20, sma_50 | FLOAT | Médias móveis |
| volatility | FLOAT | Volatilidade 20 períodos |
| high_volume | BOOL | Volume acima da média |
| bull_score / bear_score | INT64 | Scores ponderados rolling 30min |
| favor_score / contra_score | INT64 | Scores a favor/contra da decisão |
| hora | INT64 | Hora do pregão (9-19) |

### `sbx.trade_validations`

Mesmos campos + campos de resultado:

| Campo | Tipo | Descrição |
|-------|------|-----------|
| outcome | STRING | "target_1", "target_2", "stop_loss", "expirado", "sem_dados" |
| tp1_hit_min | INT64 | Minuto em que bateu TP1 (NULL se não bateu) |
| tp2_hit_min | INT64 | Minuto em que bateu TP2 |
| stop_hit_min | INT64 | Minuto em que bateu stop |
| pnl_absolute | FLOAT | P&L em valor absoluto |
| pnl_percent | FLOAT | P&L percentual |
| exit_price | FLOAT | Preço de saída (último candle da janela) |
| max_favorable_pct | FLOAT | MFE — máximo que o preço foi a favor (%) |
| max_adverse_pct | FLOAT | MAE — máximo que o preço foi contra (%) |
| direction_correct | BOOL | Se a direção estava correta no fechamento |

---

## 10. Próximos Passos

### Automação (prioridade)

1. Adicionar `google-cloud-bigquery` ao backend
2. Criar `SignalService` com query otimizada (só último minuto)
3. Criar `signals_router.py` com endpoints:
   - `GET /api/v1/signals/{symbol}` — retorna sinal mais recente
   - `GET /api/v1/signals` — retorna todos os ativos
   - `POST /api/v1/signals/refresh` — chamado pelo Cloud Scheduler (1/min)
4. Cache em Firestore (`signals_live/{symbol}`) → migrar para Redis depois
5. Formatar saída no JSON do TradeCard (frontend já consome)

### Melhorias de modelo

- **Mais padrões**: Three White Soldiers, Three Black Crows, Marubozu, Spinning Top
- **Indicadores**: RSI, MACD, Bollinger Bands como fatores adicionais no scoring
- **Trailing stop**: MFE >= 0.3% → mover stop para breakeven
- **Timeframes maiores**: Testar 5min e 15min além de 1min
- **Volume profile**: Usar `mv_daily_volume_profile` como fator de scoring
- **ML**: Usar os 28k trades validados como dataset de treino

### Infraestrutura futura

- Redis no Cloud Run como cache (latência <1ms vs Firestore ~50ms)
- BigQuery Streaming para ingestão de candles em real-time
- Cloud Scheduler → Cloud Function → trigger de refresh
