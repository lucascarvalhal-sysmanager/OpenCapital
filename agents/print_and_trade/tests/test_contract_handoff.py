import json

from print_and_trade.callbacks import TradeAnalysisContract


EXPECTED_CONTRACT = TradeAnalysisContract(
    decision="compra",
    probability=71,
    symbol="PETR4",
    identified_patterns=["martelo"],
    thesis="Martelo em suporte com confirmacao.",
).model_dump()


def test_print_and_trade_contract_handoff() -> None:
    print("\nPRINT_AND_TRADE_CONTRACT")
    print(json.dumps(EXPECTED_CONTRACT, ensure_ascii=False, indent=2))

    assert EXPECTED_CONTRACT == {
        "decision": "compra",
        "probability": 71,
        "symbol": "PETR4",
        "identified_patterns": ["martelo"],
        "thesis": "Martelo em suporte com confirmacao.",
    }
