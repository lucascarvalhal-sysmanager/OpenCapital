from google.adk.agents import Agent
from google.adk.planners import BuiltInPlanner
from google.genai import types
from dotenv import load_dotenv

from .prompts import print_and_trade_agent
from .callbacks import normalize_trade_contract_response

load_dotenv()

root_agent = Agent(
    name="print_and_trade_agent",
    model="gemini-2.5-flash",
    description=print_and_trade_agent.description,
    instruction=print_and_trade_agent.instruction,
    generate_content_config = types.GenerateContentConfig(
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            maximum_remote_calls=5
        ),
        temperature = 0.5,
        top_p = 0.2,
        top_k = 15,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                initial_delay=20,
                attempts=10,
                exp_base=120,
                max_delay=2
            ),
        ),
    ),
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            thinking_budget=0
        )
    ),
    output_key="trade_response_json",
    after_model_callback=normalize_trade_contract_response,
)
