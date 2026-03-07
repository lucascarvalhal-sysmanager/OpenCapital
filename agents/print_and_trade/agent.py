import os
from google.adk.agents import Agent
from google.adk.planners import BuiltInPlanner
from google.genai import types
from dotenv import load_dotenv

from .prompts import print_and_trade_agent
from .tools import get_current_indicators, get_key_levels, get_pattern_winrate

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
    tools=[get_current_indicators, get_key_levels, get_pattern_winrate],
)