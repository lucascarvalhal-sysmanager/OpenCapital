import json
from print_and_trade.callbacks import (
    _coerce_trade_contract,
    FullTradeAnalysisContract
)

def test_coerce_trade_contract_from_valid_json() -> None:
    contract = _coerce_trade_contract(
        '{"signal":{"decision":"VENDA","confidence":72,"technical_score":60,"confluence":"2/5"},"market":{"symbol":"WIN$24","timeframe":"5m","trend":"baixa"},"analysis":{"patterns":["morning star","hammer"],"context":"ctx","main_reason":"Rompimento de suporte com pressão vendedora."},"levels":{"support":[],"resistance":[]},"trade_setup":{"entry":100,"stop_loss":110,"targets":[]},"risk":{"invalidation":"","warnings":[]}}'
    )

    assert contract.signal.decision == "VENDA"
    assert contract.signal.confidence == 72
    assert contract.market.symbol == "WIN$24"
    assert "martelo" in contract.analysis.patterns


def test_coerce_trade_contract_defaults_on_error() -> None:
    contract = _coerce_trade_contract("invalid json without correct brackets")
    assert contract.signal.decision == "COMPRA"
    assert contract.signal.confidence == 50
    assert contract.analysis.patterns == []
