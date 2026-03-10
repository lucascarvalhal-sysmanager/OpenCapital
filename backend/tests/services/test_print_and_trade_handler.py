"""Tests for print-and-trade flow handler."""
from __future__ import annotations

import asyncio
from typing import Any

from app.services.agent_flows.base import FlowContext, FlowResult
from app.services.agent_flows.handlers import print_and_trade
from app.services.agent_flows.handlers.print_and_trade import run


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _make_ctx(**overrides) -> FlowContext:
    defaults = {
        "slug": "print-and-trade",
        "runtime_endpoint": "https://agent-print-and-trade.run.app",
        "user_input": "Analisar",
        "user_id": "user-1",
        "image_base64": "iVBORw0KGgoAAAANSUhEUg==",
    }
    defaults.update(overrides)
    return FlowContext(**defaults)


def test_missing_image_returns_guidance() -> None:
    ctx = _make_ctx(image_base64=None)
    result = _run(run(ctx))

    assert result.kind == "markdown"
    assert "imagem" in result.data.lower()


def test_successful_call_returns_trade_card(monkeypatch) -> None:
    """Provider returns a dict response with trade data."""
    fake_response = {
        "kind": "structured_json",
        "data": {
            "decision": "compra",
            "probability": 78,
            "thesis": "Padrao de alta identificado",
            "symbol": "PETR4",
        },
        "renderer_key": "trade_card",
    }

    async def _fake_invoke(**kwargs: Any) -> Any:
        assert kwargs["metadata"]["image_base64"]
        return {"result": fake_response}

    monkeypatch.setattr(print_and_trade._provider, "invoke", _fake_invoke)

    ctx = _make_ctx()
    result = _run(run(ctx))

    assert result.kind == "structured_json"
    assert result.renderer_key == "trade_card"
    assert result.data["decision"] == "compra"
    assert result.data["probability"] == 78


def test_adk_event_array_with_json(monkeypatch) -> None:
    """Provider returns ADK event array with JSON text from model."""
    import json

    trade_data = {"decision": "venda", "probability": 60, "thesis": "Tendencia de queda"}
    adk_events = [
        {
            "content": {
                "role": "model",
                "parts": [{"text": json.dumps(trade_data)}],
            }
        }
    ]

    async def _fake_invoke(**kwargs: Any) -> Any:
        return adk_events

    monkeypatch.setattr(print_and_trade._provider, "invoke", _fake_invoke)

    ctx = _make_ctx()
    result = _run(run(ctx))

    assert result.kind == "structured_json"
    assert result.renderer_key == "trade_card"
    assert result.data["decision"] == "venda"


def test_adk_event_array_with_markdown(monkeypatch) -> None:
    """Provider returns ADK event array with plain text."""
    adk_events = [
        {
            "content": {
                "role": "model",
                "parts": [{"text": "Nao foi possivel identificar um padrao claro."}],
            }
        }
    ]

    async def _fake_invoke(**kwargs: Any) -> Any:
        return adk_events

    monkeypatch.setattr(print_and_trade._provider, "invoke", _fake_invoke)

    ctx = _make_ctx()
    result = _run(run(ctx))

    assert result.kind == "markdown"
    assert "padrao" in result.data.lower()


def test_adk_event_array_with_new_contract(monkeypatch) -> None:
    """Provider returns ADK event array with new nested contract (signal/market/analysis/...)."""
    import json

    trade_data = {
        "signal": {
            "decision": "VENDA",
            "confidence": 85,
            "technical_score": 92,
            "confluence": "5/5",
        },
        "market": {"symbol": "BBDC4", "timeframe": "5 Minutos", "trend": "Baixa"},
        "analysis": {
            "patterns": ["Topo Duplo", "Divergencia Bearish"],
            "context": "Ativo em tendencia de baixa",
            "main_reason": "Confluencia de indicadores bearish",
        },
        "levels": {"support": [19.40, 19.20], "resistance": [19.80, 20.00]},
        "trade_setup": {
            "entry": 19.55,
            "stop_loss": 19.80,
            "targets": [
                {"label": "TP1", "price": 19.30, "probability": 69, "risk_reward": "1:1"},
                {"label": "TP2", "price": 19.10, "probability": 48, "risk_reward": "1:2"},
            ],
        },
        "risk": {
            "invalidation": "Fechamento acima de 19.80",
            "warnings": ["Volume abaixo da media"],
        },
    }
    adk_events = [
        {
            "modelVersion": "gemini-2.5-pro",
            "content": {
                "role": "model",
                "parts": [{"text": json.dumps(trade_data)}],
            },
            "usageMetadata": {
                "promptTokenCount": 5000,
                "candidatesTokenCount": 100,
                "thoughtsTokenCount": 800,
                "totalTokenCount": 5900,
            },
        }
    ]

    async def _fake_invoke(**kwargs: Any) -> Any:
        return adk_events

    monkeypatch.setattr(print_and_trade._provider, "invoke", _fake_invoke)

    ctx = _make_ctx()
    result = _run(run(ctx))

    assert result.kind == "structured_json"
    assert result.renderer_key == "trade_card"
    assert result.data["signal"]["decision"] == "VENDA"
    assert result.data["signal"]["confidence"] == 85
    assert result.data["market"]["symbol"] == "BBDC4"
    assert result.data["trade_setup"]["entry"] == 19.55


def test_extracts_usage_metadata_from_adk_events(monkeypatch) -> None:
    """Handler extracts model version and token counts from ADK events."""
    import json

    trade_data = {"decision": "compra", "probability": 75, "thesis": "Alta"}
    adk_events = [
        {
            "modelVersion": "gemini-2.5-pro",
            "content": {"role": "model", "parts": [{"text": "thinking", "thought": True}]},
            "usageMetadata": {
                "promptTokenCount": 3914,
                "candidatesTokenCount": 20,
                "thoughtsTokenCount": 1524,
                "totalTokenCount": 5458,
            },
        },
        {
            "modelVersion": "gemini-2.5-pro",
            "content": {"role": "model", "parts": [{"text": json.dumps(trade_data)}]},
            "usageMetadata": {
                "promptTokenCount": 8601,
                "candidatesTokenCount": 63,
                "thoughtsTokenCount": 631,
                "totalTokenCount": 9295,
            },
        },
    ]

    async def _fake_invoke(**kwargs: Any) -> Any:
        return adk_events

    monkeypatch.setattr(print_and_trade._provider, "invoke", _fake_invoke)

    ctx = _make_ctx()
    result = _run(run(ctx))

    assert result.extra["model"] == "gemini-2.5-pro"
    assert result.extra["tokens"]["prompt"] == 3914 + 8601
    assert result.extra["tokens"]["candidates"] == 20 + 63
    assert result.extra["tokens"]["thoughts"] == 1524 + 631
    assert result.extra["tokens"]["total"] == 5458 + 9295
