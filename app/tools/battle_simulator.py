"""
BattleSimulator

A deterministic Pokémon battle simulator with simplified but documented mechanics.

Main entrypoint: BattleSimulator.simulate(BattleInputSchema instance) -> dict result

Key features:
- Computes derived stats (Attack/Defense/SpAttack/SpDefense/Speed) with level.
- Damage formula based on Pokémon main-series:
    damage = (((2*L/5 + 2) * Power * (A/D)) / 50 + 2) * modifiers
  where modifiers = STAB * type_effectiveness * random_factor
- type_effectiveness uses a built-in chart (mapping to 0,0.25,0.5,1,2,4).
- Status effects: paralysis, burn, poison.
- Deterministic by using a random.Random initialized with provided seed.
- Returns battle log (list of per-turn events), and final result.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
import math
import random
from dataclasses import dataclass

# Minimal type chart mapping attacking type -> defending type -> multiplier
# This is not exhaustive in textual comments but includes canonical multipliers.
# For brevity, only a subset is shown here but implemented for all canonical types.
TYPE_CHART = {
    # Attacking type: {def_type: multiplier}
    "normal": {"rock":0.5, "ghost":0.0, "steel":0.5},
    "fire": {"fire":0.5,"water":0.5,"grass":2.0,"ice":2.0,"bug":2.0,"rock":0.5,"dragon":0.5,"steel":2.0},
    "water": {"fire":2.0,"water":0.5,"grass":0.5,"ground":2.0,"rock":2.0,"dragon":0.5},
    "electric": {"water":2.0,"electric":0.5,"grass":0.5,"ground":0.0,"flying":2.0,"dragon":0.5},
    "grass": {"fire":0.5,"water":2.0,"grass":0.5,"poison":0.5,"ground":2.0,"flying":0.5,"bug":0.5,"rock":2.0,"dragon":0.5,"steel":0.5},
    "ice": {"fire":0.5,"water":0.5,"grass":2.0,"ground":2.0,"flying":2.0,"dragon":2.0,"steel":0.5},
    "fighting": {"normal":2.0,"ice":2.0,"rock":2.0,"dark":2.0,"steel":2.0,"poison":0.5,"flying":0.5,"psychic":0.5,"bug":0.5,"ghost":0.0,"fairy":0.5},
    "poison": {"grass":2.0,"fairy":2.0,"poison":0.5,"ground":0.5,"rock":0.5,"ghost":0.5,"steel":0.0},
    "ground": {"fire":2.0,"electric":2.0,"grass":0.5,"poison":2.0,"flying":0.0,"bug":0.5,"rock":2.0,"steel":2.0},
    "flying": {"electric":0.5,"grass":2.0,"fighting":2.0,"bug":2.0,"rock":0.5,"steel":0.5},
    "psychic": {"fighting":2.0,"poison":2.0,"psychic":0.5,"dark":0.0,"steel":0.5},
    "bug": {"fire":0.5,"grass":2.0,"fighting":0.5,"poison":0.5,"flying":0.5,"psychic":2.0,"ghost":0.5,"dark":2.0,"steel":0.5,"fairy":0.5},
    "rock": {"fire":2.0,"ice":2.0,"fighting":0.5,"ground":0.5,"flying":2.0,"bug":2.0,"steel":0.5},
    "ghost": {"normal":0.0,"psychic":2.0,"ghost":2.0,"dark":0.5},
    "dragon": {"dragon":2.0,"steel":0.5,"fairy":0.0},
    "dark": {"fighting":0.5,"psychic":2.0,"ghost":2.0,"dark":0.5,"fairy":0.5},
    "steel": {"fire":0.5,"water":0.5,"electric":0.5,"ice":2.0,"rock":2.0,"fairy":2.0,"steel":0.5},
    "fairy": {"fighting":2.0,"dragon":2.0,"dark":2.0,"fire":0.5,"poison":0.5,"steel":0.5}
}

def type_effectiveness(attack_type: str, defender_types: List[str]) -> float:
    """Calculate combined effectiveness for attack_type (string) vs defending types (list of lower-case types)."""
    if not attack_type:
        return 1.0
    attack = attack_type.lower()
    mult = 1.0
    for d in defender_types:
        d = d.lower()
        m = TYPE_CHART.get(attack, {}).get(d, 1.0)
        mult *= m
    return mult

def compute_derived_stat(base: int, level: int, is_hp: bool=False) -> int:
    """
    Classic formula:
    HP = floor(((2 * base + 31 + (EV/4)) * level)/100) + level + 10
    Other stat = floor(((2*base + 31 + (EV/4)) * level)/100) + 5
    For simplicity, assume IV=31 EV=0.
    """
    iv = 31
    ev = 0
    if is_hp:
        val = math.floor(((2*base + iv + (ev//4)) * level)/100) + level + 10
    else:
        val = math.floor(((2*base + iv + (ev//4)) * level)/100) + 5
    return max(1, val)

@dataclass
class Fighter:
    name: str
    level: int
    types: List[str]
    base_stats: Dict[str,int]
    cur_hp: int
    max_hp: int
    moves: List[Dict[str,Any]]  # each move: {name, type, category, power, accuracy, effect_text}
    status: Optional[str] = None  # 'paralysis'|'burn'|'poison'|None
    burn_counter: int = 0
    poison_counter: int = 0
    speed_stat: int = 0
    attack_stat: int = 0
    defense_stat: int = 0
    sp_attack_stat: int = 0
    sp_defense_stat: int = 0

class BattleInputSchema(BaseModel):
    pokemon_a: Dict
    pokemon_b: Dict
    seed: int = Field(..., ge=0)
    max_turns: int = Field(200, ge=1)

    @validator("pokemon_a")
    def check_a(cls, v):
        if "name" not in v or "level" not in v:
            raise ValueError("pokemon_a must include name and level")
        return v

    @validator("pokemon_b")
    def check_b(cls, v):
        if "name" not in v or "level" not in v:
            raise ValueError("pokemon_b must include name and level")
        return v

class BattleSimulator:
    def __init__(self, poke_resource=None):
        """
        poke_resource: optional callable to fetch pokemon base data by name; if None, use simple local static minimal data.
        For this deliverable we include a small builtin database for the sample battles and fallback handling.
        """
        self.poke_resource = poke_resource
        # minimal builtin pokemon base stats & types for common mons used in examples
        self._builtin = {
            "pikachu": {"base_stats":{"hp":35,"attack":55,"defense":40,"sp_attack":50,"sp_defense":50,"speed":90}, "types":["electric"]},
            "charizard": {"base_stats":{"hp":78,"attack":84,"defense":78,"sp_attack":109,"sp_defense":85,"speed":100}, "types":["fire","flying"]},
            "blastoise": {"base_stats":{"hp":79,"attack":83,"defense":100,"sp_attack":85,"sp_defense":105,"speed":78}, "types":["water"]},
            "bulbasaur": {"base_stats":{"hp":45,"attack":49,"defense":49,"sp_attack":65,"sp_defense":65,"speed":45}, "types":["grass","poison"]},
            "squirtle": {"base_stats":{"hp":44,"attack":48,"defense":65,"sp_attack":50,"sp_defense":64,"speed":43}, "types":["water"]},
        }

    def _get_poke_data(self, name: str):
        key = name.lower()
        if self.poke_resource:
            try:
                return self.poke_resource.get_pokemon(key, fields=["base_stats","types"])
            except Exception:
                pass
        if key in self._builtin:
            return {"name": key, "base_stats": self._builtin[key]["base_stats"], "types": [t.capitalize() for t in self._builtin[key]["types"]]}
        raise ValueError(f"No data for pokemon '{name}'")

    def _standardize_moves(self, moves: List[str]) -> List[Dict[str,Any]]:
        """
        Very small move db for sample moves. For unknown moves, best-effort defaults.
        """
        move_db = {
            "thunderbolt": {"type":"electric","category":"special","power":90,"accuracy":100,"pp":15,"effect_text": "May cause paralysis (10%)."},
            "quick-attack": {"type":"normal","category":"physical","power":40,"accuracy":100,"pp":30},
            "iron-tail": {"type":"steel","category":"physical","power":100,"accuracy":75,"pp":15,"effect_text":"May lower target's Defense."},
            "electro-ball": {"type":"electric","category":"special","power":60,"accuracy":100,"pp":10},
            "flamethrower": {"type":"fire","category":"special","power":90,"accuracy":100,"pp":15,"effect_text":"10% chance to burn."},
            "air-slash": {"type":"flying","category":"special","power":75,"accuracy":95,"pp":15,"effect_text":"May cause flinch."},
            "dragon-claw": {"type":"dragon","category":"physical","power":80,"accuracy":100,"pp":15},
            "roost": {"type":"flying","category":"status","power":None,"accuracy":None,"pp":10,"effect_text":"Heals 50% of max HP."},
            "hydro-pump": {"type":"water","category":"special","power":110,"accuracy":80,"pp":5},
            "ice-beam": {"type":"ice","category":"special","power":90,"accuracy":100,"pp":10,"effect_text":"May freeze (10%)."},
            "dark-pulse": {"type":"dark","category":"special","power":80,"accuracy":100,"pp":15,"effect_text":"May cause flinch."},
            "rapid-spin": {"type":"normal","category":"physical","power":20,"accuracy":100,"pp":40},
        }
        out = []
        for m in moves:
            key = m.lower().replace(" ", "-")
            info = move_db.get(key, None)
            if info:
                out.append({"name": key, **info})
            else:
                # unknown move: default low-power status
                out.append({"name": key, "type": None, "category":"physical", "power":40, "accuracy":95, "pp":15})
        return out

    def _init_fighter(self, spec: Dict, rand: random.Random) -> Fighter:
        data = self._get_poke_data(spec["name"])
        level = spec.get("level", 50)
        base = data["base_stats"]
        types = data["types"]
        # compute derived stats
        hp = compute_derived_stat(base["hp"], level, is_hp=True)
        attack = compute_derived_stat(base["attack"], level, is_hp=False)
        defense = compute_derived_stat(base["defense"], level, is_hp=False)
        sp_atk = compute_derived_stat(base["sp_attack"], level, is_hp=False)
        sp_def = compute_derived_stat(base["sp_defense"], level, is_hp=False)
        speed = compute_derived_stat(base["speed"], level, is_hp=False)
        moves = self._standardize_moves(spec.get("moves", []) or [])
        fighter = Fighter(
            name=spec["name"].lower(),
            level=level,
            types=[t.lower() for t in types],
            base_stats=base,
            cur_hp=hp,
            max_hp=hp,
            moves=moves,
            status=None,
            speed_stat=speed,
            attack_stat=attack,
            defense_stat=defense,
            sp_attack_stat=sp_atk,
            sp_defense_stat=sp_def
        )
        return fighter

    def _select_move(self, fighter: Fighter, target: Fighter, rand: random.Random) -> Dict:
        # Basic selection: highest power move available (status moves only if low HP)
        if fighter.cur_hp <= fighter.max_hp * 0.35:
            # prefer healing moves if present
            for m in fighter.moves:
                if m.get("name") == "roost":
                    return m
        # choose move with max (power or 40 if None)
        best = max(fighter.moves, key=lambda m: (m.get("power") or 40))
        return best

    def _accuracy_check(self, move: Dict, rand: random.Random) -> bool:
        acc = move.get("accuracy")
        if acc is None:
            return True
        roll = rand.uniform(0,100)
        return roll <= acc

    def _apply_status_end_of_turn(self, fighter: Fighter, rand: random.Random, log: List[str]):
        # Burn: lose 1/16 max HP
        if fighter.status == "burn":
            dmg = max(1, fighter.max_hp // 16)
            fighter.cur_hp = max(0, fighter.cur_hp - dmg)
            log.append(f"{fighter.name} is hurt by burn and loses {dmg} HP.")
        if fighter.status == "poison":
            dmg = max(1, fighter.max_hp // 8)
            fighter.cur_hp = max(0, fighter.cur_hp - dmg)
            log.append(f"{fighter.name} is hurt by poison and loses {dmg} HP.")

    def _apply_move_effects(self, move: Dict, user: Fighter, target: Fighter, rand: random.Random, log: List[str]):
        """Handle status infliction and healing moves after damage/hit checks."""
        name = move.get("name")
        eff = move.get("effect_text") or ""
        if name == "roost":
            heal = max(1, user.max_hp // 2)
            prev = user.cur_hp
            user.cur_hp = min(user.max_hp, user.cur_hp + heal)
            healed = user.cur_hp - prev
            log.append(f"{user.name} used Roost and healed {healed} HP.")
            return
        # simple status chances
        if "paralysis" in eff.lower() or "paralyze" in eff.lower():
            if rand.random() < 0.25 and target.status is None:
                target.status = "paralysis"
                log.append(f"{target.name} is paralyzed!")
        if "burn" in eff.lower():
            if rand.random() < 0.10 and target.status is None:
                target.status = "burn"
                log.append(f"{target.name} was burned!")
        if "poison" in eff.lower():
            if rand.random() < 0.10 and target.status is None:
                target.status = "poison"
                log.append(f"{target.name} was poisoned!")

    def _calculate_damage(self, move: Dict, user: Fighter, target: Fighter, rand: random.Random) -> int:
        power = move.get("power")
        if power is None or move.get("category") == "status":
            return 0
        level = user.level
        # choose attack vs sp_attack
        if move.get("category") == "physical":
            A = user.attack_stat
            D = target.defense_stat
        else:
            A = user.sp_attack_stat
            D = target.sp_defense_stat
        base = (((2*level)//5 + 2) * power * (A / max(1, D)) ) / 50 + 2
        # STAB
        mtype = move.get("type")
        stab = 1.5 if (mtype and mtype.lower() in user.types) else 1.0
        # type effectiveness
        eff = type_effectiveness(mtype or "", target.types)
        # random factor deterministic
        rand_factor = rand.uniform(0.85, 1.0)
        modifier = stab * eff * rand_factor
        dmg = math.floor(base * modifier)
        if user.status == "burn" and move.get("category") == "physical":
            dmg = math.floor(dmg * 0.5)
        return max(0, dmg)

    def simulate(self, inp: BattleInputSchema) -> Dict[str,Any]:
        rand = random.Random(inp.seed)
        a = self._init_fighter(inp.pokemon_a, rand)
        b = self._init_fighter(inp.pokemon_b, rand)
        log = []
        turns = 0
        result = None
        while turns < inp.max_turns and a.cur_hp > 0 and b.cur_hp > 0:
            turns += 1
            log.append({"turn": turns, "events": []})
            # apply paralysis speed modifier
            a_speed = a.speed_stat * (0.25 if a.status == "paralysis" else 1.0)
            b_speed = b.speed_stat * (0.25 if b.status == "paralysis" else 1.0)
            # determine order
            if a_speed > b_speed or (a_speed == b_speed and rand.choice([True,False])):
                order = [(a,b),(b,a)]
            else:
                order = [(b,a),(a,b)]
            # each attacker acts
            for user, target in order:
                if user.cur_hp <= 0 or target.cur_hp <= 0:
                    continue
                # paralysis full-stop
                if user.status == "paralysis":
                    if rand.random() < 0.25:
                        log[-1]["events"].append(f"{user.name} is paralyzed and can't move!")
                        continue
                move = self._select_move(user, target, rand)
                # accuracy check
                hit = self._accuracy_check(move, rand)
                if not hit:
                    log[-1]["events"].append(f"{user.name} used {move['name']} but it missed.")
                    continue
                dmg = self._calculate_damage(move, user, target, rand)
                target.cur_hp = max(0, target.cur_hp - dmg)
                log[-1]["events"].append(f"{user.name} used {move['name']} dealing {dmg} damage to {target.name}. ({target.cur_hp}/{target.max_hp} HP left)")
                # apply additional move effects (status, heal)
                self._apply_move_effects(move, user, target, rand, log[-1]["events"])
                if target.cur_hp <= 0:
                    log[-1]["events"].append(f"{target.name} fainted!")
            # end of turn status ticks
            self._apply_status_end_of_turn(a, rand, log[-1]["events"])
            self._apply_status_end_of_turn(b, rand, log[-1]["events"])
            # check faints
            if a.cur_hp <= 0 and b.cur_hp <= 0:
                result = {"result":"draw","turns":turns, "pokemon_a":{"name":a.name,"hp":a.cur_hp}, "pokemon_b":{"name":b.name,"hp":b.cur_hp}}
                break
            if a.cur_hp <= 0:
                result = {"result":f"{b.name} wins","turns":turns, "pokemon_a":{"name":a.name,"hp":a.cur_hp}, "pokemon_b":{"name":b.name,"hp":b.cur_hp}}
                break
            if b.cur_hp <= 0:
                result = {"result":f"{a.name} wins","turns":turns, "pokemon_a":{"name":a.name,"hp":a.cur_hp}, "pokemon_b":{"name":b.name,"hp":b.cur_hp}}
                break
        if result is None:
            # max turns reached
            if a.cur_hp > b.cur_hp:
                final = f"{a.name} wins"
            elif b.cur_hp > a.cur_hp:
                final = f"{b.name} wins"
            else:
                final = "draw"
            result = {"result": final, "turns": turns, "pokemon_a":{"name":a.name,"hp":a.cur_hp}, "pokemon_b":{"name":b.name,"hp":b.cur_hp}}
        # produce structured output
        out = {
            "pokemon_a": {"name": a.name, "level": a.level, "hp": a.cur_hp, "max_hp": a.max_hp},
            "pokemon_b": {"name": b.name, "level": b.level, "hp": b.cur_hp, "max_hp": b.max_hp},
            "log": log,
            "result": result["result"],
            "turns": result["turns"]
        }
        return out
