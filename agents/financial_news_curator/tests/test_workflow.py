import pytest
import json
import os
from unittest.mock import patch, MagicMock
from agents.financial_news_curator.workflow import run_workflow

@patch('agents.financial_news_curator.workflow.klarifeed_workflow')
@patch('agents.financial_news_curator.workflow.firestore.client')
@patch('agents.financial_news_curator.workflow.initialize_firebase')
def test_workflow_execution_with_sequential_agent(mock_init, mock_firestore, mock_workflow):
    mock_db = MagicMock()
    mock_firestore.return_value = mock_db
    
    # Mock raw docs returning from Firestore
    mock_doc = MagicMock()
    mock_doc.id = "doc1"
    mock_doc.to_dict.return_value = {
        "title": "Raw News",
        "content": "Raw content",
        "link": "http://link.com"
    }
    mock_db.collection().where().where().limit().get.return_value = [mock_doc]
    
    # Mock sequential agent response
    mock_seq_resp = MagicMock()
    mock_seq_resp.text = json.dumps({
        "articles": [{
            "title": "Daily Market",
            "theme": "Economics",
            "content": "Article content.",
            "references": ["http://link.com"],
            "published_at": "2026-03-10T12:00:00Z"
        }]
    })
    mock_workflow.run.return_value = mock_seq_resp
    
    run_workflow()
    
    # Verificações
    mock_workflow.run.assert_called_once()
    mock_db.batch().commit.assert_called_once()
