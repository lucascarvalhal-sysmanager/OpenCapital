from google.adk.agents import Agent
from google.adk.planners import BuiltInPlanner
from google.genai import types
from dotenv import load_dotenv

from .prompts import print_and_trade_agent
from .tools import get_current_indicators, get_key_levels, get_pattern_winrate, score_visual_trade_setup
from .callbacks import normalize_trade_contract_response

load_dotenv()

root_agent = Agent(
    name="print_and_trade_agent",
    model="gemini-2.5-pro",
    description=print_and_trade_agent.description,
    instruction=print_and_trade_agent.instruction,
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,
        )
    ),
    output_key="trade_response_json",
    after_model_callback=normalize_trade_contract_response,
    tools=[get_current_indicators, get_key_levels, get_pattern_winrate, score_visual_trade_setup],
)
