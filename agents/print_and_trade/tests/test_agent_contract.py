import json

from google.adk.models.llm_response import LlmResponse
from google.genai import types

from print_and_trade.callbacks import _coerce_trade_contract, normalize_trade_contract_response as _normalize_trade_contract_response


class _FakeContext:
    def __init__(self) -> None:
        self.state = {}


def test_coerce_trade_contract_from_valid_json() -> None:
    contract = _coerce_trade_contract('{"decision":"venda","probability":72,"thesis":"Rompimento de suporte com pressão vendedora."}')

    assert contract.decision == "venda"
    assert contract.probability == 72
    assert contract.thesis == "Rompimento de suporte com pressão vendedora."


def test_coerce_trade_contract_from_labeled_text() -> None:
    contract = _coerce_trade_contract(
        "Decisão: VENDA\nProbabilidade: 68%\nPor que: Tendencia de baixa com candle de continuidade."
    )

    assert contract.decision == "venda"
    assert contract.probability == 68
    assert "Tendencia de baixa" in contract.thesis


def test_after_model_callback_normalizes_response_and_updates_state() -> None:
    context = _FakeContext()
    response = LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    text='{"decision":"compra","probability":"71%","thesis":"Martelo em suporte com confirmação."}'
                )
            ],
        ),
        turnComplete=True,
    )

    normalized = _normalize_trade_contract_response(context, response)

    assert normalized is not None
    output_text = normalized.content.parts[0].text
    payload = json.loads(output_text)
    assert payload == {
        "decision": "compra",
        "probability": 71,
        "thesis": "Martelo em suporte com confirmação.",
    }
    assert context.state["trade_response"] == payload
    assert json.loads(context.state["trade_response_json"]) == payload


def test_after_model_callback_preserves_usage_metadata() -> None:
    context = _FakeContext()
    usage_metadata = types.GenerateContentResponseUsageMetadata(
        promptTokenCount=111,
        candidatesTokenCount=222,
        thoughtsTokenCount=33,
        totalTokenCount=366,
    )
    response = LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    text='{"decision":"venda","probability":64,"thesis":"Resistência segurando o preço."}'
                )
            ],
        ),
        usageMetadata=usage_metadata,
        turnComplete=True,
    )

    normalized = _normalize_trade_contract_response(context, response)

    assert normalized is not None
    assert normalized.usage_metadata is not None
    assert normalized.usage_metadata.prompt_token_count == 111
    assert normalized.usage_metadata.candidates_token_count == 222
    assert normalized.usage_metadata.thoughts_token_count == 33
    assert normalized.usage_metadata.total_token_count == 366


def test_coerce_trade_contract_does_not_use_reasoning_as_thesis() -> None:
    contract = _coerce_trade_contract(
        "I will think step by step in English. The trend is bearish and momentum is weak. "
        "Por que: Perda de suporte com continuidade vendedora. Additional hidden reasoning should not appear."
    )

    assert contract.decision == "ficar_de_fora"
    assert "Perda de suporte com continuidade vendedora." in contract.thesis
    assert "reasoning" not in contract.thesis.lower()


def test_thesis_removes_tool_mentions_without_truncating_message() -> None:
    contract = _coerce_trade_contract(
        '{"decision":"compra","probability":67,"thesis":"Martelo em suporte com reação compradora. '
        'get_pattern_winrate confirmou vantagem estatística e get_key_levels mostrou defesa de preço. '
        'A estrutura segue favorável para continuação."}'
    )

    assert contract.decision == "compra"
    assert "get_pattern_winrate" not in contract.thesis
    assert "get_key_levels" not in contract.thesis
    assert "Martelo em suporte com reação compradora." in contract.thesis
    assert "A estrutura segue favorável para continuação." in contract.thesis
