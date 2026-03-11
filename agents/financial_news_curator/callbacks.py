import os
import logging
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from google.genai import types

logger = logging.getLogger(__name__)

CLASSIFIER_FILE = os.path.join(os.path.dirname(__file__), "news_classifier.md")


def save_markdown_callback(callback_context: CallbackContext, llm_response: LlmResponse) -> Optional[LlmResponse]:
    """after_model_callback do Classifier: salva a classificação em disco."""
    text = ""
    if llm_response.content and llm_response.content.parts:
        text = llm_response.content.parts[0].text or ""

    try:
        with open(CLASSIFIER_FILE, "w", encoding="utf-8") as f:
            f.write(text)
        logger.info(f"news_classifier.md saved ({len(text)} chars).")
    except Exception as e:
        logger.warning(f"Failed to save news_classifier.md: {e}")

    return None  # mantém a resposta original do modelo
