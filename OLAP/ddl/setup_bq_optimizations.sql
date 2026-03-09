-- setup_bq_optimizations.sql
-- Este arquivo contém exemplos de Materialized Views e Views normais para otimizar 
-- as consultas do Agente no BigQuery e reduzir os custos/latência.

-- Substitua "seu-projeto.seu_dataset" pelo seu projeto real.

-- 1. View Materializada para Níveis de Preço e Volume (Acelera a ferramenta get_key_levels)
-- Agrupa o volume financeiro por níveis de preço (arredondado) diário.
CREATE MATERIALIZED VIEW `seu-projeto.seu_dataset.mv_daily_volume_profile`
AS
SELECT 
    symbol,
    DATE(ts) as market_date,
    ROUND(close_price, 2) as price_level,
    SUM(volume_financial) as total_volume,
    COUNT(trades_count) as total_trades
FROM `seu-projeto.seu_dataset.market_candles_1m`
GROUP BY symbol, market_date, price_level;

-- Como o Agente usaria:
-- A ferramenta `get_key_levels` faria um sumário dessa MV nos últimos 15 dias, que é 
-- ordens de grandeza mais rápido do que varrer a tabela bruta de 1 minuto.


-- 2. View Lógica para Identificação de Padrões (Acelera a ferramenta get_pattern_winrate)
-- Esta view adiciona as colunas booleanas de padrões diretamente nos candles.
-- Views lógicas não custam armazenamento extra e encapsulam a complexidade do SQL.
CREATE OR REPLACE VIEW `seu-projeto.seu_dataset.vw_candles_with_patterns`
AS
WITH base AS (
    SELECT 
        ts,
        symbol,
        open_price,
        high,
        low,
        close_price,
        volume_financial,
        LAG(open_price, 1) OVER(PARTITION BY symbol ORDER BY ts) as prev_open,
        LAG(high, 1) OVER(PARTITION BY symbol ORDER BY ts) as prev_high,
        LAG(low, 1) OVER(PARTITION BY symbol ORDER BY ts) as prev_low,
        LAG(close_price, 1) OVER(PARTITION BY symbol ORDER BY ts) as prev_close,
        LAG(open_price, 2) OVER(PARTITION BY symbol ORDER BY ts) as prev2_open,
        LAG(close_price, 2) OVER(PARTITION BY symbol ORDER BY ts) as prev2_close,
        LEAD(close_price) OVER(PARTITION BY symbol ORDER BY ts) as next_close_price
    FROM `seu-projeto.seu_dataset.market_candles_1m`
)
SELECT 
    ts,
    symbol,
    open_price,
    high,
    low,
    close_price,
    volume_financial,
    prev_open,
    prev_high,
    prev_low,
    prev_close,
    prev2_open,
    prev2_close,
    next_close_price,
    
    -- Lógica do Martelo (Hammer)
    CASE WHEN 
        (close_price > open_price AND (open_price - low) > 2 * (close_price - open_price) AND (high - close_price) < 0.2 * (close_price - open_price)) OR
        (open_price > close_price AND (close_price - low) > 2 * (open_price - close_price) AND (high - open_price) < 0.2 * (open_price - close_price))
    THEN TRUE ELSE FALSE END as is_hammer,
    
    -- Lógica da Estrela Cadente (Shooting Star)
    CASE WHEN 
        (close_price > open_price AND (high - close_price) > 2 * (close_price - open_price) AND (open_price - low) < 0.2 * (close_price - open_price)) OR
        (open_price > close_price AND (high - open_price) > 2 * (open_price - close_price) AND (close_price - low) < 0.2 * (open_price - close_price))
    THEN TRUE ELSE FALSE END as is_shooting_star,
    
    -- Lógica de Engolfo de Alta
    CASE WHEN 
        open_price < close_price 
        AND LAG(close_price) OVER(PARTITION BY symbol ORDER BY ts) < LAG(open_price) OVER(PARTITION BY symbol ORDER BY ts)
        AND close_price > LAG(open_price) OVER(PARTITION BY symbol ORDER BY ts)
        AND open_price < LAG(close_price) OVER(PARTITION BY symbol ORDER BY ts)
    THEN TRUE ELSE FALSE END as is_engulfing_bullish,
    
    -- Lógica de Engolfo de Baixa
    CASE WHEN 
        open_price > close_price 
        AND LAG(close_price) OVER(PARTITION BY symbol ORDER BY ts) > LAG(open_price) OVER(PARTITION BY symbol ORDER BY ts)
        AND close_price < LAG(open_price) OVER(PARTITION BY symbol ORDER BY ts)
        AND open_price > LAG(close_price) OVER(PARTITION BY symbol ORDER BY ts)
    THEN TRUE ELSE FALSE END as is_engulfing_bearish
    ,

    -- Martelo Invertido
    CASE WHEN
        high > GREATEST(open_price, close_price)
        AND (high - GREATEST(open_price, close_price)) >= 2 * ABS(close_price - open_price)
        AND (LEAST(open_price, close_price) - low) <= ABS(close_price - open_price) * 0.35
    THEN TRUE ELSE FALSE END as is_inverted_hammer,

    -- Harami de Alta
    CASE WHEN
        prev_close < prev_open
        AND close_price > open_price
        AND open_price >= prev_close
        AND close_price <= prev_open
    THEN TRUE ELSE FALSE END as is_harami_bullish,

    -- Harami de Baixa
    CASE WHEN
        prev_close > prev_open
        AND close_price < open_price
        AND open_price <= prev_close
        AND close_price >= prev_open
    THEN TRUE ELSE FALSE END as is_harami_bearish,

    -- Piercing Line
    CASE WHEN
        prev_close < prev_open
        AND close_price > open_price
        AND open_price < prev_low
        AND close_price > (prev_open + prev_close) / 2
        AND close_price < prev_open
    THEN TRUE ELSE FALSE END as is_piercing_line,

    -- Dark Cloud Cover
    CASE WHEN
        prev_close > prev_open
        AND close_price < open_price
        AND open_price > prev_high
        AND close_price < (prev_open + prev_close) / 2
        AND close_price > prev_open
    THEN TRUE ELSE FALSE END as is_dark_cloud_cover,

    -- Morning Star
    CASE WHEN
        prev2_close < prev2_open
        AND ABS(prev_close - prev_open) <= ABS(prev2_close - prev2_open) * 0.4
        AND close_price > open_price
        AND close_price >= (prev2_open + prev2_close) / 2
        AND prev_close <= prev2_close
    THEN TRUE ELSE FALSE END as is_morning_star,

    -- Evening Star
    CASE WHEN
        prev2_close > prev2_open
        AND ABS(prev_close - prev_open) <= ABS(prev2_close - prev2_open) * 0.4
        AND close_price < open_price
        AND close_price <= (prev2_open + prev2_close) / 2
        AND prev_close >= prev2_close
    THEN TRUE ELSE FALSE END as is_evening_star,

    -- Dragonfly Doji
    CASE WHEN
        ABS(close_price - open_price) <= GREATEST(high - low, 0.0001) * 0.1
        AND (LEAST(open_price, close_price) - low) >= GREATEST(high - low, 0.0001) * 0.6
        AND (high - GREATEST(open_price, close_price)) <= GREATEST(high - low, 0.0001) * 0.15
    THEN TRUE ELSE FALSE END as is_doji_dragonfly,

    -- Gravestone Doji
    CASE WHEN
        ABS(close_price - open_price) <= GREATEST(high - low, 0.0001) * 0.1
        AND (high - GREATEST(open_price, close_price)) >= GREATEST(high - low, 0.0001) * 0.6
        AND (LEAST(open_price, close_price) - low) <= GREATEST(high - low, 0.0001) * 0.15
    THEN TRUE ELSE FALSE END as is_doji_gravestone
FROM base;
