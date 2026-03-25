import os
import re
import logging
from datetime import datetime, timezone, date
import feedparser
import requests
import trafilatura
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

def extract_thumbnail(html_content) -> str | None:
    """Extrai a URL da imagem og:image do HTML da página."""
    if not html_content:
        return None
    if isinstance(html_content, bytes):
        html_content = html_content.decode('utf-8', errors='ignore')
    # Cobre as duas ordens possíveis dos atributos property/content
    patterns = [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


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
    
    # Headers mais completos para simular um navegador real e evitar 403/401
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
        'Cache-Control': 'max-age=0',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
    })
    
    now = datetime.now(timezone.utc)
    today = now.date()

    for url in rss_urls:
        try:
            feed = feedparser.parse(url)
            source_name = feed.feed.get('title', '') or ''
            source_logo = getattr(feed.feed.get('image', None), 'href', None) or feed.feed.get('image', {}).get('href')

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
                    try:
                        docs = db.collection("news_raw").where("link", "==", link).limit(1).get()
                        if len(docs) > 0:
                            continue # Already extracted
                    except Exception as e:
                        logger.error(f"Firestore idempotency check failed for {link}: {e}")
                        continue

                try:
                    # Tenta baixar usando a sessão com headers robustos
                    response = session.get(link, timeout=15)
                    response.raise_for_status()
                    downloaded = response.content

                    content = trafilatura.extract(downloaded, include_comments=False, include_tables=True)

                    if content:
                        payload = {
                            'title': entry.get('title', ''),
                            'link': link,
                            'published': entry.get('published', ''),
                            'content': content[:15000],
                            'thumbnail': extract_thumbnail(downloaded),
                            'source': url,
                            'source_name': source_name,
                            'source_logo': source_logo,
                            'status': 'raw',
                            'processed': False,
                            'createdAt': now
                        }
                        if db:
                            try:
                                db.collection("news_raw").add(payload)
                                logger.info(f"Saved raw news: {link}")
                            except Exception as e:
                                logger.error(f"Firestore write failed for {link}: {e}")
                        else:
                            logger.info(f"Dry run extracted: {link}")
                except Exception as e:
                    logger.warning(f"Failed to fetch content from {link}: {e}")
                    
        except Exception as e:
            logger.warning(f"Failed to parse RSS feed {url}: {e}")

if __name__ == "__main__":
    fetch_and_store_news()
