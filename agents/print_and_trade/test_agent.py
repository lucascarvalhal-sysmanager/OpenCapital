"""
Entry point de teste de integração do agente print_and_trade.

Uso:
  uv run python -m pytest -q print_and_trade/test_agent.py -s
"""

from print_and_trade.test_agent_engine_interaction import (
    test_print_and_trade_remote_hello_with_state,
)

