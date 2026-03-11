import pytest
from unittest.mock import patch, MagicMock
from jobs.financial_news_extractor.job import fetch_and_store_news

@patch('jobs.financial_news_extractor.job.trafilatura.fetch_url')
@patch('jobs.financial_news_extractor.job.trafilatura.extract')
@patch('jobs.financial_news_extractor.job.feedparser.parse')
@patch('jobs.financial_news_extractor.job.firestore.client')
@patch('jobs.financial_news_extractor.job.initialize_firebase')
def test_fetch_and_store_news(mock_init, mock_firestore, mock_parse, mock_extract, mock_fetch, monkeypatch):
    monkeypatch.setenv("RSS_FEEDS", "http://example.com/rss")
    
    mock_db = MagicMock()
    mock_firestore.return_value = mock_db
    # Mock where().limit().get() returning empty list (no existing news)
    mock_db.collection().where().limit().get.return_value = [] 
    
    mock_feed = MagicMock()
    mock_feed.entries = [{'title': 'Test', 'link': 'http://example.com/news1', 'published': '2026-03-10'}]
    mock_parse.return_value = mock_feed
    
    mock_fetch.return_value = "<html>Content</html>"
    mock_extract.return_value = "This is a test article content."
    
    fetch_and_store_news()
    
    mock_db.collection.assert_called_with("news_collection")
    mock_db.collection().add.assert_called()
