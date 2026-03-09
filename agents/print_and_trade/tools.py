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


def get_day_trade_backtest(symbol: str, pattern_name: str, risk_reward_ratio: float = 1.5) -> str:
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
    pattern_column = f"is_{normalized_pattern_name}"

    if target_direction == "up":
        query = f"""
            WITH TargetSetups AS (
                SELECT 
                    setup_ts, symbol, setup_high as entry_price, setup_low as stop_loss,
                    setup_high + ((setup_high - setup_low) * @rr_ratio) as take_profit, future_candles
                FROM `{future_candles_view_id}`
                WHERE symbol = @symbol AND {pattern_column} = TRUE
                  AND setup_ts >= DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 60 DAY)
            ),
            Evaluation AS (
                SELECT 
                    setup_ts, future_candles, entry_price, stop_loss, take_profit,
                    (SELECT AS STRUCT MIN(CASE WHEN c.high >= entry_price THEN c.ts END) as entry_ts
                     FROM UNNEST(future_candles) c) as entry_data
                FROM TargetSetups
            ),
            TradeResults AS (
                SELECT 
                    setup_ts,
                    (SELECT CASE WHEN c.low <= stop_loss THEN 'loss' WHEN c.high >= take_profit THEN 'win' END
                     FROM UNNEST(future_candles) c
                     WHERE c.ts >= entry_data.entry_ts AND (c.low <= stop_loss OR c.high >= take_profit)
                     ORDER BY c.ts ASC LIMIT 1) as result
                FROM Evaluation
                WHERE entry_data.entry_ts IS NOT NULL
            )
            SELECT COUNT(*) as total, COUNTIF(result = 'win') as wins, COUNTIF(result = 'loss') as losses FROM TradeResults
        """
    else:
        query = f"""
            WITH TargetSetups AS (
                SELECT 
                    setup_ts, symbol, setup_low as entry_price, setup_high as stop_loss,
                    setup_low - ((setup_high - setup_low) * @rr_ratio) as take_profit, future_candles
                FROM `{future_candles_view_id}`
                WHERE symbol = @symbol AND {pattern_column} = TRUE
                  AND setup_ts >= DATETIME_SUB(CURRENT_DATETIME(), INTERVAL 60 DAY)
            ),
            Evaluation AS (
                SELECT 
                    setup_ts, future_candles, entry_price, stop_loss, take_profit,
                    (SELECT AS STRUCT MIN(CASE WHEN c.low <= entry_price THEN c.ts END) as entry_ts
                     FROM UNNEST(future_candles) c) as entry_data
                FROM TargetSetups
            ),
            TradeResults AS (
                SELECT 
                    setup_ts,
                    (SELECT CASE WHEN c.high >= stop_loss THEN 'loss' WHEN c.low <= take_profit THEN 'win' END
                     FROM UNNEST(future_candles) c
                     WHERE c.ts >= entry_data.entry_ts AND (c.high >= stop_loss OR c.low <= take_profit)
                     ORDER BY c.ts ASC LIMIT 1) as result
                FROM Evaluation
                WHERE entry_data.entry_ts IS NOT NULL
            )
            SELECT COUNT(*) as total, COUNTIF(result = 'win') as wins, COUNTIF(result = 'loss') as losses FROM TradeResults
        """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("symbol", "STRING", symbol),
            bigquery.ScalarQueryParameter("rr_ratio", "FLOAT64", risk_reward_ratio),
        ]
    )
    
    try:
        rows = list(client.query(query, job_config=job_config).result())
        if not rows or rows[0].total == 0:
            return json.dumps({
                "pattern": normalized_pattern_name,
                "win_rate": "0%",
                "total_setups_triggered": 0,
                "message": f"Nenhum trade acionado para {normalized_pattern_name} nos últimos 60 dias."
            })
            
        total = rows[0].total
        wins = rows[0].wins if rows[0].wins else 0
        losses = rows[0].losses if rows[0].losses else 0
        win_rate = (wins / total) * 100 if total > 0 else 0
        
        expected_value = (win_rate/100 * risk_reward_ratio) - ((100-win_rate)/100 * 1)
        
        return json.dumps({
            "pattern": normalized_pattern_name,
            "target_direction": target_direction,
            "risk_reward_ratio": risk_reward_ratio,
            "win_rate": f"{win_rate:.2f}%",
            "total_setups_triggered": total,
            "wins": wins,
            "losses": losses,
            "mathematical_expectation": f"{expected_value:.2f} R",
        })
    except Exception as e:
         return json.dumps({"error": str(e)})
