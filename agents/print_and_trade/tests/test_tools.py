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


def test_score_trade_recommendation_prefers_pattern_direction_with_context() -> None:
    history = {
        "best_scenario": {
            "risk_reward_ratio": 1.7,
            "win_rate_value": 49.0,
            "total_setups_triggered": 120,
            "expected_value_r": 0.323,
        }
    }
    indicators = {
        "close_price": 100.0,
        "RSI_14": 34.0,
        "MACD": 1.2,
        "MACD_Signal": 0.8,
        "MACD_Histogram": 0.4,
        "EMA_20": 99.2,
        "EMA_50": 98.4,
        "EMA_20_slope_pct": 0.35,
        "EMA_50_slope_pct": 0.12,
        "bollinger_position": 0.18,
        "realized_volatility_15m_pct": 0.22,
        "return_5m_pct": 0.4,
        "return_15m_pct": 0.8,
        "trend_state": "uptrend",
        "rsi_category": "oversold",
    }
    levels = {
        "nearest_supports": [{"price": 99.85, "volume_score": 1000}],
        "nearest_resistances": [{"price": 101.5, "volume_score": 900}],
    }

    response = tools._score_trade_recommendation(
        symbol="PETR4",
        pattern_name="hammer",
        target_direction="up",
        indicators=indicators,
        levels=levels,
        history=history,
        visual_direction="up",
    )

    assert response["recommended_decision"] == "buy"
    assert response["probability"] >= 65
    assert response["best_risk_reward_ratio"] == 1.7


def test_get_trade_recommendation_aggregates_context_and_history(monkeypatch) -> None:
    monkeypatch.setattr(
        tools,
        "get_current_indicators",
        lambda symbol: json.dumps(
            {
                "symbol": symbol,
                "close_price": 100.0,
                "RSI_14": 31.0,
                "MACD": 0.8,
                "MACD_Signal": 0.4,
                "MACD_Histogram": 0.4,
                "EMA_20": 99.5,
                "EMA_50": 98.9,
                "EMA_20_slope_pct": 0.2,
                "EMA_50_slope_pct": 0.1,
                "bollinger_position": 0.22,
                "realized_volatility_15m_pct": 0.2,
                "return_5m_pct": 0.25,
                "return_15m_pct": 0.55,
                "trend_state": "uptrend",
                "rsi_category": "neutral",
            }
        ),
    )
    monkeypatch.setattr(
        tools,
        "get_key_levels",
        lambda symbol: json.dumps(
            {
                "symbol": symbol,
                "nearest_supports": [{"price": 99.9, "volume_score": 1200}],
                "nearest_resistances": [{"price": 101.0, "volume_score": 800}],
            }
        ),
    )
    monkeypatch.setattr(tools, "_get_bq_client", lambda: object())
    monkeypatch.setattr(tools, "_get_future_candles_view_id", lambda: "project.dataset.vw_pattern_future_candles")
    monkeypatch.setattr(
        tools,
        "_run_day_trade_backtest_matrix",
        lambda **kwargs: [
            {
                "risk_reward_ratio": 1.5,
                "win_rate": "54.00%",
                "win_rate_value": 54.0,
                "total_setups_triggered": 90,
                "wins": 49,
                "losses": 41,
                "expected_value_r": 0.35,
                "mathematical_expectation": "0.35 R",
            },
            {
                "risk_reward_ratio": 1.7,
                "win_rate": "50.00%",
                "win_rate_value": 50.0,
                "total_setups_triggered": 90,
                "wins": 45,
                "losses": 45,
                "expected_value_r": 0.35,
                "mathematical_expectation": "0.35 R",
            },
        ],
    )

    response = json.loads(tools.get_trade_recommendation("PETR4", "hammer", "up"))

    assert response["recommended_decision"] == "buy"
    assert response["probability"] >= 65
    assert response["historical_backtest"]["best_scenario"]["risk_reward_ratio"] in {1.5, 1.7}
    assert response["trend_filter"] == "uptrend"

