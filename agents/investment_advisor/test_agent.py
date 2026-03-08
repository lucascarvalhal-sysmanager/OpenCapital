"""
Entry point de teste de integração do agente investment_advisor.

Uso:
  uv run python -m pytest -q investment_advisor/test_agent.py -s
"""

from investment_advisor.test_agent_engine_interaction import (
    test_investment_advisor_cloud_run_how_to_invest_with_state,
)
