from google.adk.agents import Agent
from google.adk.planners import BuiltInPlanner
from google.genai import types
from dotenv import load_dotenv

from .prompts import klarifeed_analyst as klarifeed_analyst_agent
from .tools import read_article

load_dotenv()

root_agent = Agent(
    name="klarifeed_analyst_agent",
    model="gemini-2.5-flash",
    description=klarifeed_analyst_agent.description,
    instruction=klarifeed_analyst_agent.instruction,
    tools=[read_article],
    generate_content_config=types.GenerateContentConfig(
        temperature=0.8,
        top_p=0.5,
        top_k=15,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                initial_delay=20,
                attempts=10,
                exp_base=120,
                max_delay=2,
            ),
        ),
    ),
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,
        )
    ),
)
