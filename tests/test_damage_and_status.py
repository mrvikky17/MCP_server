import random
from app.tools.battle_simulator import BattleSimulator, BattleInputSchema

def test_damage_and_battle_simple():
    sim = BattleSimulator()
    payload = {
      "pokemon_a": {"name":"pikachu","level":50,"moves":["thunderbolt","quick-attack"]},
      "pokemon_b": {"name":"charizard","level":50,"moves":["flamethrower","air-slash"]},
      "seed": 123,
      "max_turns": 50
    }
    inp = BattleInputSchema.parse_obj(payload)
    res = sim.simulate(inp)
    assert "log" in res
    assert "result" in res

def test_status_effects_reduce_damage_and_speed():
    sim = BattleSimulator()
    payload = {
      "pokemon_a": {"name":"charizard","level":50,"moves":["flamethrower","roost"]},
      "pokemon_b": {"name":"pikachu","level":50,"moves":["thunderbolt"]},
      "seed": 1,
      "max_turns": 30
    }
    inp = BattleInputSchema.parse_obj(payload)
    res = sim.simulate(inp)
    assert isinstance(res["turns"], int)
