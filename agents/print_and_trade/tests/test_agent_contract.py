import json

from google.adk.models.llm_response import LlmResponse
from google.genai import types

from print_and_trade.callbacks import _coerce_trade_contract, normalize_trade_contract_response as _normalize_trade_contract_response


class _FakeContext:
    def __init__(self) -> None:
        self.state = {}


def test_coerce_trade_contract_from_valid_json() -> None:
    contract = _coerce_trade_contract(
        '{"decision":"venda","probability":72,"symbol":"win$24","identified_patterns":["morning star","hammer"],"thesis":"Rompimento de suporte com pressão vendedora."}'
    )

    assert contract.decision == "venda"
    assert contract.probability == 72
    assert contract.symbol == "WIN24"
    assert contract.identified_patterns == ["estrela da manhã", "martelo"]
    assert contract.thesis == "Rompimento de suporte com pressão vendedora."


def test_coerce_trade_contract_from_labeled_text() -> None:
    contract = _coerce_trade_contract(
        "Decisão: VENDA\nProbabilidade: 68%\nAtivo: PETR4\nPadrões identificados: morning star, hammer\nPor que: Tendencia de baixa com candle de continuidade."
    )

    assert contract.decision == "venda"
    assert contract.probability == 68
    assert contract.symbol == "PETR4"
    assert contract.identified_patterns == ["estrela da manhã", "martelo"]
    assert "Tendencia de baixa" in contract.thesis


def test_after_model_callback_normalizes_response_and_updates_state() -> None:
    context = _FakeContext()
    response = LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    text='{"decision":"compra","probability":"71%","symbol":"petr4","identified_patterns":["hammer"],"thesis":"Martelo em suporte com confirmação."}'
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
        "symbol": "PETR4",
        "identified_patterns": ["martelo"],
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
                    text='{"decision":"venda","probability":64,"symbol":"VALE3","identified_patterns":["shooting_star"],"thesis":"Resistência segurando o preço."}'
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
    assert contract.symbol == ""
    assert contract.identified_patterns == []
    assert "Perda de suporte com continuidade vendedora." in contract.thesis
    assert "reasoning" not in contract.thesis.lower()


def test_thesis_removes_tool_mentions_without_truncating_message() -> None:
    contract = _coerce_trade_contract(
        '{"decision":"compra","probability":67,"thesis":"Martelo em suporte com reação compradora. '
        'get_pattern_winrate confirmou vantagem estatística e get_key_levels mostrou defesa de preço. '
        'A estrutura segue favorável para continuação."}'
    )

    assert contract.decision == "compra"
    assert contract.symbol == ""
    assert contract.identified_patterns == []
    assert "get_pattern_winrate" not in contract.thesis
    assert "get_key_levels" not in contract.thesis
    assert "Martelo em suporte com reação compradora." in contract.thesis
    assert "A estrutura segue favorável para continuação." in contract.thesis


def test_coerce_trade_contract_translates_patterns_from_free_text() -> None:
    contract = _coerce_trade_contract(
        '{"decision":"compra","probability":66,"symbol":"mini-indice","identified_patterns":"morning star e hammer","thesis":"Confluência compradora."}'
    )

    assert contract.symbol == "MINI-INDICE"
    assert contract.identified_patterns == ["martelo", "estrela da manhã"]
