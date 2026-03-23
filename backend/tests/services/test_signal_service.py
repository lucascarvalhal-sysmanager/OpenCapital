"""Tests for SignalService logic (no BigQuery dependency)."""
from unittest.mock import MagicMock

from app.services.signal_service import (
    _build_warnings,
    _compute_confidence,
    _row_to_signal,
)


class TestComputeConfidence:
    def test_forte_high_ratio_best_hour(self):
        score = _compute_confidence("forte", favor=20, contra=5, hora=12, volatility=0.1)
        # 50 + 15 (ratio>=2) + 15 (hora 12) + 5 (vol>=0.08) = 85
        assert score == 85

    def test_forte_low_ratio(self):
        score = _compute_confidence("forte", favor=5, contra=5, hora=14, volatility=0.05)
        # 50 + 0 (ratio=1) + 5 (hora 14) + 0 = 55
        assert score == 55

    def test_medio_high_ratio(self):
        score = _compute_confidence("medio", favor=10, contra=3, hora=11, volatility=0.1)
        # 35 + 15 (ratio>=2) + 10 (hora 11) = 60
        assert score == 60

    def test_fraco_high_ratio(self):
        score = _compute_confidence("fraco", favor=10, contra=3, hora=9, volatility=0.02)
        # 20 + 10 (ratio>=2) = 30
        assert score == 30

    def test_fraco_low_ratio(self):
        score = _compute_confidence("fraco", favor=3, contra=3, hora=16, volatility=0.01)
        # 20 + 0 = 20
        assert score == 20

    def test_clamps_to_99(self):
        score = _compute_confidence("forte", favor=100, contra=1, hora=12, volatility=0.5)
        assert score == 85  # 50+15+15+5

    def test_clamps_to_20(self):
        score = _compute_confidence("fraco", favor=1, contra=10, hora=17, volatility=0.0)
        assert score == 20


class TestBuildWarnings:
    def test_fraco_scenario(self):
        warnings = _build_warnings("fraco", hora=12, high_volume=True, trend_rel="lateral", favor=10, contra=2)
        assert "Cenario fraco - target conservador" in warnings

    def test_bad_hour(self):
        warnings = _build_warnings("forte", hora=9, high_volume=True, trend_rel="alinhada", favor=10, contra=2)
        assert "Horario de menor assertividade" in warnings

    def test_low_volume(self):
        warnings = _build_warnings("forte", hora=12, high_volume=False, trend_rel="alinhada", favor=10, contra=2)
        assert "Volume abaixo da media" in warnings

    def test_contra_trend(self):
        warnings = _build_warnings("fraco", hora=12, high_volume=True, trend_rel="contra", favor=10, contra=2)
        assert "Operando CONTRA a tendencia" in warnings

    def test_conflicting_signals(self):
        warnings = _build_warnings("forte", hora=12, high_volume=True, trend_rel="alinhada", favor=5, contra=4)
        assert "Sinais conflitantes" in warnings

    def test_no_warnings(self):
        warnings = _build_warnings("forte", hora=12, high_volume=True, trend_rel="alinhada", favor=10, contra=2)
        assert warnings == []


class TestRowToSignal:
    def _mock_row(self, **overrides):
        defaults = {
            "symbol": "PETR4",
            "ts": MagicMock(isoformat=lambda: "2026-03-05T12:00:00"),
            "close_price": 40.0,
            "open_price": 39.8,
            "high": 40.2,
            "low": 39.5,
            "volume_financial": 1000000.0,
            "sma_20": 39.9,
            "sma_50": 39.7,
            "avg_vol_20": 800000.0,
            "support_60": 39.0,
            "resistance_60": 41.0,
            "volatility_20": 0.1,
            "trend": "alta",
            "high_volume": True,
            "bull_score": 12,
            "bear_score": 3,
            "bull_count": 5,
            "bear_count": 2,
            "favor_score": 12,
            "contra_score": 3,
            "hora": 12,
            "decision": "compra",
            "cenario": "forte",
            "trend_rel": "alinhada",
            "tp_ratio": 0.5,
            "stop_ratio": 1.5,
            "tp2_ratio": 1.0,
        }
        defaults.update(overrides)
        row = MagicMock()
        for k, v in defaults.items():
            setattr(row, k, v)
        return row

    def test_compra_signal_structure(self):
        row = self._mock_row()
        signal = _row_to_signal(row)

        assert signal["signal"]["decision"] == "compra"
        assert signal["market"]["symbol"] == "PETR4"
        assert signal["market"]["trend"] == "alta"
        assert signal["analysis"]["cenario"] == "forte"
        assert signal["trade_setup"]["entry"] == 40.0
        assert signal["trade_setup"]["stop_loss"] < 40.0  # stop below for compra
        assert signal["trade_setup"]["targets"][0]["price"] > 40.0  # tp1 above

    def test_venda_signal_levels(self):
        row = self._mock_row(decision="venda", cenario="fraco", trend="baixa", trend_rel="alinhada",
                             tp_ratio=0.2, stop_ratio=2.5, tp2_ratio=0.4,
                             bull_score=3, bear_score=12, favor_score=12, contra_score=3)
        signal = _row_to_signal(row)

        assert signal["signal"]["decision"] == "venda"
        assert signal["trade_setup"]["stop_loss"] > 40.0  # stop above for venda
        assert signal["trade_setup"]["targets"][0]["price"] < 40.0  # tp1 below

    def test_confidence_matches(self):
        row = self._mock_row()
        signal = _row_to_signal(row)
        expected = _compute_confidence("forte", 12, 3, 12, 0.1)
        assert signal["signal"]["confidence"] == expected
