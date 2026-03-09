import importlib.util
import json
from pathlib import Path


TOOLS_PATH = Path(__file__).resolve().parent.parent / "tools.py"
SPEC = importlib.util.spec_from_file_location("print_and_trade_tools", TOOLS_PATH)
assert SPEC and SPEC.loader
tools = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tools)


def test_normalize_pattern_name_accepts_portuguese_alias() -> None:
    assert tools._normalize_pattern_name("Engolfo de Alta") == "engulfing_bullish"
    assert tools._normalize_pattern_name("estrela cadente") == "shooting_star"


def test_historical_recommendation_flips_direction_on_weak_winrate() -> None:
    recommendation = tools._historical_recommendation("up", 42.0)

    assert recommendation == "sell"


def test_statistical_confidence_rewards_sample_and_edge() -> None:
    confidence_score, confidence_label = tools._compute_statistical_confidence(400, 56.0)

    assert confidence_score > 65
    assert confidence_label == "medium"


def test_supported_patterns_include_new_candlesticks() -> None:
    assert "morning_star" in tools.PATTERN_SPECS
    assert "evening_star" in tools.PATTERN_SPECS
    assert "harami_bullish" in tools.PATTERN_SPECS
    assert "dark_cloud_cover" in tools.PATTERN_SPECS


def test_get_key_levels_uses_materialized_view(monkeypatch) -> None:
    captured = {}

    class _Row:
        price_level = 100.0
        total_volume = 12345.0
        level_type = "Support"

    class _Job:
        def result(self):
            return [_Row()]

    class _Client:
        def query(self, query, job_config=None):
            captured["query"] = query
            return _Job()

    monkeypatch.setattr(tools, "_get_bq_client", lambda: _Client())
    monkeypatch.setattr(tools, "_get_volume_profile_view_id", lambda: "pc-open-capital-dev.sbx.mv_daily_volume_profile")
    monkeypatch.setattr(tools, "_get_table_id", lambda: "pc-open-capital-dev.sbx.market_candles_1m")

    response = json.loads(tools.get_key_levels("PETR4"))

    assert "pc-open-capital-dev.sbx.mv_daily_volume_profile" in captured["query"]
    assert "LIMIT 3" in captured["query"]
    assert "SELECT * FROM Supports" in captured["query"]
    assert "SELECT * FROM Resistances" in captured["query"]
    assert response["nearest_supports"][0]["price"] == 100.0


def test_get_pattern_winrate_returns_directional_recommendation(monkeypatch) -> None:
    captured = {}

    class _Row:
        total_occurrences = 10
        successful_trades = 4

    class _Job:
        def result(self):
            return [_Row()]

    class _Client:
        def query(self, query, job_config=None):
            captured["query"] = query
            return _Job()

    monkeypatch.setattr(tools, "_get_bq_client", lambda: _Client())
    monkeypatch.setattr(tools, "_get_patterns_view_id", lambda: "pc-open-capital-dev.sbx.vw_candles_with_patterns")

    response = json.loads(tools.get_pattern_winrate("PETR4", "hammer"))

    assert "pc-open-capital-dev.sbx.vw_candles_with_patterns" in captured["query"]
    assert "is_hammer = TRUE" in captured["query"]
    assert "next_close_price IS NOT NULL" in captured["query"]
    assert response["pattern"] == "hammer"
    assert response["recommendation"] == "sell"
    assert response["confidence"] == response["statistical_confidence"]
    assert response["probability_of_success"] == "60.00%"
    assert response["confidence_score"] >= 69.9


def test_score_visual_trade_setup_recommends_buy_on_bullish_confluence() -> None:
    response = json.loads(
        tools.score_visual_trade_setup(
            trend="up",
            pattern="hammer",
            location_context="support",
            last_candle_strength="strong",
            sequence_bias="higher_lows",
            last_candle="bullish",
            image_quality="high",
        )
    )

    assert response["recommendation"] == "buy"
    assert response["confidence"] >= 65


def test_score_visual_trade_setup_stays_out_on_low_confidence() -> None:
    response = json.loads(
        tools.score_visual_trade_setup(
            trend="range",
            pattern="unknown_pattern",
            location_context="middle",
            last_candle_strength="weak",
            sequence_bias="mixed",
            last_candle="indecision",
            image_quality="low",
        )
    )

    assert response["recommendation"] == "stay_out"
    assert response["confidence"] < 65


def test_score_visual_trade_setup_recommends_sell_on_strong_bearish_structure_even_without_pattern_bias() -> None:
    response = json.loads(
        tools.score_visual_trade_setup(
            trend="down",
            pattern="unknown_pattern",
            location_context="breakdown",
            last_candle_strength="strong",
            sequence_bias="lower_lows",
            last_candle="bearish",
            image_quality="high",
        )
    )

    assert response["recommendation"] == "sell"
    assert response["confidence"] >= 65
    assert response["score_sell"] > response["score_buy"]
