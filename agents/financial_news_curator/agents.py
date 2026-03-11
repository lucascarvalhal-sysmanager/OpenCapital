import os
from google.adk.agents import Agent
from google.genai import types
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import List

from prompts import classifier_prompts, redator_prompts
from callbacks import save_markdown_callback, CLASSIFIER_FILE

load_dotenv()

# --- Schemas ---
# Usado pelo workflow para montar o payload do Firestore após leitura do arquivo .md.

class CuratedNewsSchema(BaseModel):
    title: str
    theme: str
    content: str
    references: List[str]
    published_at: str

# --- Classifier Agent ---
# Recebe todas as notícias brutas, agrupa por assunto e salva news_classifier.md via callback.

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

# --- Redator Agent ---
# Recebe UMA seção (um tópico) do news_classifier.md e retorna UM artigo curado.

redator_agent = Agent(
    name="redator_agent",
    model="gemini-2.5-pro",
    description=redator_prompts.description,
    instruction=redator_prompts.instruction,
    generate_content_config=types.GenerateContentConfig(
        temperature=0.7,
        top_p=0.9,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                initial_delay=20,
                attempts=5,
                max_delay=60
            )
        )
    ),
)

