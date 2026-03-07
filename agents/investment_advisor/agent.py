import os
from google.adk.agents import Agent
from google.adk.tools import AgentTool, google_search
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval
from google.adk.planners import BuiltInPlanner
from google.genai import types
from vertexai.preview import rag
from dotenv import load_dotenv

from .prompts import (
    investment_advisor as investment_advisor_prompts, 
    recommendation_agent as recommendation_agent_prompts, 
    search_agent as search_agent_prompts
)

load_dotenv()

ask_vertex_retrieval = VertexAiRagRetrieval(
    name='retrieve_rag_documentation',
    description=(
        'Use this tool to retrieve documentation and reference materials for the question from the RAG corpus,'
    ),
    rag_resources=[
        rag.RagResource(
            rag_corpus=os.environ.get("RAG_CORPUS")
        )
    ],
    similarity_top_k=20,
    vector_distance_threshold=0.6,
)

recommendation_agent = Agent(
    name="recommendation_agent",
    model="gemini-2.5-flash",
    description=recommendation_agent_prompts.description,
    instruction=recommendation_agent_prompts.instruction,
    tools=[ask_vertex_retrieval]
)

search_agent = Agent(
    name="search_agent",
    model="gemini-2.5-flash",
    description=search_agent_prompts.description,
    instruction=search_agent_prompts.instruction,
    tools=[google_search]
)

root_agent = Agent(
    name="investment_advisor",
    model="gemini-2.5-flash",
    description=investment_advisor_prompts.description,
    instruction=investment_advisor_prompts.instruction,
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,
        )
    ),
    tools=[AgentTool(search_agent), AgentTool(recommendation_agent)],
)