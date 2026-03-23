"""Tests for SignalService logic (no BigQuery dependency)."""
from unittest.mock import MagicMock

from app.services.signal_service import (
    _build_warnings,
    _compute_confidence,
    _extract_patterns,
    _row_to_signal,
)


def _mock_row(**overrides):
    defaults = {
        "symbol": "PETR4",
        "ts": MagicMock(isoformat=lambda: "2026-03-23T12:00:00"),
        "close_price": 40.0, "open_price": 39.8, "high": 40.2, "low": 39.5,
        "volume_financial": 1000000.0,
        "sma_8": 39.95, "sma_20": 39.9, "sma_50": 39.7, "sma_200": 39.5,
        "avg_vol_20": 800000.0,
        "support_60": 39.0, "resistance_60": 41.0, "volatility_20": 0.1,
        "rsi_14": 55.0, "macd_line": 0.05, "macd_histogram": 0.02,
        "atr_14": 0.08, "adx": 30.0, "plus_di": 25.0, "minus_di": 15.0,
        "bb_upper": 40.1, "bb_lower": 39.7, "bb_percent_b": 0.75, "bb_bandwidth": 0.01,
        "obv_trend": "up",
        "trend": "alta", "high_volume": True,
        "bull_score": 12, "bear_score": 3, "bull_count": 5, "bear_count": 2,
        "favor_score": 12, "contra_score": 3, "indicator_confluence": 3,
        "hora": 12, "decision": "compra", "cenario": "forte", "trend_rel": "alinhada",
        "tp_ratio": 0.5, "stop_ratio": 1.5, "tp2_ratio": 1.0,
        "w_eng_bull": 3, "w_morning": 0, "w_hammer": 2, "w_doji_dr": 0, "w_har_bull": 0,
        "w_eng_bear": 0, "w_evening": 0, "w_shoot": 0, "w_doji_gr": 0, "w_har_bear": 0,
    }
    defaults.update(overrides)
    row = MagicMock()
    for k, v in defaults.items():
        setattr(row, k, v)
    return row


class TestComputeConfidence:
    def test_forte_high_ratio_best_hour_strong_adx(self):
        score = _compute_confidence(
            "forte", favor=20, contra=5, hora=12,
            rsi=55, macd_hist=0.05, adx=30, bb_pct=0.5, indicator_confluence=4,
        )
        # 50 + 15(ratio>=2) + 15(hora12) + 5(adx>25) + 8(conf*2 cap10) + 3(macd>0) = 96
        assert score >= 90

    def test_fraco_low_ratio(self):
        score = _compute_confidence(
            "fraco", favor=3, contra=3, hora=16,
            rsi=50, macd_hist=-0.01, adx=15, bb_pct=0.5, indicator_confluence=1,
        )
        # 20 + 0(ratio=1) + 2(conf*2) = 22
        assert score <= 30

    def test_rsi_penalty(self):
        normal = _compute_confidence("forte", 10, 3, 12, 55, 0.05, 30, 0.5, 3)
        overbought = _compute_confidence("forte", 10, 3, 12, 75, 0.05, 30, 0.5, 3)
        assert overbought < normal

    def test_clamps_range(self):
        low = _compute_confidence("fraco", 1, 10, 17, 80, -0.1, 10, 0.1, 0)
        high = _compute_confidence("forte", 100, 1, 12, 55, 0.5, 40, 0.5, 4)
        assert low >= 20
        assert high <= 99


class TestBuildWarnings:
    def test_rsi_overbought_warning(self):
        warnings = _build_warnings("forte", 12, True, "alinhada", 10, 2, 75, 30)
        assert any("sobrecompra" in w for w in warnings)

    def test_rsi_oversold_warning(self):
        warnings = _build_warnings("forte", 12, True, "alinhada", 10, 2, 25, 30)
        assert any("sobrevenda" in w for w in warnings)

    def test_adx_weak_warning(self):
        warnings = _build_warnings("forte", 12, True, "alinhada", 10, 2, 50, 15)
        assert any("ADX" in w for w in warnings)

    def test_no_warnings_clean_signal(self):
        warnings = _build_warnings("forte", 12, True, "alinhada", 10, 2, 55, 30)
        assert warnings == []


class TestExtractPatterns:
    def test_detects_engulfing_bull_and_hammer(self):
        row = _mock_row(w_eng_bull=3, w_hammer=2)
        patterns = _extract_patterns(row)
        assert "Engolfo de Alta" in patterns
        assert "Martelo" in patterns

    def test_empty_when_no_patterns(self):
        row = _mock_row(w_eng_bull=0, w_morning=0, w_hammer=0, w_doji_dr=0, w_har_bull=0,
                        w_eng_bear=0, w_evening=0, w_shoot=0, w_doji_gr=0, w_har_bear=0)
        assert _extract_patterns(row) == []


class TestRowToSignal:
    def test_compra_signal_with_indicators(self):
        row = _mock_row()
        signal = _row_to_signal(row)

        assert signal["signal"]["decision"] == "compra"
        assert signal["market"]["symbol"] == "PETR4"
        assert signal["metadata"]["rsi_14"] == 55.0
        assert signal["metadata"]["adx"] == 30.0
        assert signal["metadata"]["macd_histogram"] == 0.02
        assert signal["metadata"]["atr_14"] == 0.08
        assert signal["metadata"]["sma_200"] == 39.5
        assert signal["metadata"]["obv_trend"] == "up"
        assert signal["metadata"]["indicator_confluence"] == 3
        assert "RSI" in signal["analysis"]["context"]
        assert "MACD" in signal["analysis"]["context"]

    def test_patterns_populated(self):
        row = _mock_row(w_eng_bull=3, w_hammer=2)
        signal = _row_to_signal(row)
        assert len(signal["analysis"]["patterns"]) == 2
        assert "Engolfo de Alta" in signal["analysis"]["patterns"]

    def test_atr_based_stop(self):
        row = _mock_row(atr_14=0.08, decision="compra", close_price=40.0)
        signal = _row_to_signal(row)
        # ATR dist = 0.08 * 2 = 0.16, stop = 40 - 1.5*0.16 = 39.76
        assert signal["trade_setup"]["stop_loss"] < 40.0
        assert signal["trade_setup"]["targets"][0]["price"] > 40.0

    def test_venda_signal(self):
        row = _mock_row(decision="venda", cenario="fraco", trend="baixa",
                        trend_rel="alinhada", bull_score=3, bear_score=12,
                        favor_score=12, contra_score=3,
                        tp_ratio=0.2, stop_ratio=2.5, tp2_ratio=0.4)
        signal = _row_to_signal(row)
        assert signal["signal"]["decision"] == "venda"
        assert signal["trade_setup"]["stop_loss"] > 40.0
        assert signal["trade_setup"]["targets"][0]["price"] < 40.0

    def test_main_reason_is_none_by_default(self):
        row = _mock_row()
        signal = _row_to_signal(row)
        assert signal["analysis"]["main_reason"] is None
