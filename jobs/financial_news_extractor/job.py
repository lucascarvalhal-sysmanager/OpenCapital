import os
import logging
from datetime import datetime, timezone, date
import calendar
import feedparser
import requests
import trafilatura
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

def initialize_firebase():
    if not firebase_admin._apps:
        sa_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH")
        cred = credentials.Certificate(sa_path) if sa_path else credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred)

def fetch_and_store_news():
    initialize_firebase()
    
    try:
        db = firestore.client()
    except Exception as e:
        logger.warning(f"Could not initialize firestore client: {e}")
        db = None

    rss_feeds_env = os.environ.get("RSS_FEEDS", "")
    if not rss_feeds_env:
        logger.warning("No RSS_FEEDS environment variable provided.")
        return

    rss_urls = [url.strip() for url in rss_feeds_env.split(",") if url.strip()]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    }
    
    now = datetime.now(timezone.utc)
    today = now.date()

    for url in rss_urls:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                link = entry.get('link')
                if not link:
                    continue

                # Filtra apenas notícias publicadas hoje (UTC)
                published_parsed = entry.get('published_parsed')
                if published_parsed:
                    entry_date = date(published_parsed.tm_year, published_parsed.tm_mon, published_parsed.tm_mday)
                    if entry_date != today:
                        continue

                if db:
                    docs = db.collection("news_collection/raw/items").where("link", "==", link).limit(1).get()
                    if len(docs) > 0:
                        continue # Already extracted
                
                try:
                    downloaded = trafilatura.fetch_url(link)
                    if not downloaded:
                        response = requests.get(link, headers=headers, timeout=12)
                        response.raise_for_status()
                        downloaded = response.content

                    content = trafilatura.extract(downloaded, include_comments=False, include_tables=True)
                    
                    if content:
                        payload = {
                            'title': entry.get('title', ''),
                            'link': link,
                            'published': entry.get('published', ''),
                            'content': content[:15000],
                            'source': url,
                            'status': 'raw',
                            'processed': False,
                            'createdAt': now
                        }
                        if db:
                            db.collection("news_collection/raw/items").add(payload)
                            logger.info(f"Saved raw news: {link}")
                        else:
                            logger.info(f"Dry run extracted: {link}")
                except Exception as e:
                    logger.warning(f"Failed to fetch content from {link}: {e}")
                    
        except Exception as e:
            logger.warning(f"Failed to parse RSS feed {url}: {e}")

if __name__ == "__main__":
    fetch_and_store_news()
