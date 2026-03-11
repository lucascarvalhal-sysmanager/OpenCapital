import os
from google.adk.agents import Agent, SequentialAgent
from google.adk.planners import BuiltInPlanner
from google.genai import types
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import List

from .prompts import classifier_prompts, redator_prompts
from .callbacks import save_markdown_callback, load_markdown_callback

load_dotenv()

# Classifier Agent
classifier_agent = Agent(
    name="classifier_agent",
    model="gemini-2.5-flash",
    description=classifier_prompts.description,
    instruction=classifier_prompts.instruction,
    generate_content_config=types.GenerateContentConfig(
        temperature=0.2,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                initial_delay=20,
                attempts=5,
                max_delay=60
            )
        )
    ),
    after_model_callback=save_markdown_callback
)

class CuratedNewsSchema(BaseModel):
    title: str
    theme: str
    content: str
    references: List[str]
    published_at: str

class CuratedNewsListSchema(BaseModel):
    articles: List[CuratedNewsSchema]

# Redator Agent
redator_agent = Agent(
    name="redator_agent",
    model="gemini-2.5-pro",
    description=redator_prompts.description,
    instruction=redator_prompts.instruction,
    generate_content_config=types.GenerateContentConfig(
        temperature=0.7,
        top_p=0.9,
        top_k=40,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                initial_delay=20,
                attempts=5,
                max_delay=60
            )
        )
    ),
    output_schema=CuratedNewsListSchema,
    before_agent_callback=load_markdown_callback,
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,
        )
    ),
)

# Workflow Sequencial
klarifeed_workflow = SequentialAgent(
    name="klarifeed_workflow",
    sub_agents=[classifier_agent, redator_agent]
)
