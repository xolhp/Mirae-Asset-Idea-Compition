"""
Basic tests for FinAgent functionality
"""
import pytest
import asyncio
from httpx import AsyncClient
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app

@pytest.fixture
async def client():
    """Create test client"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

@pytest.mark.asyncio
async def test_health_endpoint(client):
    """Test health check endpoint"""
    response = await client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert "status" in data
    assert "healthy" in data

@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Test root endpoint"""
    response = await client.get("/")
    assert response.status_code == 200
    
    data = response.json()
    assert data["service"] == "FinAgent"
    assert data["status"] == "running"

@pytest.mark.asyncio
async def test_agent_endpoint_simple_query(client):
    """Test agent endpoint with simple query"""
    question = "삼성전자 주가"
    response = await client.get(f"/agent?question={question}")
    
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert len(data["answer"]) > 0

@pytest.mark.asyncio 
async def test_agent_endpoint_volume_query(client):
    """Test agent endpoint with volume query"""
    question = "거래량이 전날 대비 20% 이상 증가한 종목"
    response = await client.get(f"/agent?question={question}")
    
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data

@pytest.mark.asyncio
async def test_agent_endpoint_technical_query(client):
    """Test agent endpoint with technical analysis query"""
    question = "50일 이동평균을 10% 이상 돌파한 종목"
    response = await client.get(f"/agent?question={question}")
    
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data

@pytest.mark.asyncio
async def test_agent_endpoint_empty_question(client):
    """Test agent endpoint with empty question"""
    response = await client.get("/agent?question=")
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_agent_endpoint_missing_question(client):
    """Test agent endpoint without question parameter"""
    response = await client.get("/agent")
    assert response.status_code == 422  # FastAPI validation error

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])