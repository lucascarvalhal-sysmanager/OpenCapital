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

from .agent import classifier_agent, redator_agent
from .callbacks import CLASSIFIER_FILE

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

ARTICLES_DIR = os.path.dirname(__file__)


def initialize_firebase():
    if not firebase_admin._apps:
        sa_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH")
        cred = credentials.Certificate(sa_path) if sa_path else credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred)


def parse_classifier_sections(markdown: str) -> list[str]:
    """Divide o news_classifier.md em seções individuais por tópico (## header)."""
    sections = re.split(r'(?=^## )', markdown, flags=re.MULTILINE)
    return [s.strip() for s in sections if s.strip() and s.strip().startswith("##")]


def save_article_file(index: int, content: str) -> str:
    """Salva o artigo em disco como news_{n}.md e retorna o caminho."""
    file_path = os.path.join(ARTICLES_DIR, f"news_{index}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    return file_path


def build_raw_news_index(raw_news_data: list[dict]) -> dict:
    """Cria índice {url: reference_object} para lookup rápido durante o parse."""
    return {
        item["link"]: {
            "source_name": item.get("source_name", ""),
            "source_logo": item.get("source_logo"),
            "source_news_title": item.get("title", ""),
            "source_news_url": item["link"],
        }
        for item in raw_news_data
        if item.get("link")
    }


def parse_article_to_structured(content: str, raw_news_index: dict) -> tuple[list[dict], list[dict]]:
    """Converte o Markdown do artigo em paragraphs estruturados com referências inline.

    Retorna (paragraphs, title_references).
    """
    # Remove a seção ## Referências do final antes de parsear parágrafos
    content = re.sub(r'\n?## Referências[\s\S]*$', '', content, flags=re.IGNORECASE).strip()

    inline_link_re = re.compile(r'\[([^\]]+)\]\((https?://[^\)]+)\)')

    seen_urls: set[str] = set()
    title_references: list[dict] = []
    paragraphs: list[dict] = []

    for block in re.split(r'\n{2,}', content):
        block = block.strip()
        if not block:
            continue

        # Pula a linha do título principal (# ...)
        if re.match(r'^# ', block):
            continue

        # Extrai citações inline do bloco e constrói referências
        block_references = []
        for _, url in inline_link_re.findall(block):
            url = url.strip()
            ref = raw_news_index.get(url)
            if ref:
                block_references.append(ref)
                if url not in seen_urls:
                    title_references.append(ref)
                    seen_urls.add(url)

        # Limpa marcadores de heading e substitui [texto](url) → texto
        text = re.sub(r'^#{1,6}\s+', '', block)
        text = inline_link_re.sub(r'\1', text).strip()

        if text:
            paragraphs.append({"text": text, "references": block_references})

    return paragraphs, title_references


def parse_article_file(file_path: str, theme: str, published_at: str, raw_news_index: dict) -> dict | None:
    """Lê o arquivo .md e monta o payload estruturado do artigo para o Firestore."""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Extrai o título da primeira linha com `#`
    title = ""
    for line in content.splitlines():
        if line.startswith("# "):
            title = line.lstrip("# ").strip()
            break

    if not title:
        logger.warning(f"No title found in {file_path}, skipping.")
        return None

    paragraphs, title_references = parse_article_to_structured(content, raw_news_index)

    return {
        "title": title,
        "theme": theme,
        "title_references": title_references,
        "paragraphs": paragraphs,
        "published_at": published_at,
    }


def find_thumbnail_for_section(section: str, raw_news_data: list[dict]) -> dict | None:
    """Retorna o thumbnail da primeira notícia raw cujo link aparece na seção do classifier.

    Retorna {url, source_name, source_news_url} ou None.
    """
    index = {
        item["link"]: item
        for item in raw_news_data
        if item.get("link") and item.get("thumbnail")
    }
    for link in re.findall(r'https?://[^\s\)>]+', section):
        item = index.get(link)
        if item:
            return {
                "url": item["thumbnail"],
                "source_name": item.get("source_name", ""),
                "source_news_url": item["link"],
            }
    return None


def cleanup_article_files(file_paths: list[str]):
    """Deleta os arquivos .md gerados após a persistência."""
    for path in file_paths:
        try:
            os.remove(path)
        except Exception as e:
            logger.warning(f"Failed to delete {path}: {e}")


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
    docs = db.collection("news_raw").where("processed", "==", False).get()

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
            "link": data.get("link"),
            "thumbnail": data.get("thumbnail"),
            "source_name": data.get("source_name", ""),
            "source_logo": data.get("source_logo"),
        })

    logger.info(f"Found {len(raw_news_data)} raw news items to process.")
    raw_news_index = build_raw_news_index(raw_news_data)

    # 2. Classifier: agrupa notícias por assunto e salva news_classifier.md via callback
    classifier_runner = InMemoryRunner(agent=classifier_agent, app_name="klarifeed_classifier")
    classifier_prompt = f"Classifique as seguintes notícias e agrupe por assunto:\n{json.dumps(raw_news_data, ensure_ascii=False)}"

    try:
        await run_agent(classifier_runner, classifier_prompt)
        logger.info("Classifier completed.")
    except Exception as e:
        logger.error(f"Classifier failed: {e}")
        return

    # 3. Parseia news_classifier.md em seções individuais por tópico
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

    # 4. Redator: um artigo por tópico → salvo em news_{n}.md
    redator_runner = InMemoryRunner(agent=redator_agent, app_name="klarifeed_redator")
    article_files: list[tuple[str, str, str, dict | None]] = []  # (file_path, theme, macrotheme, thumbnail)
    published_at = datetime.now(timezone.utc).isoformat()

    valid_macrothemes = {"economy", "education", "lifestyle", "sports", "entertainment", "health"}

    for i, section in enumerate(sections):
        # Extrai o nome do tema do header ## da seção
        theme = re.match(r'^## (.+)', section)
        theme = theme.group(1).strip() if theme else f"Tópico {i + 1}"

        # Extrai o macrotema definido pelo classifier
        macrotheme_match = re.search(r'\*\*Macrotema:\*\*\s*(\w+)', section)
        macrotheme = macrotheme_match.group(1).strip().lower() if macrotheme_match else "economy"
        if macrotheme not in valid_macrothemes:
            logger.warning(f"Invalid macrotheme '{macrotheme}' for '{theme}', defaulting to 'economy'.")
            macrotheme = "economy"

        thumbnail = find_thumbnail_for_section(section, raw_news_data)

        logger.info(f"Writing article {i + 1}/{len(sections)}: {theme} [{macrotheme}]")
        try:
            response_text = await run_agent(redator_runner, section)
            if not response_text:
                logger.warning(f"Redator returned empty response for '{theme}', skipping.")
                continue
            file_path = save_article_file(i + 1, response_text)
            article_files.append((file_path, theme, macrotheme, thumbnail))
        except Exception as e:
            logger.warning(f"Failed to write article for '{theme}': {e}. Skipping.")
            continue

    if not article_files:
        logger.warning("No articles were generated.")
        cleanup_article_files([fp for fp, _, _, _ in article_files])
        return

    # 5. Lê os arquivos .md, parseia e monta os artigos
    articles = []
    for file_path, theme, macrotheme, thumbnail in article_files:
        article = parse_article_file(file_path, theme, published_at, raw_news_index)
        if article:
            article["macrotheme"] = macrotheme
            article["thumbnail"] = thumbnail
            articles.append(article)

    if not articles:
        logger.warning("No valid articles parsed from files.")
        cleanup_article_files([fp for fp, _, _, _ in article_files])
        return

    # 6. Persistência atômica: salva artigos curados e marca notícias brutas como processadas
    now = datetime.now(timezone.utc)
    batch = db.batch()

    for doc in docs:
        batch.set(doc.reference, {"processed": True}, merge=True)

    for i, article in enumerate(articles):
        article["type"] = "curated_article"
        article["status"] = "published"
        article["createdAt"] = now
        article["year"] = now.year
        article["month"] = now.month
        article["day"] = now.day
        article["slug"] = re.sub(r'[^a-z0-9]+', '-', article["title"].lower()).strip('-')

        doc_id = f"curadoria_{now.strftime('%Y%m%d_%H%M%S')}_{i}"
        new_doc_ref = db.collection("news").document(doc_id)
        batch.set(new_doc_ref, article)

    batch.commit()
    logger.info(f"Done: {len(articles)} articles saved to Firestore.")

    # 7. Limpa os arquivos .md gerados
    cleanup_article_files([fp for fp, _, _, _ in article_files])
    logger.info("Article files cleaned up.")


if __name__ == "__main__":
    asyncio.run(run_workflow())
