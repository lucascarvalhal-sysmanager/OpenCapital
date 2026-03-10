import json

from print_and_trade.callbacks import FullTradeAnalysisContract

def test_print_and_trade_contract_handoff() -> None:
    contract = FullTradeAnalysisContract()
    contract.signal.decision = "COMPRA"
    contract.signal.confidence = 71
    contract.market.symbol = "PETR4"
    contract.analysis.patterns = ["martelo"]
    contract.analysis.main_reason = "Martelo em suporte com confirmacao."
    
    expected = contract.model_dump()

    print("\nPRINT_AND_TRADE_CONTRACT")
    print(json.dumps(expected, ensure_ascii=False, indent=2))

    assert expected["signal"]["decision"] == "COMPRA"
    assert expected["signal"]["confidence"] == 71
    assert expected["market"]["symbol"] == "PETR4"
    assert expected["analysis"]["patterns"] == ["martelo"]
