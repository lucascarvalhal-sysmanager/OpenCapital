"""Service for generating trade signals from BigQuery candlestick data.

Runs the signal engine query against market_candles_1m, classifies each signal
into a scenario (forte/medio/fraco), and applies dynamic R:R targets/stops.
Results are cached in Firestore for fast reads.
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

_SIGNAL_QUERY = """
WITH candles AS (
  SELECT m.*,
    LAG(open_price,1) OVER w as prev_open, LAG(close_price,1) OVER w as prev_close,
    LAG(open_price,2) OVER w as prev2_open, LAG(close_price,2) OVER w as prev2_close,
    AVG(close_price) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) as sma_20,
    AVG(close_price) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 49 PRECEDING AND CURRENT ROW) as sma_50,
    AVG(volume_financial) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) as avg_vol_20,
    MIN(low) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 59 PRECEDING AND CURRENT ROW) as support_60,
    MAX(high) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 59 PRECEDING AND CURRENT ROW) as resistance_60,
    STDDEV_POP(close_price) OVER (PARTITION BY symbol ORDER BY ts ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) as volatility_20
  FROM `{project}.{dataset}.{table}` m
  WHERE m.ts > DATETIME_SUB(DATETIME(CURRENT_TIMESTAMP(), 'America/Sao_Paulo'), INTERVAL 3 HOUR)
    AND m.symbol != 'OIBR3'
  WINDOW w AS (PARTITION BY symbol ORDER BY ts)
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
    CASE WHEN prev_close > prev_open AND close_price < open_price AND open_price <= prev_close AND close_price >= prev_open THEN 1 ELSE 0 END as w_har_bear,
    CASE WHEN close_price > sma_20 AND sma_20 > sma_50 THEN 'alta' WHEN close_price < sma_20 AND sma_20 < sma_50 THEN 'baixa' ELSE 'lateral' END as trend,
    CASE WHEN volume_financial > avg_vol_20*1.2 THEN TRUE ELSE FALSE END as high_volume
  FROM candles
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
    FIRST_VALUE(sma_20) OVER w as sma_20,
    FIRST_VALUE(sma_50) OVER w as sma_50,
    FIRST_VALUE(avg_vol_20) OVER w as avg_vol_20,
    FIRST_VALUE(support_60) OVER w as support_60,
    FIRST_VALUE(resistance_60) OVER w as resistance_60,
    FIRST_VALUE(volatility_20) OVER w as volatility_20,
    FIRST_VALUE(trend) OVER w as trend,
    FIRST_VALUE(high_volume) OVER w as high_volume,
    FIRST_VALUE(bull_score) OVER w as bull_score,
    FIRST_VALUE(bear_score) OVER w as bear_score,
    FIRST_VALUE(bull_count) OVER w as bull_count,
    FIRST_VALUE(bear_count) OVER w as bear_count
  FROM with_rolling
  WHERE bull_score + bear_score > 0
  WINDOW w AS (PARTITION BY symbol ORDER BY ts DESC)
),
with_decision AS (
  SELECT *,
    EXTRACT(HOUR FROM ts) as hora,
    CASE
      WHEN bull_score > bear_score THEN 'compra'
      WHEN bear_score > bull_score THEN 'venda'
      WHEN trend = 'alta' THEN 'compra'
      WHEN trend = 'baixa' THEN 'venda'
      WHEN bull_count > bear_count THEN 'compra'
      WHEN bear_count > bull_count THEN 'venda'
      WHEN close_price > sma_20 THEN 'compra'
      ELSE 'venda'
    END as decision,
    GREATEST(bull_score, bear_score) as favor_score,
    LEAST(bull_score, bear_score) as contra_score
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
           AND EXTRACT(HOUR FROM ts) NOT IN (9,16,17) THEN 'forte'
      WHEN ((decision='compra' AND trend='alta') OR (decision='venda' AND trend='baixa'))
           AND EXTRACT(HOUR FROM ts) IN (9,16,17) THEN 'medio'
      WHEN trend = 'lateral' AND volatility_20 >= 0.08 THEN 'medio'
      ELSE 'fraco'
    END as cenario
  FROM with_decision
)
SELECT
  symbol, ts, decision, cenario, trend_rel, trend, close_price, high_volume,
  sma_20, sma_50, support_60, resistance_60, volatility_20, avg_vol_20,
  bull_score, bear_score, bull_count, bear_count, favor_score, contra_score, hora,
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


def _compute_confidence(cenario: str, favor: int, contra: int, hora: int, volatility: float) -> int:
    ratio = favor / max(contra, 1)
    if cenario == "forte":
        score = 50
        score += 15 if ratio >= 2 else (10 if ratio >= 1.5 else 0)
        score += {12: 15, 10: 10, 11: 10, 14: 5, 15: 5, 13: 3}.get(hora, 0)
        score += 5 if volatility >= 0.08 else 0
    elif cenario == "medio":
        score = 35
        score += 15 if ratio >= 2 else (10 if ratio >= 1.5 else 0)
        score += {12: 15, 10: 10, 11: 10, 14: 5, 15: 5, 13: 3}.get(hora, 0)
    else:
        score = 20
        score += 10 if ratio >= 2 else (5 if ratio >= 1.5 else 0)
    return max(20, min(99, score))


def _build_warnings(cenario: str, hora: int, high_volume: bool, trend_rel: str, favor: int, contra: int) -> list[str]:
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
    return warnings


def _row_to_signal(row: bigquery.Row) -> dict[str, Any]:
    price = float(row.close_price)
    tp_r = float(row.tp_ratio)
    stop_r = float(row.stop_ratio)
    tp2_r = float(row.tp2_ratio)
    support = float(row.support_60)
    resistance = float(row.resistance_60)
    vol = float(row.volatility_20)
    decision = row.decision
    favor = int(row.favor_score)
    contra = int(row.contra_score)

    if decision == "compra":
        dist = abs(price - (support - vol))
        stop_loss = round(price - stop_r * dist, 2)
        target_1 = round(price + tp_r * dist, 2)
        target_2 = round(price + tp2_r * dist, 2)
    else:
        dist = abs((resistance + vol) - price)
        stop_loss = round(price + stop_r * dist, 2)
        target_1 = round(price - tp_r * dist, 2)
        target_2 = round(price - tp2_r * dist, 2)

    confidence = _compute_confidence(row.cenario, favor, contra, int(row.hora), vol)
    bull_count = int(row.bull_count)
    bear_count = int(row.bear_count)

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
            "patterns": [],
            "context": (
                f"Ativo em tendencia de {row.trend}"
                f"{' com volume acima da media' if row.high_volume else ' com volume normal'}."
                f" Preco {'acima' if price > float(row.sma_20) else 'abaixo'} da SMA20"
                f" e {'acima' if price > float(row.sma_50) else 'abaixo'} da SMA50."
                + (" Forte confluencia." if favor >= contra * 2 else "")
            ),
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
                row.cenario, int(row.hora), bool(row.high_volume),
                row.trend_rel, favor, contra,
            ),
        },
        "metadata": {
            "created_at": row.ts.isoformat() if row.ts else None,
            "bull_score": int(row.bull_score),
            "bear_score": int(row.bear_score),
            "sma_20": round(float(row.sma_20), 4),
            "sma_50": round(float(row.sma_50), 4),
            "volatility": round(vol, 4),
        },
    }


class SignalService:
    def __init__(self, settings: Settings | None = None, db_client=None) -> None:
        self._settings = settings or get_settings()
        self._client: bigquery.Client | None = None
        self._db = db_client
        self._cache: dict[str, dict[str, Any]] = {}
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
        for row in result:
            signal = _row_to_signal(row)
            signals[row.symbol] = signal

        self._cache = signals
        self._last_refresh = datetime.now(UTC)

        # Persist latest snapshot to Firestore
        self._persist_signals(signals)

        logger.info("signal_refresh_completed", symbols=list(signals.keys()), count=len(signals))
        return {
            "refreshed_at": self._last_refresh.isoformat(),
            "symbols": list(signals.keys()),
            "count": len(signals),
        }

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

        # Fallback: read from Firestore (e.g. after Cloud Run cold start)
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
        """Validate previous day's signals against actual price movement.

        Checks if each recommendation hit TP1, TP2, stop loss, or expired
        within the 60-minute window after the signal was generated.

        Args:
            date: Date to validate in YYYY-MM-DD format. Defaults to yesterday.
        """
        logger.info("signal_validation_started", date=date)
        project = self._settings.bigquery_project_id
        dataset = self._settings.bigquery_dataset
        table = self._settings.bigquery_candles_table

        query = _VALIDATION_QUERY.format(
            project=project, dataset=dataset, table=table,
        )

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
        return {
            "date": date or "yesterday",
            "summary": summary,
            "validations": validations,
        }


_instance: SignalService | None = None


def get_signal_service() -> SignalService:
    global _instance
    if _instance is None:
        _instance = SignalService()
    return _instance
