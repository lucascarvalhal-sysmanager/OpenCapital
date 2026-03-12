"""
Entry point de teste de integração do agente klarifeed_analyst.

Uso:
  uv run python -m pytest -q klarifeed_analyst/test_agent.py -s
"""

from klarifeed_analyst.test_agent_engine_interaction import (
    test_klarifeed_analyst_cloud_run_discuss_news_with_state,
)
