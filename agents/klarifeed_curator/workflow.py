import asyncio
import logging
import json
import os
import re
import time
from datetime import datetime, timezone
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from agents.klarifeed_curator.agent import classifier_agent, redator_agent, editor_agent
from agents.klarifeed_curator.callbacks import CLASSIFIER_FILE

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
    """Extrai o thumbnail escolhido pelo agente classifier na seção (campo **Thumbnail:**).

    Faz lookup na raw_news_data para obter source_name e source_news_url.
    Se o classifier não incluiu o campo ou a URL não bate com nenhuma notícia,
    cai back para a primeira notícia da seção que tenha thumbnail.

    Retorna {url, source_name, source_news_url} ou None.
    """
    thumbnail_index = {
        item["thumbnail"]: item
        for item in raw_news_data
        if item.get("thumbnail")
    }
    link_index = {
        item["link"]: item
        for item in raw_news_data
        if item.get("link") and item.get("thumbnail")
    }

    # Tenta extrair a URL escolhida pelo classifier no campo **Thumbnail:**
    chosen_match = re.search(r'\*\*Thumbnail:\*\*\s*(https?://\S+)', section)
    if chosen_match:
        chosen_url = chosen_match.group(1).strip()
        item = thumbnail_index.get(chosen_url)
        if item:
            return {
                "url": item["thumbnail"],
                "source_name": item.get("source_name", ""),
                "source_news_url": item["link"],
            }
        # URL não bateu exatamente — retorna mesmo assim com os dados disponíveis
        logger.warning(f"Thumbnail URL chosen by classifier not found in raw data: {chosen_url}")
        return {"url": chosen_url, "source_name": "", "source_news_url": ""}

    # Fallback: primeira notícia da seção com thumbnail
    for link in re.findall(r'https?://[^\s\)>]+', section):
        item = link_index.get(link)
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


def _aggregate_usage_from_events(events: list) -> dict:
    """Agrega metadados de tokens dos eventos do InMemoryRunner (ADK)."""
    model_version = None
    total_prompt = 0
    total_candidates = 0
    total_thoughts = 0
    total = 0

    for event in events:
        usage = getattr(event, "usage_metadata", None)
        if usage is None:
            continue
        total_prompt += getattr(usage, "prompt_token_count", 0) or 0
        total_candidates += getattr(usage, "candidates_token_count", 0) or 0
        total_thoughts += getattr(usage, "thoughts_token_count", 0) or 0
        total += getattr(usage, "total_token_count", 0) or 0
        if not model_version:
            model_version = getattr(event, "model_version", None)

    result: dict = {}
    if model_version:
        result["model"] = model_version
    if total > 0:
        result["tokens"] = {
            "prompt": total_prompt,
            "candidates": total_candidates,
            "thoughts": total_thoughts,
            "total": total,
        }
    return result


def _write_audit_log(
    db,
    *,
    agent_slug: str,
    input_summary: str,
    output_summary: str,
    status: str,
    duration_ms: int,
    usage: dict,
    error_detail: str | None = None,
) -> None:
    """Grava um registro de observabilidade na coleção audit_logs."""
    _MAX = 500

    def _trunc(s: str) -> str:
        return s[:_MAX] + "...[truncado]" if len(s) > _MAX else s

    audit_ref = db.collection("audit_logs").document()
    doc: dict = {
        "id": audit_ref.id,
        "agentSlug": agent_slug,
        "userId": "system",
        "action": "flow.execute",
        "inputData": _trunc(input_summary),
        "outputData": _trunc(output_summary),
        "status": status,
        "requestId": None,
        "durationMs": duration_ms,
        "errorDetail": _trunc(str(error_detail)) if error_detail else None,
        "timestamp": firestore.SERVER_TIMESTAMP,
    }
    if usage.get("model"):
        doc["model"] = usage["model"]
    if usage.get("tokens"):
        doc["tokens"] = usage["tokens"]

    try:
        audit_ref.set(doc)
        logger.info(
            f"audit_log_written agent={agent_slug} id={audit_ref.id} "
            f"tokens={usage.get('tokens')}"
        )
    except Exception as e:
        logger.warning(f"Failed to write audit log for {agent_slug}: {e}")


async def run_agent(runner: InMemoryRunner, prompt: str) -> tuple[str | None, dict]:
    """Executa um agente via runner e retorna (texto_final, usage_metadata)."""
    session = await runner.session_service.create_session(
        app_name=runner.app_name, user_id="system"
    )
    final_text = None
    all_events: list = []
    async for event in runner.run_async(
        user_id="system",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    ):
        all_events.append(event)
        if event.is_final_response() and event.content and event.content.parts:
            final_text = event.content.parts[0].text
    usage = _aggregate_usage_from_events(all_events)
    return final_text, usage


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

    classifier_usage: dict = {}
    t0 = time.monotonic()
    try:
        _, classifier_usage = await run_agent(classifier_runner, classifier_prompt)
        classifier_duration_ms = int((time.monotonic() - t0) * 1000)
        logger.info("Classifier completed.")
        _write_audit_log(
            db,
            agent_slug="klarifeed-classifier",
            input_summary=f"{len(raw_news_data)} raw news items",
            output_summary="news_classifier.md saved",
            status="success",
            duration_ms=classifier_duration_ms,
            usage=classifier_usage,
        )
    except Exception as e:
        classifier_duration_ms = int((time.monotonic() - t0) * 1000)
        _write_audit_log(
            db,
            agent_slug="klarifeed-classifier",
            input_summary=f"{len(raw_news_data)} raw news items",
            output_summary="",
            status="error",
            duration_ms=classifier_duration_ms,
            usage=classifier_usage,
            error_detail=str(e),
        )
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

    valid_macrothemes = {"economy", "education", "lifestyle", "sports", "entertainment", "health", "politics"}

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
        redator_usage: dict = {}
        t1 = time.monotonic()
        try:
            response_text, redator_usage = await run_agent(redator_runner, section)
            redator_duration_ms = int((time.monotonic() - t1) * 1000)
            if not response_text:
                logger.warning(f"Redator returned empty response for '{theme}', skipping.")
                _write_audit_log(
                    db,
                    agent_slug="klarifeed-curator",
                    input_summary=f"theme={theme}",
                    output_summary="",
                    status="error",
                    duration_ms=redator_duration_ms,
                    usage=redator_usage,
                    error_detail="empty response",
                )
                continue
            file_path = save_article_file(i + 1, response_text)
            article_files.append((file_path, theme, macrotheme, thumbnail))
            _write_audit_log(
                db,
                agent_slug="klarifeed-curator",
                input_summary=f"theme={theme}",
                output_summary=response_text,
                status="success",
                duration_ms=redator_duration_ms,
                usage=redator_usage,
            )
        except Exception as e:
            redator_duration_ms = int((time.monotonic() - t1) * 1000)
            _write_audit_log(
                db,
                agent_slug="klarifeed-curator",
                input_summary=f"theme={theme}",
                output_summary="",
                status="error",
                duration_ms=redator_duration_ms,
                usage=redator_usage,
                error_detail=str(e),
            )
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
            article["slug"] = re.sub(r'[^a-z0-9]+', '-', article["title"].lower()).strip('-')
            articles.append(article)

    if not articles:
        logger.warning("No valid articles parsed from files.")
        cleanup_article_files([fp for fp, _, _, _ in article_files])
        return

    if articles:
        logger.info(f"Chamando Editor Chefe para ranquear {len(articles)} artigos.")
        
        news_items_payload = [
            {"slug": a["slug"], "title": a["title"], "theme": a["theme"], "macrotheme": a["macrotheme"]}
            for a in articles
        ]
        
        editor_runner = InMemoryRunner(agent=editor_agent, app_name="klarifeed_editor")
        session = await editor_runner.session_service.create_session(
            app_name=editor_runner.app_name, user_id="system"
        )
        
        editor_t0 = time.monotonic()
        response_text = None
        all_editor_events = []
        
        try:
            async for event in editor_runner.run_async(
                user_id="system",
                session_id=session.id,
                state_delta={
                    "news_count": len(articles), 
                    "news_items": json.dumps(news_items_payload, ensure_ascii=False)
                },
                new_message=types.Content(role="user", parts=[types.Part.from_text(text="Defina a prioridade de todas as notícias analisadas no State.")])
            ):
                all_editor_events.append(event)
                if event.is_final_response() and event.content and event.content.parts:
                    response_text = event.content.parts[0].text
                    
            editor_duration = int((time.monotonic() - editor_t0) * 1000)
            editor_usage = _aggregate_usage_from_events(all_editor_events)
            
            if response_text:
                editor_result = json.loads(response_text)
                priorities_map = {item["slug"]: item["priority"] for item in editor_result.get("priorities", [])}
                
                for article in articles:
                    article["priority"] = priorities_map.get(article["slug"], 999)
                    
            logger.info("Prioridades atribuídas com sucesso pelo Editor Chefe.")
            
            _write_audit_log(
                db,
                agent_slug="klarifeed-editor",
                input_summary=f"Rankeando {len(articles)} artigos",
                output_summary=response_text or "",
                status="success",
                duration_ms=editor_duration,
                usage=editor_usage,
            )
        except Exception as e:
            logger.error(f"Erro no Editor Chefe: {e}")
            for i, article in enumerate(articles):
                article["priority"] = i + 1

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
