import logging
import json
from datetime import datetime, timezone
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

from .agents import klarifeed_workflow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

def initialize_firebase():
    if not firebase_admin._apps:
        try:
            firebase_admin.initialize_app()
        except ValueError:
            pass

def run_workflow():
    initialize_firebase()
    
    try:
        db = firestore.client()
    except Exception as e:
        logger.error(f"Could not initialize firestore client: {e}")
        return

    # 1. Fetch raw news from the News Collection that haven't been processed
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
    
    # 2. Executar Workflow Sequencial (ADK SequentialAgent)
    # O input entra no classifier. O output dele (markdown) é salvo em disco pelo callback 
    # e automaticamente passado como input para o redator.
    initial_prompt = f"Classifique as seguintes notícias e agrupe por assunto:\n{json.dumps(raw_news_data, ensure_ascii=False)}"
    
    try:
        # A resposta do SequentialAgent é o output final (a lista de artigos curados em JSON do redator)
        final_response = klarifeed_workflow.run(initial_prompt)
        logger.info("KlariFeed Sequential Workflow completed.")
    except Exception as e:
        logger.error(f"Sequential workflow failed: {e}")
        return
    
    # 3. Save back to News Collection
    try:
        # Pydantic via ADK retorna JSON
        payload = json.loads(final_response.text)
        articles = payload.get("articles", [])
    except Exception as e:
        logger.error(f"Failed to parse Redator response as JSON: {final_response.text}")
        return
        
    if not articles:
        logger.warning("Redator returned no articles.")
        return
    
    now = datetime.now(timezone.utc)
    batch = db.batch()
    
    # Mark raw articles as processed
    for doc in docs:
        batch.update(doc.reference, {"processed": True})
        
    # Save the curated articles (one document per subject/article)
    for i, article in enumerate(articles):
        article["type"] = "curated_article"
        article["status"] = "published"
        article["createdAt"] = now
        
        doc_id = f"curadoria_{now.strftime('%Y%m%d_%H%M%S')}_{i}"
        new_doc_ref = db.collection("news_collection").document(doc_id)
        batch.set(new_doc_ref, article)
    
    batch.commit()
    logger.info(f"KlariFeed News Creator Workflow completed: {len(articles)} articles saved to Firestore.")

if __name__ == "__main__":
    run_workflow()
