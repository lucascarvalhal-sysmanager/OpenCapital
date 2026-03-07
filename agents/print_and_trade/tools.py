import os
import json
import pandas as pd
import ta
from google.cloud import bigquery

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
          AND ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 5 DAY)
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
    table_id = _get_table_id()
    
    query = f"""
        WITH PriceBands AS (
            SELECT 
                ROUND(close_price, 2) as price_level,
                SUM(volume_financial) as total_volume
            FROM `{table_id}`
            WHERE symbol = @symbol
              AND ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 15 DAY)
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
            SELECT close_price FROM `{table_id}` 
            WHERE symbol = @symbol ORDER BY ts DESC LIMIT 1
        )
        SELECT 
            r.price_level,
            r.total_volume,
            CASE 
                WHEN r.price_level < c.close_price THEN 'Support'
                ELSE 'Resistance'
            END as level_type
        FROM RankedLevels r
        CROSS JOIN CurrentPrice c
        WHERE r.volume_percentile = 1
        ORDER BY ABS(r.price_level - c.close_price) ASC
        LIMIT 6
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
    
    Padrões suportados: 'hammer' (martelo), 'engulfing_bullish' (engolfo de alta), 
    'engulfing_bearish' (engolfo de baixa), 'shooting_star' (estrela cadente).
    
    Args:
        symbol: Ticker do ativo (ex: 'PETR4', 'VALE3').
        pattern_name: O nome do padrão de candlestick.
        
    Returns:
        Um JSON em string com a taxa de vitória e número de ocorrências.
    """
    client = _get_bq_client()
    table_id = _get_table_id()
    
    pattern_condition = ""
    target_direction = ""
    
    if pattern_name.lower() == 'hammer':
        pattern_condition = """
            ((close_price > open_price AND (open_price - low) > 2 * (close_price - open_price) AND (high - close_price) < 0.2 * (close_price - open_price)) OR
            (open_price > close_price AND (close_price - low) > 2 * (open_price - close_price) AND (high - open_price) < 0.2 * (open_price - close_price)))
        """
        target_direction = 'up'
    elif pattern_name.lower() == 'shooting_star':
        pattern_condition = """
            ((close_price > open_price AND (high - close_price) > 2 * (close_price - open_price) AND (open_price - low) < 0.2 * (close_price - open_price)) OR
            (open_price > close_price AND (high - open_price) > 2 * (open_price - close_price) AND (close_price - low) < 0.2 * (open_price - close_price)))
        """
        target_direction = 'down'
    elif pattern_name.lower() == 'engulfing_bullish':
        pattern_condition = """
            open_price < close_price 
            AND LAG(close_price) OVER (ORDER BY ts) < LAG(open_price) OVER (ORDER BY ts)
            AND close_price > LAG(open_price) OVER (ORDER BY ts)
            AND open_price < LAG(close_price) OVER (ORDER BY ts)
        """
        target_direction = 'up'
    elif pattern_name.lower() == 'engulfing_bearish':
        pattern_condition = """
            open_price > close_price 
            AND LAG(close_price) OVER (ORDER BY ts) > LAG(open_price) OVER (ORDER BY ts)
            AND close_price < LAG(open_price) OVER (ORDER BY ts)
            AND open_price > LAG(close_price) OVER (ORDER BY ts)
        """
        target_direction = 'down'
    else:
        return json.dumps({"error": f"Padrão '{pattern_name}' não suportado."})

    query = f"""
        WITH Candlesticks AS (
            SELECT 
                ts, open_price, high, low, close_price,
                LEAD(close_price) OVER (ORDER BY ts) as next_close
            FROM `{table_id}`
            WHERE symbol = @symbol
              AND ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 60 DAY)
        ),
        IdentifiedPatterns AS (
            SELECT 
                *,
                CASE WHEN {pattern_condition} THEN 1 ELSE 0 END as is_pattern
            FROM Candlesticks
        )
        SELECT 
            COUNT(*) as total_occurrences,
            SUM(CASE 
                WHEN '{target_direction}' = 'up' AND next_close > close_price THEN 1
                WHEN '{target_direction}' = 'down' AND next_close < close_price THEN 1
                ELSE 0 
            END) as successful_trades
        FROM IdentifiedPatterns
        WHERE is_pattern = 1
    """
    
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("symbol", "STRING", symbol),
        ]
    )
    
    try:
        rows = list(client.query(query, job_config=job_config).result())
        if not rows or rows[0].total_occurrences == 0:
            return json.dumps({
                "pattern": pattern_name,
                "win_rate": "0%",
                "total_occurrences": 0,
                "message": "Padrão não encontrado recentemente."
            })
            
        total = rows[0].total_occurrences
        success = rows[0].successful_trades if rows[0].successful_trades else 0
        win_rate = (success / total) * 100
        
        return json.dumps({
            "pattern": pattern_name,
            "win_rate": f"{win_rate:.2f}%",
            "total_occurrences": total,
            "recommendation": "strong_buy" if (target_direction == 'up' and win_rate > 60) else 
                              "strong_sell" if (target_direction == 'down' and win_rate > 60) else "neutral"
        })
    except Exception as e:
         return json.dumps({"error": str(e)})
