"""Service for generating trade signals from BigQuery candlestick data.

Runs the signal engine query against market_candles_1m with technical indicators
(RSI, MACD, ADX, ATR, Bollinger Bands, OBV), classifies each signal into a
scenario (forte/medio/fraco), applies dynamic R:R targets/stops, and optionally
enriches the analysis with LLM (Gemini 2.5 Flash).
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import structlog
from firebase_admin import firestore
from google.cloud import bigquery

from app.core.config import Settings, get_settings
from app.core.firebase import get_firebase_app

logger = structlog.get_logger("signal_service")

# -- Pattern name mapping --
_PATTERN_NAMES = {
    "w_eng_bull": "Engolfo de Alta",
    "w_morning": "Estrela da Manha",
    "w_hammer": "Martelo",
    "w_doji_dr": "Doji Dragonfly",
    "w_har_bull": "Harami de Alta",
    "w_eng_bear": "Engolfo de Baixa",
    "w_evening": "Estrela da Noite",
    "w_shoot": "Shooting Star",
    "w_doji_gr": "Doji Gravestone",
    "w_har_bear": "Harami de Baixa",
}

# noqa: E501 — SQL queries are long by nature
_SIGNAL_QUERY = """
WITH raw_candles AS (
  SELECT m.*,
    LAG(close_price,1) OVER w as prev_close,
    LAG(high,1) OVER w as prev_high,
    LAG(low,1) OVER w as prev_low,
    LAG(open_price,1) OVER w as prev_open,
    LAG(open_price,2) OVER w as prev2_open,
    LAG(close_price,2) OVER w as prev2_close,
    close_price - LAG(close_price,1) OVER w as price_change,
    GREATEST(high-low, ABS(high-IFNULL(LAG(close_price,1) OVER w,close_price)), ABS(low-IFNULL(LAG(close_price,1) OVER w,close_price))) as true_range,
    CASE WHEN (high-LAG(high,1) OVER w)>(LAG(low,1) OVER w-low) AND (high-LAG(high,1) OVER w)>0 THEN high-LAG(high,1) OVER w ELSE 0 END as plus_dm,
    CASE WHEN (LAG(low,1) OVER w-low)>(high-LAG(high,1) OVER w) AND (LAG(low,1) OVER w-low)>0 THEN LAG(low,1) OVER w-low ELSE 0 END as minus_dm
  FROM `{project}.{dataset}.{table}` m
  WHERE m.ts > DATETIME_SUB(DATETIME(CURRENT_TIMESTAMP(), 'America/Sao_Paulo'), INTERVAL 4 HOUR)
    AND m.symbol != 'OIBR3'
  WINDOW w AS (PARTITION BY symbol ORDER BY ts)
),
with_indicators AS (
  SELECT *,
    AVG(close_price) OVER w8 as sma_8,
    AVG(close_price) OVER w20 as sma_20,
    AVG(close_price) OVER w50 as sma_50,
    AVG(close_price) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 199 PRECEDING AND CURRENT ROW) as sma_200,
    STDDEV_POP(close_price) OVER w20 as volatility_20,
    AVG(volume_financial) OVER w20 as avg_vol_20,
    MIN(low) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 59 PRECEDING AND CURRENT ROW) as support_60,
    MAX(high) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 59 PRECEDING AND CURRENT ROW) as resistance_60,
    AVG(CASE WHEN price_change > 0 THEN price_change ELSE 0 END) OVER w14 as avg_gain,
    AVG(CASE WHEN price_change < 0 THEN ABS(price_change) ELSE 0 END) OVER w14 as avg_loss,
    AVG(true_range) OVER w14 as atr_14,
    AVG(close_price) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) as sma_12,
    AVG(close_price) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 25 PRECEDING AND CURRENT ROW) as sma_26,
    AVG(plus_dm) OVER w14 as avg_plus_dm,
    AVG(minus_dm) OVER w14 as avg_minus_dm,
    SUM(CASE WHEN close_price > prev_close THEN volume_quantity WHEN close_price < prev_close THEN -volume_quantity ELSE 0 END) OVER (PARTITION BY symbol ORDER BY ts) as obv
  FROM raw_candles
  WINDOW w8 AS (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 7 PRECEDING AND CURRENT ROW),
    w14 AS (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 13 PRECEDING AND CURRENT ROW),
    w20 AS (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 19 PRECEDING AND CURRENT ROW),
    w50 AS (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 49 PRECEDING AND CURRENT ROW)
),
with_derived AS (
  SELECT *,
    CASE WHEN avg_loss = 0 THEN 100.0 ELSE ROUND(100 - (100 / (1 + avg_gain / NULLIF(avg_loss, 0))), 1) END as rsi_14,
    sma_12 - sma_26 as macd_line,
    sma_20 + 2 * volatility_20 as bb_upper,
    sma_20 - 2 * volatility_20 as bb_lower,
    SAFE_DIVIDE(avg_plus_dm, NULLIF(atr_14, 0)) * 100 as plus_di,
    SAFE_DIVIDE(avg_minus_dm, NULLIF(atr_14, 0)) * 100 as minus_di,
    AVG(obv) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) as obv_sma20,
    CASE WHEN close_price > sma_20 AND sma_20 > sma_50 THEN 'alta' WHEN close_price < sma_20 AND sma_20 < sma_50 THEN 'baixa' ELSE 'lateral' END as trend,
    CASE WHEN volume_financial > avg_vol_20 * 1.2 THEN TRUE ELSE FALSE END as high_volume
  FROM with_indicators
),
with_macd_adx AS (
  SELECT *,
    macd_line - AVG(macd_line) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 8 PRECEDING AND CURRENT ROW) as macd_histogram,
    SAFE_DIVIDE(close_price - bb_lower, NULLIF(bb_upper - bb_lower, 0)) as bb_percent_b,
    SAFE_DIVIDE(bb_upper - bb_lower, NULLIF(sma_20, 0)) as bb_bandwidth,
    SAFE_DIVIDE(ABS(plus_di - minus_di), NULLIF(plus_di + minus_di, 0)) * 100 as dx,
    CASE WHEN obv > obv_sma20 THEN 'up' WHEN obv < obv_sma20 THEN 'down' ELSE 'flat' END as obv_trend
  FROM with_derived
),
with_adx AS (
  SELECT *,
    AVG(dx) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 13 PRECEDING AND CURRENT ROW) as adx
  FROM with_macd_adx
),
with_patterns AS (
  SELECT *,
    CASE WHEN open_price < close_price AND prev_close < prev_open AND close_price > prev_open AND open_price < prev_close THEN 3 ELSE 0 END as w_eng_bull,
    CASE WHEN prev2_close < prev2_open AND ABS(prev_close-prev_open) <= ABS(prev2_close-prev2_open)*0.4 AND close_price > open_price AND close_price >= (prev2_open+prev2_close)/2 AND prev_close <= prev2_close THEN 3 ELSE 0 END as w_morning,
    CASE WHEN (close_price > open_price AND (open_price-low) > 2*(close_price-open_price) AND (high-close_price) < 0.2*(close_price-open_price)) OR (open_price > close_price AND (close_price-low) > 2*(open_price-close_price) AND (high-open_price) < 0.2*(open_price-close_price)) THEN 2 ELSE 0 END as w_hammer,
    CASE WHEN ABS(close_price-open_price) <= GREATEST(high-low,0.0001)*0.1 AND (LEAST(open_price,close_price)-low) >= GREATEST(high-low,0.0001)*0.6 AND (high-GREATEST(open_price,close_price)) <= GREATEST(high-low,0.0001)*0.15 THEN 2 ELSE 0 END as w_doji_dr,
    CASE WHEN prev_close < prev_open AND close_price > open_price AND open_price >= prev_close AND close_price <= prev_open THEN 1 ELSE 0 END as w_har_bull,
    CASE WHEN open_price > close_price AND prev_close > prev_open AND close_price < prev_open AND open_price > prev_close THEN 3 ELSE 0 END as w_eng_bear,
    CASE WHEN prev2_close > prev2_open AND ABS(prev_close-prev_open) <= ABS(prev2_close-prev2_open)*0.4 AND close_price < open_price AND close_price <= (prev2_open+prev2_close)/2 AND prev_close >= prev2_close THEN 3 ELSE 0 END as w_evening,
    CASE WHEN (close_price > open_price AND (high-close_price) > 2*(close_price-open_price) AND (open_price-low) < 0.2*(close_price-open_price)) OR (open_price > close_price AND (high-open_price) > 2*(open_price-close_price) AND (close_price-low) < 0.2*(open_price-close_price)) THEN 2 ELSE 0 END as w_shoot,
    CASE WHEN ABS(close_price-open_price) <= GREATEST(high-low,0.0001)*0.1 AND (high-GREATEST(open_price,close_price)) >= GREATEST(high-low,0.0001)*0.6 AND (LEAST(open_price,close_price)-low) <= GREATEST(high-low,0.0001)*0.15 THEN 2 ELSE 0 END as w_doji_gr,
    CASE WHEN prev_close > prev_open AND close_price < open_price AND open_price <= prev_close AND close_price >= prev_open THEN 1 ELSE 0 END as w_har_bear
  FROM with_adx
),
with_rolling AS (
  SELECT *,
    SUM(w_eng_bull+w_morning+w_hammer+w_doji_dr+w_har_bull) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) as bull_score,
    SUM(w_eng_bear+w_evening+w_shoot+w_doji_gr+w_har_bear) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) as bear_score,
    COUNTIF(w_eng_bull>0 OR w_morning>0 OR w_hammer>0 OR w_doji_dr>0 OR w_har_bull>0) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) as bull_count,
    COUNTIF(w_eng_bear>0 OR w_evening>0 OR w_shoot>0 OR w_doji_gr>0 OR w_har_bear>0) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) as bear_count
  FROM with_patterns
),
latest_per_symbol AS (
  SELECT DISTINCT symbol,
    FIRST_VALUE(ts) OVER w as ts,
    FIRST_VALUE(close_price) OVER w as close_price,
    FIRST_VALUE(open_price) OVER w as open_price,
    FIRST_VALUE(high) OVER w as high,
    FIRST_VALUE(low) OVER w as low,
    FIRST_VALUE(volume_financial) OVER w as volume_financial,
    FIRST_VALUE(sma_8) OVER w as sma_8,
    FIRST_VALUE(sma_20) OVER w as sma_20,
    FIRST_VALUE(sma_50) OVER w as sma_50,
    FIRST_VALUE(sma_200) OVER w as sma_200,
    FIRST_VALUE(avg_vol_20) OVER w as avg_vol_20,
    FIRST_VALUE(support_60) OVER w as support_60,
    FIRST_VALUE(resistance_60) OVER w as resistance_60,
    FIRST_VALUE(volatility_20) OVER w as volatility_20,
    FIRST_VALUE(rsi_14) OVER w as rsi_14,
    FIRST_VALUE(macd_line) OVER w as macd_line,
    FIRST_VALUE(macd_histogram) OVER w as macd_histogram,
    FIRST_VALUE(atr_14) OVER w as atr_14,
    FIRST_VALUE(adx) OVER w as adx,
    FIRST_VALUE(plus_di) OVER w as plus_di,
    FIRST_VALUE(minus_di) OVER w as minus_di,
    FIRST_VALUE(bb_upper) OVER w as bb_upper,
    FIRST_VALUE(bb_lower) OVER w as bb_lower,
    FIRST_VALUE(bb_percent_b) OVER w as bb_percent_b,
    FIRST_VALUE(bb_bandwidth) OVER w as bb_bandwidth,
    FIRST_VALUE(obv_trend) OVER w as obv_trend,
    FIRST_VALUE(trend) OVER w as trend,
    FIRST_VALUE(high_volume) OVER w as high_volume,
    FIRST_VALUE(bull_score) OVER w as bull_score,
    FIRST_VALUE(bear_score) OVER w as bear_score,
    FIRST_VALUE(bull_count) OVER w as bull_count,
    FIRST_VALUE(bear_count) OVER w as bear_count,
    FIRST_VALUE(w_eng_bull) OVER w as w_eng_bull,
    FIRST_VALUE(w_morning) OVER w as w_morning,
    FIRST_VALUE(w_hammer) OVER w as w_hammer,
    FIRST_VALUE(w_doji_dr) OVER w as w_doji_dr,
    FIRST_VALUE(w_har_bull) OVER w as w_har_bull,
    FIRST_VALUE(w_eng_bear) OVER w as w_eng_bear,
    FIRST_VALUE(w_evening) OVER w as w_evening,
    FIRST_VALUE(w_shoot) OVER w as w_shoot,
    FIRST_VALUE(w_doji_gr) OVER w as w_doji_gr,
    FIRST_VALUE(w_har_bear) OVER w as w_har_bear
  FROM with_rolling
  WHERE bull_score + bear_score > 0
  WINDOW w AS (PARTITION BY symbol ORDER BY ts DESC)
),
with_decision AS (
  SELECT *,
    EXTRACT(HOUR FROM ts) as hora,
    CASE
      WHEN bull_score > bear_score AND COALESCE(rsi_14,50) < 75 AND COALESCE(macd_histogram,0) >= 0 THEN 'compra'
      WHEN bear_score > bull_score AND COALESCE(rsi_14,50) > 25 AND COALESCE(macd_histogram,0) <= 0 THEN 'venda'
      WHEN bull_score > bear_score THEN 'compra'
      WHEN bear_score > bull_score THEN 'venda'
      WHEN trend = 'alta' AND COALESCE(rsi_14,50) < 70 THEN 'compra'
      WHEN trend = 'baixa' AND COALESCE(rsi_14,50) > 30 THEN 'venda'
      WHEN trend = 'alta' THEN 'compra'
      WHEN trend = 'baixa' THEN 'venda'
      WHEN bull_count > bear_count THEN 'compra'
      WHEN bear_count > bull_count THEN 'venda'
      WHEN close_price > sma_20 THEN 'compra'
      ELSE 'venda'
    END as decision,
    GREATEST(bull_score, bear_score) as favor_score,
    LEAST(bull_score, bear_score) as contra_score,
    (CASE WHEN COALESCE(rsi_14,50) BETWEEN 30 AND 70 THEN 1 ELSE 0 END
     + CASE WHEN COALESCE(adx,0) > 20 THEN 1 ELSE 0 END
     + CASE WHEN COALESCE(bb_percent_b,0.5) BETWEEN 0.1 AND 0.9 THEN 1 ELSE 0 END
     + CASE WHEN obv_trend IN ('up','down') THEN 1 ELSE 0 END
    ) as indicator_confluence
  FROM latest_per_symbol
),
with_scenario AS (
  SELECT *,
    CASE
      WHEN (decision='compra' AND trend='alta') OR (decision='venda' AND trend='baixa') THEN 'alinhada'
      WHEN (decision='compra' AND trend='baixa') OR (decision='venda' AND trend='alta') THEN 'contra'
      ELSE 'lateral'
    END as trend_rel,
    CASE
      WHEN ((decision='compra' AND trend='alta') OR (decision='venda' AND trend='baixa'))
           AND COALESCE(adx,0) > 25 AND indicator_confluence >= 3
           AND EXTRACT(HOUR FROM ts) NOT IN (9,16,17) THEN 'forte'
      WHEN ((decision='compra' AND trend='alta') OR (decision='venda' AND trend='baixa'))
           AND EXTRACT(HOUR FROM ts) NOT IN (9,16,17) THEN 'forte'
      WHEN ((decision='compra' AND trend='alta') OR (decision='venda' AND trend='baixa'))
           AND EXTRACT(HOUR FROM ts) IN (9,16,17) THEN 'medio'
      WHEN trend = 'lateral' AND volatility_20 >= 0.08 THEN 'medio'
      WHEN COALESCE(adx,0) > 20 AND indicator_confluence >= 3 THEN 'medio'
      ELSE 'fraco'
    END as cenario
  FROM with_decision
)
SELECT
  symbol, ts, decision, cenario, trend_rel, trend, close_price, high_volume,
  sma_8, sma_20, sma_50, sma_200, support_60, resistance_60, volatility_20, avg_vol_20,
  rsi_14, macd_line, macd_histogram, atr_14, adx, plus_di, minus_di,
  bb_upper, bb_lower, bb_percent_b, bb_bandwidth, obv_trend,
  bull_score, bear_score, bull_count, bear_count, favor_score, contra_score,
  indicator_confluence, hora,
  w_eng_bull, w_morning, w_hammer, w_doji_dr, w_har_bull,
  w_eng_bear, w_evening, w_shoot, w_doji_gr, w_har_bear,
  CASE cenario WHEN 'forte' THEN 0.5 WHEN 'medio' THEN 0.35 ELSE 0.2 END as tp_ratio,
  CASE cenario WHEN 'forte' THEN 1.5 WHEN 'medio' THEN 2.0 ELSE 2.5 END as stop_ratio,
  CASE cenario WHEN 'forte' THEN 1.0 WHEN 'medio' THEN 0.7 ELSE 0.4 END as tp2_ratio
FROM with_scenario
"""


_VALIDATION_QUERY = """
WITH recommendations AS (
  SELECT * FROM `{project}.{dataset}.trade_recommendations`
  WHERE DATE(created_at) = COALESCE(
    @target_date,
    CAST(DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) AS STRING)
  )
),
outcomes AS (
  SELECT
    r.recommendation_id,
    r.created_at,
    r.symbol,
    r.decision,
    r.cenario,
    r.entry_price,
    r.stop_loss,
    r.target_1,
    r.target_2,
    MIN(CASE WHEN r.decision='compra' AND m.high >= r.target_1 THEN DATETIME_DIFF(m.ts, r.created_at, MINUTE)
             WHEN r.decision='venda' AND m.low <= r.target_1 THEN DATETIME_DIFF(m.ts, r.created_at, MINUTE) END) as tp1_hit_min,
    MIN(CASE WHEN r.decision='compra' AND m.high >= r.target_2 THEN DATETIME_DIFF(m.ts, r.created_at, MINUTE)
             WHEN r.decision='venda' AND m.low <= r.target_2 THEN DATETIME_DIFF(m.ts, r.created_at, MINUTE) END) as tp2_hit_min,
    MIN(CASE WHEN r.decision='compra' AND m.low <= r.stop_loss THEN DATETIME_DIFF(m.ts, r.created_at, MINUTE)
             WHEN r.decision='venda' AND m.high >= r.stop_loss THEN DATETIME_DIFF(m.ts, r.created_at, MINUTE) END) as stop_hit_min,
    ARRAY_AGG(m.close_price ORDER BY m.ts DESC LIMIT 1)[OFFSET(0)] as exit_price,
    COUNT(*) as candles_in_window
  FROM recommendations r
  JOIN `{project}.{dataset}.{table}` m
    ON m.symbol = r.symbol
    AND m.ts > r.created_at
    AND m.ts <= DATETIME_ADD(r.created_at, INTERVAL 60 MINUTE)
  GROUP BY r.recommendation_id, r.created_at, r.symbol, r.decision,
           r.cenario, r.entry_price, r.stop_loss, r.target_1, r.target_2
)
SELECT
  symbol, created_at, decision, cenario, entry_price, stop_loss, target_1,
  tp1_hit_min, tp2_hit_min, stop_hit_min, exit_price,
  CASE
    WHEN stop_hit_min IS NOT NULL AND (tp1_hit_min IS NULL OR stop_hit_min < tp1_hit_min) THEN 'stop_loss'
    WHEN tp2_hit_min IS NOT NULL AND (stop_hit_min IS NULL OR tp2_hit_min < stop_hit_min) THEN 'target_2'
    WHEN tp1_hit_min IS NOT NULL AND (stop_hit_min IS NULL OR tp1_hit_min < stop_hit_min) THEN 'target_1'
    ELSE 'expirado'
  END as outcome,
  CASE
    WHEN decision='compra' THEN ROUND((COALESCE(exit_price, entry_price) - entry_price) / entry_price * 100, 2)
    ELSE ROUND((entry_price - COALESCE(exit_price, entry_price)) / entry_price * 100, 2)
  END as pnl_percent
FROM outcomes
ORDER BY created_at, symbol
"""


def _compute_confidence(
    cenario: str, favor: int, contra: int, hora: int,
    rsi: float, macd_hist: float, adx: float, bb_pct: float,
    indicator_confluence: int,
) -> int:
    ratio = favor / max(contra, 1)
    if cenario == "forte":
        score = 50
        score += 15 if ratio >= 2 else (10 if ratio >= 1.5 else 0)
        score += {12: 15, 10: 10, 11: 10, 14: 5, 15: 5, 13: 3}.get(hora, 0)
        score += 5 if adx > 25 else 0
    elif cenario == "medio":
        score = 35
        score += 15 if ratio >= 2 else (10 if ratio >= 1.5 else 0)
        score += {12: 15, 10: 10, 11: 10, 14: 5, 15: 5, 13: 3}.get(hora, 0)
    else:
        score = 20
        score += 10 if ratio >= 2 else (5 if ratio >= 1.5 else 0)

    # Indicator bonuses/penalties
    score += min(indicator_confluence * 2, 10)
    if macd_hist > 0 and cenario != "fraco":
        score += 3
    if rsi > 70 or rsi < 30:
        score -= 5  # overbought/oversold warning

    return max(20, min(99, score))


def _build_warnings(
    cenario: str, hora: int, high_volume: bool, trend_rel: str,
    favor: int, contra: int, rsi: float, adx: float,
) -> list[str]:
    warnings = []
    if cenario == "fraco":
        warnings.append("Cenario fraco - target conservador")
    if hora in (9, 16, 17):
        warnings.append("Horario de menor assertividade")
    if not high_volume:
        warnings.append("Volume abaixo da media")
    if trend_rel == "contra":
        warnings.append("Operando CONTRA a tendencia")
    if contra > 0 and favor < contra * 2:
        warnings.append("Sinais conflitantes")
    if rsi > 70:
        warnings.append("RSI em sobrecompra (>70)")
    elif rsi < 30:
        warnings.append("RSI em sobrevenda (<30)")
    if adx < 20:
        warnings.append("ADX fraco (<20) - mercado sem tendencia definida")
    return warnings


def _safe_float(val, default=0.0) -> float:
    try:
        return float(val) if val is not None else default
    except (TypeError, ValueError):
        return default


def _safe_int(val, default=0) -> int:
    try:
        return int(val) if val is not None else default
    except (TypeError, ValueError):
        return default


def _extract_patterns(row) -> list[str]:
    """Extract non-zero pattern names from the current candle."""
    patterns = []
    for key, name in _PATTERN_NAMES.items():
        if _safe_int(getattr(row, key, 0)) > 0:
            patterns.append(name)
    return patterns


def _row_to_signal(row) -> dict[str, Any]:
    price = _safe_float(row.close_price)
    tp_r = _safe_float(row.tp_ratio)
    stop_r = _safe_float(row.stop_ratio)
    tp2_r = _safe_float(row.tp2_ratio)
    decision = row.decision
    favor = _safe_int(row.favor_score)
    contra = _safe_int(row.contra_score)

    # Stop/target sizing: Dow Theory (swing + ATR buffer) if available, else SR-based
    support = _safe_float(row.support_60)
    resistance = _safe_float(row.resistance_60)
    vol = _safe_float(row.volatility_20)
    dow_dist = _safe_float(getattr(row, "dow_dist", 0))

    if dow_dist > 0:
        # Dow Theory: swing low/high 15 candles + ATR*0.3 buffer
        dist = dow_dist
    elif decision == "compra":
        dist = abs(price - (support - vol))
    else:
        dist = abs((resistance + vol) - price)

    if decision == "compra":
        stop_loss = round(price - stop_r * dist, 2)
        target_1 = round(price + tp_r * dist, 2)
        target_2 = round(price + tp2_r * dist, 2)
    else:
        stop_loss = round(price + stop_r * dist, 2)
        target_1 = round(price - tp_r * dist, 2)
        target_2 = round(price - tp2_r * dist, 2)

    rsi = _safe_float(row.rsi_14, 50)
    macd_hist = _safe_float(row.macd_histogram)
    adx = _safe_float(row.adx)
    bb_pct = _safe_float(row.bb_percent_b, 0.5)
    indicator_conf = _safe_int(row.indicator_confluence)

    confidence = _compute_confidence(
        row.cenario, favor, contra, _safe_int(row.hora),
        rsi, macd_hist, adx, bb_pct, indicator_conf,
    )
    bull_count = _safe_int(row.bull_count)
    bear_count = _safe_int(row.bear_count)
    support = _safe_float(row.support_60)
    resistance = _safe_float(row.resistance_60)
    vol = _safe_float(row.volatility_20)
    patterns = _extract_patterns(row)

    return {
        "signal": {
            "decision": decision,
            "confidence": confidence,
            "technical_score": round(favor / max(favor + contra, 1) * 100),
            "confluence": f"{bull_count if decision == 'compra' else bear_count}/{bull_count + bear_count}",
        },
        "market": {
            "symbol": row.symbol,
            "timeframe": "1 Minuto",
            "trend": row.trend,
        },
        "analysis": {
            "patterns": patterns,
            "context": (
                f"Ativo em tendencia de {row.trend}"
                f"{' com volume acima da media' if row.high_volume else ' com volume normal'}."
                f" RSI({rsi:.0f})"
                f" | MACD hist {'positivo' if macd_hist > 0 else 'negativo'}"
                f" | ADX({adx:.0f})"
                f" | BB%B({bb_pct:.0%})."
                + (f" OBV confirmando direcao ({row.obv_trend})." if row.obv_trend in ("up", "down") else "")
            ),
            "main_reason": None,
            "cenario": row.cenario,
            "trend_rel": row.trend_rel,
        },
        "levels": {
            "support": [round(support, 2), round(support - vol * 2, 2)],
            "resistance": [round(resistance, 2), round(resistance + vol * 2, 2)],
        },
        "trade_setup": {
            "entry": price,
            "stop_loss": stop_loss,
            "tp_ratio": tp_r,
            "stop_ratio": stop_r,
            "targets": [
                {"label": "TP1", "price": target_1, "risk_reward": f"{tp_r}:1"},
                {"label": "TP2", "price": target_2, "risk_reward": f"{tp2_r}:1"},
            ],
        },
        "risk": {
            "invalidation": (
                f"Fechamento abaixo de {support}" if decision == "compra"
                else f"Fechamento acima de {resistance}"
            ),
            "warnings": _build_warnings(
                row.cenario, _safe_int(row.hora), bool(row.high_volume),
                row.trend_rel, favor, contra, rsi, adx,
            ),
        },
        "metadata": {
            "created_at": row.ts.isoformat() if row.ts else None,
            "bull_score": _safe_int(row.bull_score),
            "bear_score": _safe_int(row.bear_score),
            "sma_8": round(_safe_float(row.sma_8), 4),
            "sma_20": round(_safe_float(row.sma_20), 4),
            "sma_50": round(_safe_float(row.sma_50), 4),
            "sma_200": round(_safe_float(row.sma_200), 4),
            "rsi_14": round(rsi, 1),
            "macd_histogram": round(macd_hist, 4),
            "adx": round(adx, 1),
            "atr_14": round(_safe_float(row.atr_14), 4),
            "bb_percent_b": round(bb_pct, 2),
            "bb_bandwidth": round(_safe_float(row.bb_bandwidth), 4),
            "obv_trend": row.obv_trend,
            "indicator_confluence": indicator_conf,
            "volatility": round(vol, 4),
        },
    }


class SignalService:
    def __init__(self, settings: Settings | None = None, db_client=None) -> None:
        self._settings = settings or get_settings()
        self._client: bigquery.Client | None = None
        self._db = db_client
        self._cache: dict[str, dict[str, Any]] = {}
        self._prev_decisions: dict[str, str] = {}
        self._last_refresh: datetime | None = None

    @property
    def _bq(self) -> bigquery.Client:
        if self._client is None:
            project = self._settings.bigquery_project_id
            self._client = bigquery.Client(project=project)
        return self._client

    @property
    def _firestore(self):
        if self._db is None:
            self._db = firestore.client(app=get_firebase_app())
        return self._db

    def _query_text(self) -> str:
        return _SIGNAL_QUERY.format(
            project=self._settings.bigquery_project_id,
            dataset=self._settings.bigquery_dataset,
            table=self._settings.bigquery_candles_table,
        )

    def refresh(self) -> dict[str, Any]:
        """Run the signal engine query and update the in-memory cache."""
        logger.info("signal_refresh_started")
        query = self._query_text()
        result = self._bq.query(query).result()

        signals: dict[str, dict[str, Any]] = {}
        changed_symbols: list[str] = []
        for row in result:
            signal = _row_to_signal(row)
            symbol = row.symbol
            signals[symbol] = signal

            # Track which signals changed (for LLM hydration)
            new_key = f"{signal['signal']['decision']}:{signal['analysis']['cenario']}"
            if self._prev_decisions.get(symbol) != new_key:
                changed_symbols.append(symbol)
                self._prev_decisions[symbol] = new_key

        # LLM hydration for changed signals
        if changed_symbols and self._settings.llm_hydration_enabled:
            self._hydrate_signals(signals, changed_symbols)

        self._cache = signals
        self._last_refresh = datetime.now(UTC)
        self._persist_signals(signals)

        logger.info(
            "signal_refresh_completed",
            symbols=list(signals.keys()),
            count=len(signals),
            hydrated=len(changed_symbols),
        )
        return {
            "refreshed_at": self._last_refresh.isoformat(),
            "symbols": list(signals.keys()),
            "count": len(signals),
            "hydrated": changed_symbols,
        }

    def _hydrate_signals(self, signals: dict, changed_symbols: list[str]) -> None:
        """Call LLM to generate rich analysis for changed signals."""
        try:
            from app.services.llm_hydration_service import get_llm_hydration_service
            hydration = get_llm_hydration_service()
            for symbol in changed_symbols[:10]:  # max 10 per cycle
                try:
                    analysis = hydration.hydrate(signals[symbol])
                    if analysis:
                        signals[symbol]["analysis"]["main_reason"] = analysis.get("main_reason")
                        if analysis.get("patterns"):
                            signals[symbol]["analysis"]["patterns"] = analysis["patterns"]
                        if analysis.get("context"):
                            signals[symbol]["analysis"]["context"] = analysis["context"]
                except Exception:
                    logger.warning("llm_hydration_failed", symbol=symbol, exc_info=True)
        except ImportError:
            logger.warning("llm_hydration_service_not_available")

    def _persist_signals(self, signals: dict[str, dict[str, Any]]) -> None:
        """Write latest signal per symbol to Firestore (signals_live/{symbol})."""
        batch = self._firestore.batch()
        collection = self._firestore.collection("signals_live")
        refreshed_at = self._last_refresh.isoformat() if self._last_refresh else None

        for symbol, signal in signals.items():
            doc_ref = collection.document(symbol)
            batch.set(doc_ref, {
                **signal,
                "refreshed_at": refreshed_at,
            })

        batch.commit()
        logger.info("signals_persisted_to_firestore", count=len(signals))

    def get_signal(self, symbol: str) -> dict[str, Any] | None:
        """Get the cached signal for a symbol. Falls back to Firestore."""
        signal = self._cache.get(symbol.upper())
        if signal is not None:
            return signal

        doc = self._firestore.collection("signals_live").document(symbol.upper()).get()
        if doc.exists:
            signal = doc.to_dict()
            self._cache[symbol.upper()] = signal
            return signal

        return None

    def get_all_signals(self) -> dict[str, Any]:
        """Get all cached signals. Falls back to Firestore."""
        if not self._cache:
            docs = self._firestore.collection("signals_live").stream()
            for doc in docs:
                self._cache[doc.id] = doc.to_dict()
            if self._cache:
                self._last_refresh = self._cache.get(
                    next(iter(self._cache)), {}
                ).get("refreshed_at")

        return {
            "signals": self._cache,
            "last_refresh": self._last_refresh.isoformat() if isinstance(self._last_refresh, datetime) else self._last_refresh,
            "count": len(self._cache),
        }

    def validate_signals(self, date: str | None = None) -> dict[str, Any]:
        """Validate previous day's signals against actual price movement."""
        logger.info("signal_validation_started", date=date)
        project = self._settings.bigquery_project_id
        dataset = self._settings.bigquery_dataset
        table = self._settings.bigquery_candles_table

        query = _VALIDATION_QUERY.format(project=project, dataset=dataset, table=table)
        params = []
        if date:
            params.append(bigquery.ScalarQueryParameter("target_date", "STRING", date))
        job_config = bigquery.QueryJobConfig(query_parameters=params) if params else None
        result = self._bq.query(query, job_config=job_config).result()

        validations = []
        summary = {"total": 0, "target_1": 0, "target_2": 0, "stop_loss": 0, "expirado": 0}
        for row in result:
            v = {
                "symbol": row.symbol,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "decision": row.decision,
                "cenario": row.cenario,
                "entry_price": float(row.entry_price),
                "target_1": float(row.target_1),
                "stop_loss": float(row.stop_loss),
                "outcome": row.outcome,
                "pnl_percent": float(row.pnl_percent) if row.pnl_percent else 0,
                "tp1_hit_min": int(row.tp1_hit_min) if row.tp1_hit_min else None,
                "stop_hit_min": int(row.stop_hit_min) if row.stop_hit_min else None,
                "exit_price": float(row.exit_price) if row.exit_price else None,
            }
            validations.append(v)
            summary["total"] += 1
            if row.outcome in summary:
                summary[row.outcome] += 1

        decided = summary["target_1"] + summary["target_2"] + summary["stop_loss"]
        wins = summary["target_1"] + summary["target_2"]
        summary["win_rate"] = round(wins / decided * 100, 1) if decided > 0 else 0

        logger.info("signal_validation_completed", **summary)
        return {"date": date or "yesterday", "summary": summary, "validations": validations}


_instance: SignalService | None = None


def get_signal_service() -> SignalService:
    global _instance
    if _instance is None:
        _instance = SignalService()
    return _instance
