"""Tests for LLM hydration service."""
from unittest.mock import MagicMock, patch

from app.services.llm_hydration_service import LLMHydrationService, _build_prompt


def _sample_signal():
    return {
        "signal": {"decision": "compra", "confidence": 75, "technical_score": 80, "confluence": "4/6"},
        "market": {"symbol": "PETR4", "timeframe": "1 Minuto", "trend": "alta"},
        "analysis": {"patterns": ["Engolfo de Alta"], "context": "", "cenario": "forte", "trend_rel": "alinhada"},
        "levels": {"support": [39.0, 38.8], "resistance": [41.0, 41.2]},
        "trade_setup": {
            "entry": 40.0, "stop_loss": 39.76,
            "targets": [{"price": 40.08, "label": "TP1"}, {"price": 40.16, "label": "TP2"}],
        },
        "risk": {"invalidation": "Fechamento abaixo de 39.0", "warnings": []},
        "metadata": {
            "rsi_14": 55.0, "macd_histogram": 0.02, "adx": 30.0, "atr_14": 0.08,
            "bb_percent_b": 0.75, "bb_bandwidth": 0.01,
            "sma_8": 39.95, "sma_20": 39.9, "sma_50": 39.7, "sma_200": 39.5,
            "obv_trend": "up", "bull_score": 12, "bear_score": 3, "indicator_confluence": 3,
        },
    }


class TestBuildPrompt:
    def test_includes_symbol_and_indicators(self):
        prompt = _build_prompt(_sample_signal())
        assert "PETR4" in prompt
        assert "RSI(14): 55.0" in prompt
        assert "ADX: 30.0" in prompt

    def test_includes_patterns(self):
        prompt = _build_prompt(_sample_signal())
        assert "Engolfo de Alta" in prompt


class TestHydrationService:
    def test_hydrate_success(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"main_reason": "Teste", "patterns": ["Hammer"], "context": "Contexto"}'}]}}]
        }

        mock_client = MagicMock()
        mock_client.post.return_value = mock_response

        settings = MagicMock()
        settings.gemini_api_key = "test-key"
        settings.gemini_model = "gemini-2.5-flash"

        service = LLMHydrationService(settings=settings)
        service._http = mock_client

        result = service.hydrate(_sample_signal())
        assert result is not None
        assert result["main_reason"] == "Teste"
        assert "Hammer" in result["patterns"]

    def test_hydrate_returns_none_on_error(self):
        mock_client = MagicMock()
        mock_client.post.side_effect = Exception("API error")

        settings = MagicMock()
        settings.gemini_api_key = "test-key"
        settings.gemini_model = "gemini-2.5-flash"

        service = LLMHydrationService(settings=settings)
        service._http = mock_client

        result = service.hydrate(_sample_signal())
        assert result is None

    def test_hydrate_returns_none_without_key(self):
        settings = MagicMock()
        settings.gemini_api_key = None

        service = LLMHydrationService(settings=settings)
        result = service.hydrate(_sample_signal())
        assert result is None
