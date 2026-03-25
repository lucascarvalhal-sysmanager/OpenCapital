-- Query para calcular o desvio padrão dos retornos de 1 minuto para o ativo WINJ26
-- Período: 24/03/2026 (das 14:00 às 16:00)
-- Tabela: pc-open-capital-dev.sbx.market_candles_1m

WITH prices AS (
  SELECT 
    ts,
    close_price,
    LAG(close_price) OVER (ORDER BY ts) as prev_close
  FROM `pc-open-capital-dev.sbx.market_candles_1m`
  WHERE symbol = "WINJ26" 
    AND ts BETWEEN DATETIME("2026-03-24 14:00:00") AND DATETIME("2026-03-24 16:00:00")
),
returns AS (
  SELECT 
    (close_price / prev_close) - 1 as period_return
  FROM prices
  WHERE prev_close IS NOT NULL
)
SELECT 
  STDDEV(period_return) as std_dev_returns,
  AVG(period_return) as avg_return,
  COUNT(*) as sample_size
FROM returns;
