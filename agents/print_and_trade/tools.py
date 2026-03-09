import os
import json
import math
import pandas as pd
import ta
from google.cloud import bigquery

PATTERN_SPECS = {
    "hammer": {
        "target_direction": "up",
        "aliases": {"hammer", "martelo"},
        "condition": """
            (
                LEAST(open_price, close_price) > low
                AND (LEAST(open_price, close_price) - low) >= 2 * ABS(close_price - open_price)
                AND (high - GREATEST(open_price, close_price)) <= ABS(close_price - open_price) * 0.35
            )
        """,
    },
    "inverted_hammer": {
        "target_direction": "up",
        "aliases": {"inverted_hammer", "inverted hammer", "martelo_invertido", "martelo invertido"},
        "condition": """
            (
                high > GREATEST(open_price, close_price)
                AND (high - GREATEST(open_price, close_price)) >= 2 * ABS(close_price - open_price)
                AND (LEAST(open_price, close_price) - low) <= ABS(close_price - open_price) * 0.35
            )
        """,
    },
    "shooting_star": {
        "target_direction": "down",
        "aliases": {"shooting_star", "shooting star", "estrela_cadente", "estrela cadente"},
        "condition": """
            (
                high > GREATEST(open_price, close_price)
                AND (high - GREATEST(open_price, close_price)) >= 2 * ABS(close_price - open_price)
                AND (LEAST(open_price, close_price) - low) <= ABS(close_price - open_price) * 0.35
                AND close_price <= open_price
            )
        """,
    },
    "engulfing_bullish": {
        "target_direction": "up",
        "aliases": {"engulfing_bullish", "bullish_engulfing", "engolfo_de_alta", "engolfo de alta"},
        "condition": """
            prev_close < prev_open
            AND close_price > open_price
            AND close_price >= prev_open
            AND open_price <= prev_close
        """,
    },
    "engulfing_bearish": {
        "target_direction": "down",
        "aliases": {"engulfing_bearish", "bearish_engulfing", "engolfo_de_baixa", "engolfo de baixa"},
        "condition": """
            prev_close > prev_open
            AND close_price < open_price
            AND close_price <= prev_open
            AND open_price >= prev_close
        """,
    },
    "harami_bullish": {
        "target_direction": "up",
        "aliases": {"harami_bullish", "bullish_harami", "harami_de_alta", "harami de alta"},
        "condition": """
            prev_close < prev_open
            AND close_price > open_price
            AND open_price >= prev_close
            AND close_price <= prev_open
        """,
    },
    "harami_bearish": {
        "target_direction": "down",
        "aliases": {"harami_bearish", "bearish_harami", "harami_de_baixa", "harami de baixa"},
        "condition": """
            prev_close > prev_open
            AND close_price < open_price
            AND open_price <= prev_close
            AND close_price >= prev_open
        """,
    },
    "piercing_line": {
        "target_direction": "up",
        "aliases": {"piercing_line", "piercing line", "linha_de_perfuracao", "linha de perfuracao"},
        "condition": """
            prev_close < prev_open
            AND close_price > open_price
            AND open_price < prev_low
            AND close_price > (prev_open + prev_close) / 2
            AND close_price < prev_open
        """,
    },
    "dark_cloud_cover": {
        "target_direction": "down",
        "aliases": {"dark_cloud_cover", "dark cloud cover", "nuvem_escura", "nuvem escura"},
        "condition": """
            prev_close > prev_open
            AND close_price < open_price
            AND open_price > prev_high
            AND close_price < (prev_open + prev_close) / 2
            AND close_price > prev_open
        """,
    },
    "morning_star": {
        "target_direction": "up",
        "aliases": {"morning_star", "morning star", "estrela_da_manha", "estrela da manha"},
        "condition": """
            prev2_close < prev2_open
            AND ABS(prev_close - prev_open) <= ABS(prev2_close - prev2_open) * 0.4
            AND close_price > open_price
            AND close_price >= (prev2_open + prev2_close) / 2
            AND prev_close <= prev2_close
        """,
    },
    "evening_star": {
        "target_direction": "down",
        "aliases": {"evening_star", "evening star", "estrela_da_tarde", "estrela da tarde"},
        "condition": """
            prev2_close > prev2_open
            AND ABS(prev_close - prev_open) <= ABS(prev2_close - prev2_open) * 0.4
            AND close_price < open_price
            AND close_price <= (prev2_open + prev2_close) / 2
            AND prev_close >= prev2_close
        """,
    },
    "doji_dragonfly": {
        "target_direction": "up",
        "aliases": {"doji_dragonfly", "dragonfly_doji", "doji_dragonfly", "doji_libelula", "doji libelula"},
        "condition": """
            ABS(close_price - open_price) <= GREATEST(high - low, 0.0001) * 0.1
            AND (LEAST(open_price, close_price) - low) >= GREATEST(high - low, 0.0001) * 0.6
            AND (high - GREATEST(open_price, close_price)) <= GREATEST(high - low, 0.0001) * 0.15
        """,
    },
    "doji_gravestone": {
        "target_direction": "down",
        "aliases": {"doji_gravestone", "gravestone_doji", "doji_lapide", "doji lapide"},
        "condition": """
            ABS(close_price - open_price) <= GREATEST(high - low, 0.0001) * 0.1
            AND (high - GREATEST(open_price, close_price)) >= GREATEST(high - low, 0.0001) * 0.6
            AND (LEAST(open_price, close_price) - low) <= GREATEST(high - low, 0.0001) * 0.15
        """,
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


def _normalize_choice(value: str) -> str:
    return str(value or "").strip().lower().replace("-", "_").replace(" ", "_")


def _compute_visual_confidence(buy_score: float, sell_score: float, image_quality: str) -> float:
    directional_edge = abs(buy_score - sell_score)
    dominant_score = max(buy_score, sell_score)
    quality_penalty = {"high": 0.0, "medium": 4.0, "low": 9.0}.get(image_quality, 5.0)

    confidence = 50.0 + (directional_edge * 0.72) + max(dominant_score - 60.0, 0.0) * 0.18 - quality_penalty
    return round(_clamp(confidence, 50.0, 95.0), 2)


def score_visual_trade_setup(
    trend: str,
    pattern: str,
    location_context: str,
    last_candle_strength: str,
    sequence_bias: str,
    last_candle: str = "indecision",
    image_quality: str = "medium",
) -> str:
    """
    Faz uma leitura estruturada de price action quando o print nao traz o ativo
    ou dados suficientes para usar o contexto quantitativo.

    Args:
        trend: up, down, range ou mixed.
        pattern: nome do padrao visual identificado.
        location_context: support, resistance, breakout, breakdown, pullback,
            middle, range_high ou range_low.
        last_candle_strength: strong, medium ou weak.
        sequence_bias: higher_highs, higher_lows, lower_highs, lower_lows,
            mixed ou compressing.
        last_candle: bullish, bearish ou indecision.
        image_quality: high, medium ou low.

    Returns:
        JSON em string com score visual, confianca e recomendacao final.
    """
    normalized_pattern = _normalize_pattern_name(pattern) or _normalize_choice(pattern)
    pattern_spec = PATTERN_SPECS.get(normalized_pattern)
    pattern_bias = pattern_spec["target_direction"] if pattern_spec else "neutral"

    buy_score = 50.0
    sell_score = 50.0
    reasons = []

    trend_bias = {
        "up": (10, 0, "Tendencia visual favorece compra."),
        "down": (0, 10, "Tendencia visual favorece venda."),
        "range": (0, 0, "Mercado lateral reduz a clareza direcional."),
        "mixed": (0, 0, "Tendencia mista reduz a clareza direcional."),
    }
    location_bias = {
        "support": (12, 0, "Preco reagindo em suporte."),
        "range_low": (9, 0, "Preco perto da base do range."),
        "resistance": (0, 12, "Preco reagindo em resistencia."),
        "range_high": (0, 9, "Preco perto do topo do range."),
        "breakout": (9, 0, "Contexto de rompimento favorece continuidade de alta."),
        "breakdown": (0, 9, "Contexto de rompimento favorece continuidade de baixa."),
        "pullback": (4, 4, "Pullback exige confirmacao adicional."),
        "middle": (0, 0, "Preco no meio da estrutura reduz edge."),
    }
    candle_strength_bias = {
        "strong": (8, 8),
        "medium": (4, 4),
        "weak": (1, 1),
    }
    sequence_mapping = {
        "higher_highs": (8, 0, "Sequencia de topos ascendentes."),
        "higher_lows": (7, 0, "Sequencia de fundos ascendentes."),
        "lower_highs": (0, 7, "Sequencia de topos descendentes."),
        "lower_lows": (0, 8, "Sequencia de fundos descendentes."),
        "compressing": (0, 0, "Compressao reduz conviccao."),
        "mixed": (0, 0, "Sequencia mista reduz conviccao."),
    }
    last_candle_mapping = {
        "bullish": (6, 0, "Ultimo candle com fechamento comprador."),
        "bearish": (0, 6, "Ultimo candle com fechamento vendedor."),
        "indecision": (0, 0, "Ultimo candle de indecisao."),
    }
    image_quality_penalty = {
        "high": 0,
        "medium": 6,
        "low": 14,
    }

    normalized_trend = _normalize_choice(trend)
    normalized_location = _normalize_choice(location_context)
    normalized_strength = _normalize_choice(last_candle_strength)
    normalized_sequence = _normalize_choice(sequence_bias)
    normalized_last_candle = _normalize_choice(last_candle)
    normalized_image_quality = _normalize_choice(image_quality)

    if pattern_bias == "up":
        strength_bonus = {"strong": 15, "medium": 10, "weak": 6}.get(normalized_strength, 8)
        buy_score += strength_bonus
        reasons.append(f"Padrao {normalized_pattern} com vies comprador.")
    elif pattern_bias == "down":
        strength_bonus = {"strong": 15, "medium": 10, "weak": 6}.get(normalized_strength, 8)
        sell_score += strength_bonus
        reasons.append(f"Padrao {normalized_pattern} com vies vendedor.")
    else:
        reasons.append("Padrao visual sem vies historico claro.")

    trend_delta = trend_bias.get(normalized_trend)
    if trend_delta:
        buy_score += trend_delta[0]
        sell_score += trend_delta[1]
        reasons.append(trend_delta[2])

    location_delta = location_bias.get(normalized_location)
    if location_delta:
        buy_score += location_delta[0]
        sell_score += location_delta[1]
        reasons.append(location_delta[2])

    sequence_delta = sequence_mapping.get(normalized_sequence)
    if sequence_delta:
        buy_score += sequence_delta[0]
        sell_score += sequence_delta[1]
        reasons.append(sequence_delta[2])

    candle_delta = last_candle_mapping.get(normalized_last_candle)
    if candle_delta:
        buy_score += candle_delta[0]
        sell_score += candle_delta[1]
        reasons.append(candle_delta[2])

    # Se o contexto e o padrao apontarem para lados opostos, reduz a conviccao.
    if pattern_bias == "up" and normalized_location in {"resistance", "range_high", "breakdown"}:
        buy_score -= 8
        sell_score += 4
        reasons.append("Padrao altista em contexto adverso.")
    elif pattern_bias == "down" and normalized_location in {"support", "range_low", "breakout"}:
        sell_score -= 8
        buy_score += 4
        reasons.append("Padrao baixista em contexto adverso.")

    quality_penalty = image_quality_penalty.get(normalized_image_quality, 8)
    buy_score -= quality_penalty / 2
    sell_score -= quality_penalty / 2
    if quality_penalty:
        reasons.append("Qualidade visual reduz a confianca da leitura.")

    buy_score = _clamp(buy_score, 0, 100)
    sell_score = _clamp(sell_score, 0, 100)
    confidence = _compute_visual_confidence(buy_score, sell_score, normalized_image_quality)

    if confidence < 65:
        recommendation = "stay_out"
    else:
        recommendation = "buy" if buy_score >= sell_score else "sell"

    return json.dumps({
        "pattern": normalized_pattern,
        "pattern_bias": pattern_bias,
        "recommendation": recommendation,
        "confidence": confidence,
        "score_buy": round(buy_score, 2),
        "score_sell": round(sell_score, 2),
        "threshold": 65,
        "reason": " ".join(reasons[:4]),
    })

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
    
    result = {
        "symbol": symbol,
        "timestamp": str(last_row['ts']),
        "close_price": float(last_row['close']),
        "RSI_14": float(last_row.get('RSI_14', 0) if pd.notna(last_row.get('RSI_14')) else 0),
        "MACD": float(last_row.get('MACD', 0) if pd.notna(last_row.get('MACD')) else 0),
        "MACD_Signal": float(last_row.get('MACD_Signal', 0) if pd.notna(last_row.get('MACD_Signal')) else 0),
        "MACD_Histogram": float(last_row.get('MACD_Histogram', 0) if pd.notna(last_row.get('MACD_Histogram')) else 0),
        "EMA_20": float(last_row.get('EMA_20', 0) if pd.notna(last_row.get('EMA_20')) else 0),
        "EMA_50": float(last_row.get('EMA_50', 0) if pd.notna(last_row.get('EMA_50')) else 0),
        "Bollinger_Upper": float(last_row.get('Bollinger_Upper', 0) if pd.notna(last_row.get('Bollinger_Upper')) else 0),
        "Bollinger_Lower": float(last_row.get('Bollinger_Lower', 0) if pd.notna(last_row.get('Bollinger_Lower')) else 0),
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
    Consulta a taxa de probabilidade histórica de um padrão de candlestick dar lucro 
    no próximo candle para um determinado ativo.
    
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
