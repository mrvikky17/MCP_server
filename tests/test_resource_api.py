import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_capabilities():
    r = client.get("/mcp/capabilities")
    assert r.status_code == 200
    j = r.json()
    assert "capabilities" in j

def test_query_pokemon_basic():
    r = client.post("/mcp/resource/pokemon/query", json={"pokemon":"pikachu","fields":["base_stats","types"],"limit_moves":3})
    assert r.status_code in (200, 404)  
    if r.status_code == 200:
        j = r.json()
        assert "base_stats" in j
        assert "types" in j
