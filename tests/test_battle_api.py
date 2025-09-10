import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from fastapi.testclient import TestClient
from app.main import app
from app.tools.battle_simulator import BattleInputSchema

client = TestClient(app)

def test_simulate_battle_endpoint():
    payload = {
      "pokemon_a": {"name":"pikachu","level":50,"moves":["thunderbolt","quick-attack"]},
      "pokemon_b": {"name":"charizard","level":50,"moves":["flamethrower","air-slash"]},
      "seed": 42,
      "max_turns": 100
    }
    r = client.post("/mcp/tool/simulate_battle", json=payload)
    assert r.status_code == 200
    j = r.json()
    assert "log" in j and "result" in j
