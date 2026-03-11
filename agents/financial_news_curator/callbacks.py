import os
import logging
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from google.genai import types

logger = logging.getLogger(__name__)

CLASSIFIER_FILE = os.path.join(os.path.dirname(__file__), "news_classifier.md")


def save_markdown_callback(callback_context: CallbackContext, llm_response: LlmResponse) -> Optional[LlmResponse]:
    """after_model_callback do Classifier: salva a classificação em disco e retorna mensagem curta."""
    text = ""
    if llm_response.content and llm_response.content.parts:
        text = llm_response.content.parts[0].text or ""

    try:
        with open(CLASSIFIER_FILE, "w", encoding="utf-8") as f:
            f.write(text)
        logger.info(f"news_classifier.md saved ({len(text)} chars).")
    except Exception as e:
        logger.warning(f"Failed to save news_classifier.md: {e}")

    # Retorna mensagem curta para não carregar o texto completo na memória da sessão,
    # forçando o redator a ler do arquivo em disco.
    short_content = types.Content(
        role="model",
        parts=[types.Part.from_text(text="Classificação concluída. Consulte o arquivo news_classifier.md para os detalhes.")]
    )
    return LlmResponse(content=short_content)


def load_markdown_callback(callback_context: CallbackContext) -> Optional[types.Content]:
    """before_agent_callback do Redator: lê news_classifier.md e injeta no contexto do usuário."""
    try:
        if os.path.exists(CLASSIFIER_FILE):
            with open(CLASSIFIER_FILE, "r", encoding="utf-8") as f:
                content = f.read()

            callback_context.state["classifier_file_content"] = content

            # Injeta o conteúdo do arquivo diretamente nas parts da mensagem atual do usuário
            user_content = callback_context.user_content
            if user_content and user_content.parts is not None:
                user_content.parts.append(
                    types.Part.from_text(
                        text=f"\n\n--- LEITURA DO ARQUIVO news_classifier.md ---\n{content}\n-------------------------------------------"
                    )
                )
            logger.info(f"news_classifier.md injected into Redator context ({len(content)} chars).")
    except Exception as e:
        logger.warning(f"Failed to load news_classifier.md into Redator context: {e}")

    return None  # None = prosseguir com execução normal do agente
