import os
import json
import math
import pandas as pd
import ta
from google.cloud import bigquery

RR_CANDIDATES = (1.5, 1.7, 1.85, 2.0)

PATTERN_SPECS = {
    "hammer": {
        "target_direction": "up",
        "aliases": {"hammer", "martelo"},
    },
    "inverted_hammer": {
        "target_direction": "up",
        "aliases": {"inverted_hammer", "inverted hammer", "martelo_invertido", "martelo invertido"},
    },
    "shooting_star": {
        "target_direction": "down",
        "aliases": {"shooting_star", "shooting star", "estrela_cadente", "estrela cadente"},
    },
    "engulfing_bullish": {
        "target_direction": "up",
        "aliases": {"engulfing_bullish", "bullish_engulfing", "engolfo_de_alta", "engolfo de alta"},
    },
    "engulfing_bearish": {
        "target_direction": "down",
        "aliases": {"engulfing_bearish", "bearish_engulfing", "engolfo_de_baixa", "engolfo de baixa"},
    },
    "harami_bullish": {
        "target_direction": "up",
        "aliases": {"harami_bullish", "bullish_harami", "harami_de_alta", "harami de alta"},
    },
    "harami_bearish": {
        "target_direction": "down",
        "aliases": {"harami_bearish", "bearish_harami", "harami_de_baixa", "harami de baixa"},
    },
    "piercing_line": {
        "target_direction": "up",
        "aliases": {"piercing_line", "piercing line", "linha_de_perfuracao", "linha de perfuracao"},
    },
    "dark_cloud_cover": {
        "target_direction": "down",
        "aliases": {"dark_cloud_cover", "dark cloud cover", "nuvem_escura", "nuvem escura"},
    },
    "morning_star": {
        "target_direction": "up",
        "aliases": {"morning_star", "morning star", "estrela_da_manha", "estrela da manha"},
    },
    "evening_star": {
        "target_direction": "down",
        "aliases": {"evening_star", "evening star", "estrela_da_tarde", "estrela da tarde"},
    },
    "doji_dragonfly": {
        "target_direction": "up",
        "aliases": {"doji_dragonfly", "dragonfly_doji", "doji_dragonfly", "doji_libelula", "doji libelula"},
    },
    "doji_gravestone": {
        "target_direction": "down",
        "aliases": {"doji_gravestone", "gravestone_doji", "doji_lapide", "doji lapide"},
    },
}


def _get_bq_client() -> bigquery.Client:
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    return bigquery.Client(project=project) if project else bigquery.Client()

def _get_table_id() -> str:
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    dataset = os.getenv("CEDRO_DATASET")
    table = os.getenv("CEDRO_TABLE")
    if not all([project, dataset, table]):
        return "seu-projeto.seu_dataset.market_candles_1m"
    return f"{project}.{dataset}.{table}"


def _get_volume_profile_view_id() -> str:
    return os.getenv(
        "CEDRO_VOLUME_PROFILE_VIEW",
        "pc-open-capital-dev.sbx.mv_daily_volume_profile",
    )


def _get_patterns_view_id() -> str:
    return os.getenv(
        "CEDRO_PATTERNS_VIEW",
        "pc-open-capital-dev.sbx.vw_candles_with_patterns",
    )


def _get_future_candles_view_id() -> str:
    return os.getenv(
        "CEDRO_FUTURE_CANDLES_VIEW",
        "pc-open-capital-dev.sbx.vw_pattern_future_candles",
    )


def _normalize_pattern_name(pattern_name: str) -> str | None:
    normalized = str(pattern_name or "").strip().lower().replace("-", "_")
    for canonical_name, spec in PATTERN_SPECS.items():
        if normalized == canonical_name or normalized in spec["aliases"]:
            return canonical_name
    return None


def _historical_recommendation(target_direction: str, win_rate: float) -> str:
    follows_pattern = win_rate >= 50

    if target_direction == "up":
        return "buy" if follows_pattern else "sell"
    return "sell" if follows_pattern else "buy"


def _compute_pattern_probability(recommendation: str, win_rate: float) -> float:
    directional_probability = win_rate if recommendation == "buy" else 100 - win_rate
    return _clamp(directional_probability, 0, 100)


def _compute_statistical_confidence(total_occurrences: int, win_rate: float) -> tuple[float, str]:
    if total_occurrences <= 0:
        return 50.0, "low"

    directional_probability = max(win_rate, 100 - win_rate)
    edge = abs(win_rate - 50.0)
    sample_factor = min(math.log10(total_occurrences + 1) / 2.3, 1.0)
    confidence_score = directional_probability + min(edge * sample_factor * 2.2, 15.0)
    confidence_score = _clamp(confidence_score, 50.0, 95.0)

    if confidence_score >= 75:
        confidence_label = "high"
    elif confidence_score >= 65:
        confidence_label = "medium"
    else:
        confidence_label = "low"

    return round(confidence_score, 2), confidence_label


def _confidence_label_from_score(confidence_score: float) -> str:
    if confidence_score >= 75:
        return "high"
    if confidence_score >= 65:
        return "medium"
    return "low"


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _parse_json_payload(payload: str) -> dict:
    try:
        data = json.loads(payload)
        return data if isinstance(data, dict) else {}
    except (TypeError, json.JSONDecodeError):
        return {}


def _to_float(value: object, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        numeric_value = float(value)
        if math.isnan(numeric_value) or math.isinf(numeric_value):
            return default
        return numeric_value
    except (TypeError, ValueError):
        return default


def _pct_distance(reference: float, level: float | None) -> float | None:
    if level is None or reference == 0:
        return None
    return abs(level - reference) / abs(reference) * 100


def _normalize_direction(value: str | None) -> str | None:
    normalized = str(value or "").strip().lower()
    mapping = {
        "up": "up",
        "bullish": "up",
        "bull": "up",
        "buy": "up",
        "compra": "up",
        "call": "up",
        "down": "down",
        "bearish": "down",
        "bear": "down",
        "sell": "down",
        "venda": "down",
        "put": "down",
    }
    return mapping.get(normalized)


def _confidence_label(probability: float) -> str:
    if probability >= 75:
        return "high"
    if probability >= 65:
        return "medium"
    return "low"


def _direction_to_trade_action(direction: str) -> str:
    return "buy" if direction == "up" else "sell"


def _trend_from_indicators(close_price: float, ema_20: float, ema_50: float) -> str:
    if close_price > ema_20 > ema_50:
        return "uptrend"
    if close_price < ema_20 < ema_50:
        return "downtrend"
    return "neutral"


def _rsi_bucket(rsi: float) -> str:
    if rsi > 70:
        return "overbought"
    if rsi < 30:
        return "oversold"
    return "neutral"


def _compute_level_distances(close_price: float, supports: list[dict], resistances: list[dict]) -> dict[str, float | None]:
    nearest_support = supports[0]["price"] if supports else None
    nearest_resistance = resistances[0]["price"] if resistances else None
    return {
        "nearest_support": nearest_support,
        "nearest_support_distance_pct": _pct_distance(close_price, nearest_support),
        "nearest_resistance": nearest_resistance,
        "nearest_resistance_distance_pct": _pct_distance(close_price, nearest_resistance),
    }


def _score_trade_recommendation(
    symbol: str,
    pattern_name: str,
    target_direction: str,
    indicators: dict,
    levels: dict,
    history: dict,
    visual_direction: str | None = None,
) -> dict:
    close_price = _to_float(indicators.get("close_price"))
    rsi = _to_float(indicators.get("RSI_14"), 50.0)
    macd = _to_float(indicators.get("MACD"))
    macd_signal = _to_float(indicators.get("MACD_Signal"))
    macd_hist = _to_float(indicators.get("MACD_Histogram"))
    ema_20 = _to_float(indicators.get("EMA_20"), close_price)
    ema_50 = _to_float(indicators.get("EMA_50"), close_price)
    ema_20_slope_pct = _to_float(indicators.get("EMA_20_slope_pct"))
    ema_50_slope_pct = _to_float(indicators.get("EMA_50_slope_pct"))
    bollinger_position = _to_float(indicators.get("bollinger_position"), 0.5)
    realized_volatility = max(_to_float(indicators.get("realized_volatility_15m_pct")), 0.12)
    return_5m = _to_float(indicators.get("return_5m_pct"))
    return_15m = _to_float(indicators.get("return_15m_pct"))
    supports = levels.get("nearest_supports", [])
    resistances = levels.get("nearest_resistances", [])
    level_distances = _compute_level_distances(close_price, supports, resistances)
    nearest_support_distance = _to_float(level_distances["nearest_support_distance_pct"], default=999.0)
    nearest_resistance_distance = _to_float(level_distances["nearest_resistance_distance_pct"], default=999.0)
    trend_state = indicators.get("trend_state") or _trend_from_indicators(close_price, ema_20, ema_50)
    rsi_category = indicators.get("rsi_category") or _rsi_bucket(rsi)
    near_level_threshold = max(0.18, realized_volatility * 1.25)

    score_components: list[dict[str, float | str]] = [
        {"name": "pattern_detected", "score": 6.0},
    ]

    def add_component(name: str, score: float) -> None:
        if score:
            score_components.append({"name": name, "score": round(score, 2)})

    if visual_direction:
        if visual_direction == target_direction:
            add_component("visual_alignment", 4.0)
        else:
            add_component("visual_alignment", -6.0)

    if target_direction == "up":
        add_component("trend_alignment", 8.0 if trend_state == "uptrend" else -8.0 if trend_state == "downtrend" else 0.0)
        bullish_structure = close_price > ema_20 > ema_50
        bearish_structure = close_price < ema_20 < ema_50
        add_component("ema_structure", 6.0 if bullish_structure else -6.0 if bearish_structure else 0.0)
        add_component("ema_slope", 3.0 if ema_20_slope_pct > 0 and ema_50_slope_pct >= 0 else -3.0 if ema_20_slope_pct < 0 and ema_50_slope_pct <= 0 else 0.0)
        add_component("macd_regime", 6.0 if macd >= macd_signal and macd_hist >= 0 else -6.0 if macd < macd_signal and macd_hist < 0 else 0.0)
        if rsi <= 35:
            add_component("rsi_context", 6.0)
        elif rsi <= 60:
            add_component("rsi_context", 2.0)
        elif rsi >= 72:
            add_component("rsi_context", -6.0)
        if bollinger_position <= 0.2:
            add_component("bollinger_context", 4.0)
        elif bollinger_position >= 0.85:
            add_component("bollinger_context", -4.0)
        if nearest_support_distance <= near_level_threshold:
            add_component("support_proximity", 10.0)
        if nearest_resistance_distance <= near_level_threshold:
            add_component("resistance_proximity", -8.0)
        if return_5m > 0 and return_15m > 0:
            add_component("recent_flow", 2.0)
        elif return_5m < 0 and return_15m < 0:
            add_component("recent_flow", -2.0)
    else:
        add_component("trend_alignment", 8.0 if trend_state == "downtrend" else -8.0 if trend_state == "uptrend" else 0.0)
        bearish_structure = close_price < ema_20 < ema_50
        bullish_structure = close_price > ema_20 > ema_50
        add_component("ema_structure", 6.0 if bearish_structure else -6.0 if bullish_structure else 0.0)
        add_component("ema_slope", 3.0 if ema_20_slope_pct < 0 and ema_50_slope_pct <= 0 else -3.0 if ema_20_slope_pct > 0 and ema_50_slope_pct >= 0 else 0.0)
        add_component("macd_regime", 6.0 if macd <= macd_signal and macd_hist <= 0 else -6.0 if macd > macd_signal and macd_hist > 0 else 0.0)
        if rsi >= 65:
            add_component("rsi_context", 6.0)
        elif rsi >= 40:
            add_component("rsi_context", 2.0)
        elif rsi <= 28:
            add_component("rsi_context", -6.0)
        if bollinger_position >= 0.8:
            add_component("bollinger_context", 4.0)
        elif bollinger_position <= 0.15:
            add_component("bollinger_context", -4.0)
        if nearest_resistance_distance <= near_level_threshold:
            add_component("resistance_proximity", 10.0)
        if nearest_support_distance <= near_level_threshold:
            add_component("support_proximity", -8.0)
        if return_5m < 0 and return_15m < 0:
            add_component("recent_flow", 2.0)
        elif return_5m > 0 and return_15m > 0:
            add_component("recent_flow", -2.0)

    best_scenario = history.get("best_scenario") or {}
    total_setups = int(best_scenario.get("total_setups_triggered", 0) or 0)
    expected_value = _to_float(best_scenario.get("expected_value_r"))
    win_rate_value = _to_float(best_scenario.get("win_rate_value"))
    rr_ratio = _to_float(best_scenario.get("risk_reward_ratio"), RR_CANDIDATES[0])
    breakeven_win_rate = 100 / (1 + rr_ratio) if rr_ratio > 0 else 50.0
    sample_factor = min(math.log10(total_setups + 1) / 2.0, 1.0) if total_setups > 0 else 0.0
    edge_vs_breakeven = (win_rate_value - breakeven_win_rate) * sample_factor
    history_score = (expected_value * 8.0) + (edge_vs_breakeven * 0.18)
    if total_setups < 30:
        history_score *= 0.45
    elif total_setups < 50:
        history_score *= 0.7
    history_score = _clamp(history_score, -10.0, 12.0)
    add_component("historical_edge", history_score)

    raw_probability = 50.0 + sum(_to_float(item["score"]) for item in score_components)
    probability = int(round(_clamp(raw_probability, 5.0, 95.0)))
    recommended_decision = _direction_to_trade_action(target_direction) if probability >= 65 else "stay_out"

    return {
        "symbol": symbol,
        "pattern": pattern_name,
        "pattern_direction": target_direction,
        "recommended_decision": recommended_decision,
        "probability": probability,
        "confidence": _confidence_label(probability),
        "trend_filter": trend_state,
        "rsi_filter": rsi_category,
        "best_risk_reward_ratio": best_scenario.get("risk_reward_ratio"),
        "history_sample_size": total_setups,
        "near_level_threshold_pct": round(near_level_threshold, 4),
        "level_context": {
            "nearest_support": level_distances["nearest_support"],
            "nearest_support_distance_pct": level_distances["nearest_support_distance_pct"],
            "nearest_resistance": level_distances["nearest_resistance"],
            "nearest_resistance_distance_pct": level_distances["nearest_resistance_distance_pct"],
        },
        "score_components": score_components,
        "context_snapshot": {
            "close_price": close_price,
            "trend_state": trend_state,
            "rsi_14": round(rsi, 2),
            "rsi_category": rsi_category,
            "macd_histogram": round(macd_hist, 6),
            "ema_20": round(ema_20, 6),
            "ema_50": round(ema_50, 6),
            "ema_20_slope_pct": round(ema_20_slope_pct, 4),
            "ema_50_slope_pct": round(ema_50_slope_pct, 4),
            "bollinger_position": round(bollinger_position, 4),
            "return_5m_pct": round(return_5m, 4),
            "return_15m_pct": round(return_15m, 4),
            "realized_volatility_15m_pct": round(realized_volatility, 4),
        },
    }


def get_current_indicators(symbol: str) -> str:
    """
    Retorna os indicadores técnicos atuais (RSI, MACD, Médias Móveis, Bandas de Bollinger) 
    para um ativo específico com base nos últimos dados de 1 minuto.
    
    Args:
        symbol: Ticker do ativo (ex: 'PETR4', 'VALE3').
        
    Returns:
        Um JSON em string contendo os valores atuais dos indicadores.
    """
    client = _get_bq_client()
    table_id = _get_table_id()
    
    query = f"""
        SELECT ts, open_price as open, high, low, close_price as close, volume_financial as volume
        FROM `{table_id}`
        WHERE symbol = @symbol
          AND ts >= DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 5 DAY)
        ORDER BY ts DESC
        LIMIT 150
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("symbol", "STRING", symbol),
        ]
    )
    
    try:
        df = client.query(query, job_config=job_config).to_dataframe()
    except Exception as e:
        return json.dumps({"error": f"Erro ao consultar o BigQuery: {str(e)}"})
    
    if df.empty or len(df) < 30:
        return json.dumps({"error": f"Não há dados suficientes recentes para calcular indicadores de {symbol}."})
        
    df = df.sort_values(by="ts").reset_index(drop=True)
    
    # Calcular indicadores técnicos usando a biblioteca 'ta'
    macd = ta.trend.MACD(df['close'], window_slow=26, window_fast=12, window_sign=9)
    bb = ta.volatility.BollingerBands(df['close'], window=20, window_dev=2)
    
    df['RSI_14'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    df['MACD_Histogram'] = macd.macd_diff()
    df['EMA_20'] = ta.trend.EMAIndicator(df['close'], window=20).ema_indicator()
    df['EMA_50'] = ta.trend.EMAIndicator(df['close'], window=50).ema_indicator()
    df['Bollinger_Upper'] = bb.bollinger_hband()
    df['Bollinger_Lower'] = bb.bollinger_lband()
    
    last_row = df.iloc[-1]
    prev_row = df.iloc[-2] if len(df) >= 2 else last_row
    close_series = df["close"]
    recent_returns = close_series.pct_change()
    bollinger_width = (
        ((last_row.get("Bollinger_Upper", 0) - last_row.get("Bollinger_Lower", 0)) / last_row["close"]) * 100
        if pd.notna(last_row.get("Bollinger_Upper")) and pd.notna(last_row.get("Bollinger_Lower")) and last_row["close"]
        else 0.0
    )
    bollinger_position = 0.5
    upper_band = last_row.get("Bollinger_Upper")
    lower_band = last_row.get("Bollinger_Lower")
    if pd.notna(upper_band) and pd.notna(lower_band) and upper_band != lower_band:
        bollinger_position = float((last_row["close"] - lower_band) / (upper_band - lower_band))

    candle_range = max(float(last_row["high"] - last_row["low"]), 1e-9)
    candle_body = abs(float(last_row["close"] - last_row["open"]))
    upper_wick = float(last_row["high"] - max(last_row["open"], last_row["close"]))
    lower_wick = float(min(last_row["open"], last_row["close"]) - last_row["low"])

    ema_20 = float(last_row.get("EMA_20", 0) if pd.notna(last_row.get("EMA_20")) else 0)
    ema_50 = float(last_row.get("EMA_50", 0) if pd.notna(last_row.get("EMA_50")) else 0)
    close_price = float(last_row["close"])
    trend_state = _trend_from_indicators(close_price, ema_20, ema_50)
    rsi_14 = float(last_row.get("RSI_14", 0) if pd.notna(last_row.get("RSI_14")) else 0)
    rsi_previous = float(prev_row.get("RSI_14", rsi_14) if pd.notna(prev_row.get("RSI_14")) else rsi_14)
    ema_20_base = _to_float(df.iloc[-6]["EMA_20"]) if len(df) >= 6 else 0.0
    ema_50_base = _to_float(df.iloc[-11]["EMA_50"]) if len(df) >= 11 else 0.0
    close_5m_base = _to_float(df.iloc[-6]["close"]) if len(df) >= 6 else 0.0
    close_15m_base = _to_float(df.iloc[-16]["close"]) if len(df) >= 16 else 0.0
    
    result = {
        "symbol": symbol,
        "timestamp": str(last_row['ts']),
        "close_price": close_price,
        "RSI_14": rsi_14,
        "RSI_14_previous": rsi_previous,
        "RSI_14_slope": round(rsi_14 - rsi_previous, 4),
        "MACD": float(last_row.get('MACD', 0) if pd.notna(last_row.get('MACD')) else 0),
        "MACD_Signal": float(last_row.get('MACD_Signal', 0) if pd.notna(last_row.get('MACD_Signal')) else 0),
        "MACD_Histogram": float(last_row.get('MACD_Histogram', 0) if pd.notna(last_row.get('MACD_Histogram')) else 0),
        "MACD_Histogram_previous": float(prev_row.get('MACD_Histogram', 0) if pd.notna(prev_row.get('MACD_Histogram')) else 0),
        "MACD_Histogram_slope": round(
            float(last_row.get('MACD_Histogram', 0) if pd.notna(last_row.get('MACD_Histogram')) else 0)
            - float(prev_row.get('MACD_Histogram', 0) if pd.notna(prev_row.get('MACD_Histogram')) else 0),
            6,
        ),
        "EMA_20": ema_20,
        "EMA_50": ema_50,
        "trend_state": trend_state,
        "rsi_category": _rsi_bucket(rsi_14),
        "price_vs_ema_20_pct": round(((close_price / ema_20) - 1) * 100, 4) if ema_20 else 0.0,
        "price_vs_ema_50_pct": round(((close_price / ema_50) - 1) * 100, 4) if ema_50 else 0.0,
        "ema_spread_pct": round(((ema_20 / ema_50) - 1) * 100, 4) if ema_50 else 0.0,
        "EMA_20_slope_pct": round(((ema_20 / ema_20_base) - 1) * 100, 4) if ema_20_base else 0.0,
        "EMA_50_slope_pct": round(((ema_50 / ema_50_base) - 1) * 100, 4) if ema_50_base else 0.0,
        "Bollinger_Upper": float(last_row.get('Bollinger_Upper', 0) if pd.notna(last_row.get('Bollinger_Upper')) else 0),
        "Bollinger_Lower": float(last_row.get('Bollinger_Lower', 0) if pd.notna(last_row.get('Bollinger_Lower')) else 0),
        "bollinger_position": round(_clamp(bollinger_position, 0.0, 1.0), 4),
        "bollinger_width_pct": round(bollinger_width, 4),
        "return_1m_pct": round(_to_float(recent_returns.iloc[-1]) * 100, 4) if len(recent_returns) >= 1 else 0.0,
        "return_5m_pct": round(((close_price / close_5m_base) - 1) * 100, 4) if close_5m_base else 0.0,
        "return_15m_pct": round(((close_price / close_15m_base) - 1) * 100, 4) if close_15m_base else 0.0,
        "realized_volatility_15m_pct": round(_to_float(recent_returns.tail(15).std(ddof=0)) * 100, 4),
        "last_candle_range_pct": round((candle_range / close_price) * 100, 4) if close_price else 0.0,
        "last_candle_body_ratio": round(candle_body / candle_range, 4),
        "last_candle_upper_wick_ratio": round(upper_wick / candle_range, 4),
        "last_candle_lower_wick_ratio": round(lower_wick / candle_range, 4),
    }
    
    return json.dumps(result)


def get_key_levels(symbol: str) -> str:
    """
    Retorna as zonas de Suporte e Resistência mais fortes atuais baseadas no histórico 
    de volume e ação de preço (Volume Profile simplificado).
    
    Args:
        symbol: Ticker do ativo (ex: 'PETR4', 'VALE3').
        
    Returns:
        Um JSON em string com as zonas de interesse de preço.
    """
    client = _get_bq_client()
    volume_profile_view_id = _get_volume_profile_view_id()
    candles_table_id = _get_table_id()
    
    query = f"""
        WITH PriceBands AS (
            SELECT 
                price_level,
                SUM(total_volume) as total_volume
            FROM `{volume_profile_view_id}`
            WHERE symbol = @symbol
              AND market_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 15 DAY)
            GROUP BY price_level
        ),
        RankedLevels AS (
            SELECT 
                price_level, 
                total_volume,
                NTILE(10) OVER (ORDER BY total_volume DESC) as volume_percentile
            FROM PriceBands
        ),
        CurrentPrice AS (
            SELECT close_price FROM `{candles_table_id}` 
            WHERE symbol = @symbol ORDER BY ts DESC LIMIT 1
        ),
        Supports AS (
            SELECT
                r.price_level,
                r.total_volume,
                'Support' as level_type
            FROM RankedLevels r
            CROSS JOIN CurrentPrice c
            WHERE r.volume_percentile = 1
              AND r.price_level < c.close_price
            ORDER BY ABS(r.price_level - c.close_price) ASC
            LIMIT 3
        ),
        Resistances AS (
            SELECT
                r.price_level,
                r.total_volume,
                'Resistance' as level_type
            FROM RankedLevels r
            CROSS JOIN CurrentPrice c
            WHERE r.volume_percentile = 1
              AND r.price_level >= c.close_price
            ORDER BY ABS(r.price_level - c.close_price) ASC
            LIMIT 3
        )
        SELECT * FROM Supports
        UNION ALL
        SELECT * FROM Resistances
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("symbol", "STRING", symbol),
        ]
    )
    
    try:
        rows = client.query(query, job_config=job_config).result()
        supports = []
        resistances = []
        
        for row in rows:
            level = {"price": row.price_level, "volume_score": row.total_volume}
            if row.level_type == 'Support':
                supports.append(level)
            else:
                resistances.append(level)
                
        return json.dumps({
            "symbol": symbol,
            "nearest_supports": supports,
            "nearest_resistances": resistances
        })
    except Exception as e:
         return json.dumps({"error": str(e)})


def get_pattern_winrate(symbol: str, pattern_name: str) -> str:
    """
    [DEFASADA] Consulta a taxa de probabilidade histórica de um padrão de candlestick dar lucro 
    no próximo candle para um determinado ativo.
    Esta ferramenta está marcada como defasada e será removida ou substituída em versões futuras.
    Prefira o uso de get_day_trade_backtest para análises mais completas.
    
    Padrões suportados incluem hammer, inverted_hammer, engulfing_bullish,
    engulfing_bearish, harami_bullish, harami_bearish, piercing_line,
    dark_cloud_cover, morning_star, evening_star, doji_dragonfly,
    doji_gravestone e shooting_star.
    
    Args:
        symbol: Ticker do ativo (ex: 'PETR4', 'VALE3').
        pattern_name: O nome do padrão de candlestick.
        
    Returns:
        Um JSON em string com a taxa de vitória e número de ocorrências.
    """
    # Tool defasada para melhoria de qualidade futura
    print(f"AVISO: get_pattern_winrate para {symbol} foi chamada mas está DEFASADA.")
    client = _get_bq_client()
    patterns_view_id = _get_patterns_view_id()
    
    normalized_pattern_name = _normalize_pattern_name(pattern_name)
    if not normalized_pattern_name:
        supported_patterns = ", ".join(sorted(PATTERN_SPECS.keys()))
        return json.dumps({
            "error": f"Padrão '{pattern_name}' não suportado.",
            "supported_patterns": supported_patterns,
        })

    pattern_spec = PATTERN_SPECS[normalized_pattern_name]
    target_direction = pattern_spec["target_direction"]
    pattern_column = f"is_{normalized_pattern_name}"

    query = f"""
        WITH Candlesticks AS (
            SELECT 
                close_price,
                next_close_price
            FROM `{patterns_view_id}`
            WHERE symbol = @symbol
              AND ts >= DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 60 DAY)
              AND {pattern_column} = TRUE
              AND next_close_price IS NOT NULL
        )
        SELECT 
            COUNT(*) as total_occurrences,
            SUM(CASE 
                WHEN '{target_direction}' = 'up' AND next_close_price > close_price THEN 1
                WHEN '{target_direction}' = 'down' AND next_close_price < close_price THEN 1
                ELSE 0 
            END) as successful_trades
        FROM Candlesticks
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("symbol", "STRING", symbol),
        ]
    )
    
    try:
        rows = list(client.query(query, job_config=job_config).result())
        if not rows or rows[0].total_occurrences == 0:
            fallback_recommendation = _historical_recommendation(target_direction, 50.0)
            confidence_score, statistical_confidence_label = _compute_statistical_confidence(0, 50.0)
            probability_of_success = _compute_pattern_probability(fallback_recommendation, 50.0)
            return json.dumps({
                "pattern": normalized_pattern_name,
                "win_rate": "0%",
                "total_occurrences": 0,
                "recommendation": fallback_recommendation,
                "confidence": statistical_confidence_label,
                "confidence_score": confidence_score,
                "statistical_confidence": statistical_confidence_label,
                "probability_of_success": f"{probability_of_success:.2f}%",
                "message": "Padrão não encontrado recentemente. Use os demais sinais técnicos para confirmar a direção."
            })
            
        total = rows[0].total_occurrences
        success = rows[0].successful_trades if rows[0].successful_trades else 0
        win_rate = (success / total) * 100
        recommendation = _historical_recommendation(target_direction, win_rate)
        confidence_score, statistical_confidence_label = _compute_statistical_confidence(total, win_rate)
        probability_of_success = _compute_pattern_probability(recommendation, win_rate)
        
        return json.dumps({
            "pattern": normalized_pattern_name,
            "win_rate": f"{win_rate:.2f}%",
            "total_occurrences": total,
            "target_direction": target_direction,
            "recommendation": recommendation,
            "confidence": _confidence_label_from_score(confidence_score),
            "confidence_score": confidence_score,
            "statistical_confidence": statistical_confidence_label,
            "probability_of_success": f"{probability_of_success:.2f}%",
            "successful_trades": success,
        })
    except Exception as e:
         return json.dumps({"error": str(e)})


def _run_day_trade_backtest_matrix(
    client: bigquery.Client,
    future_candles_view_id: str,
    symbol: str,
    normalized_pattern_name: str,
    target_direction: str,
    rr_candidates: tuple[float, ...],
    trend_filter: str | None = None,
    rsi_filter: str | None = None,
) -> list[dict]:
    pattern_column = f"is_{normalized_pattern_name}"
    query_filters = [
        "symbol = @symbol",
        f"{pattern_column} = TRUE",
        "setup_ts >= DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 60 DAY)",
    ]
    query_params = [bigquery.ScalarQueryParameter("symbol", "STRING", symbol)]

    if trend_filter:
        query_filters.append("trend = @trend")
        query_params.append(bigquery.ScalarQueryParameter("trend", "STRING", trend_filter.lower()))

    if rsi_filter:
        query_filters.append("rsi_category = @rsi_category")
        query_params.append(bigquery.ScalarQueryParameter("rsi_category", "STRING", rsi_filter.lower()))

    where_clause = " AND ".join(query_filters)
    rr_literal = ", ".join(f"{float(rr):g}" for rr in rr_candidates)

    if target_direction == "up":
        query = f"""
            WITH rr_values AS (
                SELECT rr_ratio FROM UNNEST([{rr_literal}]) AS rr_ratio
            ),
            TargetSetups AS (
                SELECT
                    rr.rr_ratio,
                    setup_ts,
                    setup_high AS entry_price,
                    setup_low AS stop_loss,
                    setup_high + ((setup_high - setup_low) * rr.rr_ratio) AS take_profit,
                    future_candles
                FROM `{future_candles_view_id}`
                CROSS JOIN rr_values rr
                WHERE {where_clause}
            ),
            Evaluation AS (
                SELECT
                    rr_ratio,
                    setup_ts,
                    future_candles,
                    stop_loss,
                    take_profit,
                    (SELECT AS STRUCT MIN(CASE WHEN c.high >= entry_price THEN c.ts END) AS entry_ts
                     FROM UNNEST(future_candles) c) AS entry_data
                FROM TargetSetups
            ),
            TradeResults AS (
                SELECT
                    rr_ratio,
                    setup_ts,
                    (SELECT CASE WHEN c.low <= stop_loss THEN 'loss' WHEN c.high >= take_profit THEN 'win' END
                     FROM UNNEST(future_candles) c
                     WHERE c.ts >= entry_data.entry_ts AND (c.low <= stop_loss OR c.high >= take_profit)
                     ORDER BY c.ts ASC LIMIT 1) AS result
                FROM Evaluation
                WHERE entry_data.entry_ts IS NOT NULL
            )
            SELECT rr_ratio, COUNT(*) AS total, COUNTIF(result = 'win') AS wins, COUNTIF(result = 'loss') AS losses
            FROM TradeResults
            GROUP BY rr_ratio
            ORDER BY rr_ratio
        """
    else:
        query = f"""
            WITH rr_values AS (
                SELECT rr_ratio FROM UNNEST([{rr_literal}]) AS rr_ratio
            ),
            TargetSetups AS (
                SELECT
                    rr.rr_ratio,
                    setup_ts,
                    setup_low AS entry_price,
                    setup_high AS stop_loss,
                    setup_low - ((setup_high - setup_low) * rr.rr_ratio) AS take_profit,
                    future_candles
                FROM `{future_candles_view_id}`
                CROSS JOIN rr_values rr
                WHERE {where_clause}
            ),
            Evaluation AS (
                SELECT
                    rr_ratio,
                    setup_ts,
                    future_candles,
                    stop_loss,
                    take_profit,
                    (SELECT AS STRUCT MIN(CASE WHEN c.low <= entry_price THEN c.ts END) AS entry_ts
                     FROM UNNEST(future_candles) c) AS entry_data
                FROM TargetSetups
            ),
            TradeResults AS (
                SELECT
                    rr_ratio,
                    setup_ts,
                    (SELECT CASE WHEN c.high >= stop_loss THEN 'loss' WHEN c.low <= take_profit THEN 'win' END
                     FROM UNNEST(future_candles) c
                     WHERE c.ts >= entry_data.entry_ts AND (c.high >= stop_loss OR c.low <= take_profit)
                     ORDER BY c.ts ASC LIMIT 1) AS result
                FROM Evaluation
                WHERE entry_data.entry_ts IS NOT NULL
            )
            SELECT rr_ratio, COUNT(*) AS total, COUNTIF(result = 'win') AS wins, COUNTIF(result = 'loss') AS losses
            FROM TradeResults
            GROUP BY rr_ratio
            ORDER BY rr_ratio
        """

    rows = list(client.query(query, job_config=bigquery.QueryJobConfig(query_parameters=query_params)).result())
    results: list[dict] = []
    for row in rows:
        total = int(row.total or 0)
        wins = int(row.wins or 0)
        losses = int(row.losses or 0)
        win_rate_value = (wins / total * 100) if total > 0 else 0.0
        rr_ratio = float(row.rr_ratio)
        expected_value = (win_rate_value / 100 * rr_ratio) - ((100 - win_rate_value) / 100 * 1)
        results.append(
            {
                "risk_reward_ratio": rr_ratio,
                "win_rate": f"{win_rate_value:.2f}%",
                "win_rate_value": round(win_rate_value, 4),
                "total_setups_triggered": total,
                "wins": wins,
                "losses": losses,
                "expected_value_r": round(expected_value, 4),
                "mathematical_expectation": f"{expected_value:.2f} R",
            }
        )
    return results


def get_day_trade_backtest(symbol: str, pattern_name: str, risk_reward_ratio: float = 1.5, trend_filter: str | None = None, rsi_filter: str | None = None) -> str:
    """
    Simula uma operação de Day Trade completa baseada no padrão especificado.
    
    A simulação funciona assim:
    1. Compra/Venda ocorre no rompimento da máxima ou mínima da vela do padrão.
    2. O Stop Loss é posicionado no extremo oposto da vela do padrão.
    3. O Take Profit (Alvo) é definido usando a razão Risco/Retorno (risk_reward_ratio).
    4. Analisa os próximos 60 minutos para verificar qual é atingido primeiro.
    
    Args:
        symbol: Ticker do ativo (ex: 'PETR4', 'VALE3').
        pattern_name: O nome do padrão de candlestick.
        risk_reward_ratio: A relação de Risco/Retorno para o alvo (default: 1.5).
        trend_filter: Filtro de tendência opcional ('uptrend', 'downtrend' ou 'neutral').
        rsi_filter: Filtro de RSI opcional ('overbought', 'oversold' ou 'neutral').
        
    Returns:
        Um JSON contendo os resultados consolidados do backtest (total de entradas, wins, losses, win rate real).
    """
    client = _get_bq_client()
    future_candles_view_id = _get_future_candles_view_id()
    
    normalized_pattern_name = _normalize_pattern_name(pattern_name)
    if not normalized_pattern_name:
        supported_patterns = ", ".join(sorted(PATTERN_SPECS.keys()))
        return json.dumps({
            "error": f"Padrão '{pattern_name}' não suportado.",
            "supported_patterns": supported_patterns,
        })

    pattern_spec = PATTERN_SPECS[normalized_pattern_name]
    target_direction = pattern_spec["target_direction"]

    try:
        scenarios = _run_day_trade_backtest_matrix(
            client=client,
            future_candles_view_id=future_candles_view_id,
            symbol=symbol,
            normalized_pattern_name=normalized_pattern_name,
            target_direction=target_direction,
            rr_candidates=(float(risk_reward_ratio),),
            trend_filter=trend_filter,
            rsi_filter=rsi_filter,
        )
        if not scenarios or scenarios[0]["total_setups_triggered"] == 0:
            return json.dumps({
                "pattern": normalized_pattern_name,
                "win_rate": "0%",
                "total_setups_triggered": 0,
                "message": f"Nenhum trade acionado para {normalized_pattern_name} nos últimos 60 dias."
            })
        scenario = scenarios[0]
        return json.dumps({
            "pattern": normalized_pattern_name,
            "target_direction": target_direction,
            **scenario,
        })
    except Exception as e:
         return json.dumps({"error": str(e)})


def get_trade_recommendation(symbol: str, pattern_name: str, visual_direction: str | None = None) -> str:
    """
    Consolida contexto quantitativo, níveis de preço e backtest multi-cenário
    em uma recomendação determinística de compra, venda ou ficar de fora.
    """
    normalized_pattern_name = _normalize_pattern_name(pattern_name)
    if not normalized_pattern_name:
        supported_patterns = ", ".join(sorted(PATTERN_SPECS.keys()))
        return json.dumps({
            "error": f"Padrão '{pattern_name}' não suportado.",
            "supported_patterns": supported_patterns,
        })

    indicators = _parse_json_payload(get_current_indicators(symbol))
    if indicators.get("error"):
        return json.dumps(indicators)

    levels = _parse_json_payload(get_key_levels(symbol))
    if levels.get("error"):
        return json.dumps(levels)

    pattern_spec = PATTERN_SPECS[normalized_pattern_name]
    target_direction = pattern_spec["target_direction"]
    trend_filter = indicators.get("trend_state") or "neutral"
    rsi_filter = indicators.get("rsi_category") or "neutral"
    normalized_visual_direction = _normalize_direction(visual_direction)

    client = _get_bq_client()
    future_candles_view_id = _get_future_candles_view_id()

    try:
        scenarios = _run_day_trade_backtest_matrix(
            client=client,
            future_candles_view_id=future_candles_view_id,
            symbol=symbol,
            normalized_pattern_name=normalized_pattern_name,
            target_direction=target_direction,
            rr_candidates=RR_CANDIDATES,
            trend_filter=trend_filter,
            rsi_filter=rsi_filter,
        )
    except Exception as e:
        return json.dumps({"error": str(e)})

    best_scenario = None
    if scenarios:
        best_scenario = sorted(
            scenarios,
            key=lambda item: (
                _to_float(item.get("expected_value_r")),
                _to_float(item.get("win_rate_value")),
                _to_float(item.get("total_setups_triggered")),
            ),
            reverse=True,
        )[0]

    history_payload = {
        "trend_filter": trend_filter,
        "rsi_filter": rsi_filter,
        "scenarios": scenarios,
        "best_scenario": best_scenario or {
            "risk_reward_ratio": RR_CANDIDATES[0],
            "win_rate": "0.00%",
            "win_rate_value": 0.0,
            "total_setups_triggered": 0,
            "wins": 0,
            "losses": 0,
            "expected_value_r": 0.0,
            "mathematical_expectation": "0.00 R",
        },
    }
    recommendation = _score_trade_recommendation(
        symbol=symbol,
        pattern_name=normalized_pattern_name,
        target_direction=target_direction,
        indicators=indicators,
        levels=levels,
        history=history_payload,
        visual_direction=normalized_visual_direction,
    )
    recommendation["historical_backtest"] = history_payload
    return json.dumps(recommendation)
