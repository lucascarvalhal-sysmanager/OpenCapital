import os
from google.adk.agents.context import Context
from google.genai import types
import logging

logger = logging.getLogger(__name__)

def save_markdown_callback(response) -> str:
    """after_model_callback do Classifier: Salva a estrutura no disco."""
    file_path = os.path.join(os.path.dirname(__file__), "news_classifier.md")
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(response)
    except Exception as e:
        logger.warning(f"Failed to save news_classifier.md: {e}")
        
    # Retornamos uma string fixa para o SequentialAgent não passar o texto completo diretamente em memória 
    # (forçando o redator a ler do arquivo).
    return "Consulte o arquivo news_classifier.md gerado pelo agente anterior para obter os detalhes classificados."

def load_markdown_callback(context: Context):
    """before_agent_callback do Redator: Lê fisicamente o arquivo e injeta no contexto."""
    file_path = os.path.join(os.path.dirname(__file__), "news_classifier.md")
    try:
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                
            # Injeta diretamente o conteúdo lido do disco no state do contexto
            context.state["classifier_file_content"] = content
            
            # Anexa como parte do prompt do usuário atual para garantir que o LLM leia a partir do arquivo
            if context.contents and context.contents[-1].role == "user":
                context.contents[-1].parts.append(
                    types.Part.from_text(f"\n\n--- LEITURA DO ARQUIVO news_classifier.md ---\n{content}\n-------------------------------------------")
                )
    except Exception as e:
        logger.warning(f"Failed to load news_classifier.md into Redator context: {e}")
