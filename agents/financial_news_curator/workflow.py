import asyncio
import logging
import json
import os
import re
from datetime import datetime, timezone
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from agents import classifier_agent, redator_agent, CuratedNewsSchema
from callbacks import CLASSIFIER_FILE

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()


def initialize_firebase():
    if not firebase_admin._apps:
        sa_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH")
        cred = credentials.Certificate(sa_path) if sa_path else credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred)


def parse_classifier_sections(markdown: str) -> list[str]:
    """Divide o news_classifier.md em seções individuais por tópico (## header)."""
    sections = re.split(r'(?=^## )', markdown, flags=re.MULTILINE)
    return [s.strip() for s in sections if s.strip() and s.strip().startswith("##")]


async def run_agent(runner: InMemoryRunner, prompt: str) -> str | None:
    """Executa um agente via runner e retorna o texto da resposta final."""
    session = await runner.session_service.create_session(
        app_name=runner.app_name, user_id="system"
    )
    final_text = None
    async for event in runner.run_async(
        user_id="system",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = event.content.parts[0].text
    return final_text


async def run_workflow():
    initialize_firebase()

    try:
        db = firestore.client()
    except Exception as e:
        logger.error(f"Could not initialize firestore client: {e}")
        return

    # 1. Busca notícias brutas não processadas
    docs = db.collection("news_collection").where("status", "==", "raw").where("processed", "==", False).get()

    if not docs:
        logger.info("No new raw news to process.")
        return

    raw_news_data = []
    for doc in docs:
        data = doc.to_dict()
        raw_news_data.append({
            "id": doc.id,
            "title": data.get("title"),
            "content": data.get("content"),
            "link": data.get("link")
        })

    logger.info(f"Found {len(raw_news_data)} raw news items to process.")

    # 2. Classifier: agrupa notícias por assunto e salva news_classifier.md via callback
    classifier_runner = InMemoryRunner(agent=classifier_agent, app_name="klarifeed_classifier")
    classifier_prompt = f"Classifique as seguintes notícias e agrupe por assunto:\n{json.dumps(raw_news_data, ensure_ascii=False)}"

    try:
        await run_agent(classifier_runner, classifier_prompt)
        logger.info("Classifier completed.")
    except Exception as e:
        logger.error(f"Classifier failed: {e}")
        return

    # 3. Parseia news_classifier.md em seções individuais
    try:
        with open(CLASSIFIER_FILE, "r", encoding="utf-8") as f:
            classifier_content = f.read()
        sections = parse_classifier_sections(classifier_content)
    except Exception as e:
        logger.error(f"Failed to read news_classifier.md: {e}")
        return

    if not sections:
        logger.warning("No sections found in news_classifier.md.")
        return

    logger.info(f"Found {len(sections)} topics to write articles for.")

    # 4. Redator: um artigo por tópico
    redator_runner = InMemoryRunner(agent=redator_agent, app_name="klarifeed_redator")
    articles = []

    for i, section in enumerate(sections):
        logger.info(f"Writing article {i + 1}/{len(sections)}...")
        try:
            response_text = await run_agent(redator_runner, section)
            if not response_text:
                logger.warning(f"Redator returned empty response for section {i + 1}, skipping.")
                continue
            article = json.loads(response_text)
            articles.append(article)
        except Exception as e:
            logger.warning(f"Failed to write article for section {i + 1}: {e}. Skipping.")
            continue

    if not articles:
        logger.warning("No articles were generated.")
        return

    # 5. Persistência atômica: salva artigos curados e marca notícias brutas como processadas
    now = datetime.now(timezone.utc)
    batch = db.batch()

    for doc in docs:
        batch.update(doc.reference, {"processed": True})

    for i, article in enumerate(articles):
        article["type"] = "curated_article"
        article["status"] = "published"
        article["createdAt"] = now

        doc_id = f"curadoria_{now.strftime('%Y%m%d_%H%M%S')}_{i}"
        new_doc_ref = db.collection("news_collection").document(doc_id)
        batch.set(new_doc_ref, article)

    batch.commit()
    logger.info(f"Done: {len(articles)} articles saved to Firestore.")


if __name__ == "__main__":
    asyncio.run(run_workflow())
