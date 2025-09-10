from app.tools.battle_simulator import type_effectiveness

def test_type_effectiveness_single():
    assert type_effectiveness("fire", ["grass"]) == 2.0

def test_type_effectiveness_double_type():
    val = type_effectiveness("fire", ["rock","steel"])
    assert abs(val - 1.0) < 1e-6

def test_type_effectiveness_immune():
    assert type_effectiveness("electric", ["ground"]) == 0.0
