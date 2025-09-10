"""
PokemonResource

Provides functions to fetch Pokemon info from PokeAPI with an optional local cache.

Endpoints used:
- https://pokeapi.co/api/v2/pokemon/{name}
- https://pokeapi.co/api/v2/pokemon-species/{id}
- evolution-chain extracted from species endpoint

This module exposes `PokemonResource` class with `get_pokemon(name_or_id, fields, limit_moves)`.
"""

from typing import Optional, Dict, Any, List
import requests
import os
import json
from urllib.parse import urljoin

POKEAPI_BASE = "https://pokeapi.co/api/v2/"
POKEMON_ENDPOINT = urljoin(POKEAPI_BASE, "pokemon/")
SPECIES_ENDPOINT = urljoin(POKEAPI_BASE, "pokemon-species/")

DATA_CACHE_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "cache.json")

class PokemonResource:
    def __init__(self, use_cache: bool = False, cache_path: Optional[str] = None):
        self.use_cache = use_cache
        if cache_path:
            self.cache_path = cache_path
        else:
            self.cache_path = DATA_CACHE_PATH
        self._cache = {}
        if os.path.exists(self.cache_path):
            try:
                with open(self.cache_path, "r", encoding="utf-8") as f:
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}

    def _fetch(self, name_or_id: str) -> dict:
        key = str(name_or_id).lower()
        if self.use_cache and key in self._cache:
            return self._cache[key]
        # fetch from API
        r = requests.get(POKEMON_ENDPOINT + str(name_or_id).lower(), timeout=10)
        if r.status_code == 404:
            raise ValueError(f"Pokémon '{name_or_id}' not found.")
        r.raise_for_status()
        return r.json()

    def _fetch_species(self, id_or_name: str) -> dict:
        r = requests.get(SPECIES_ENDPOINT + str(id_or_name).lower(), timeout=10)
        r.raise_for_status()
        return r.json()

    def _extract_base_stats(self, pokemon_json: dict) -> Dict[str,int]:
        stats = {}
        for stat in pokemon_json.get("stats", []):
            name = stat["stat"]["name"]
            value = stat["base_stat"]
            mapping = {
                "hp": "hp",
                "attack": "attack",
                "defense": "defense",
                "special-attack": "sp_attack",
                "special-defense": "sp_defense",
                "speed": "speed"
            }
            stats[mapping.get(name, name)] = value
        return stats

    def _extract_moves(self, pokemon_json: dict, limit: int = 100) -> List[Dict]:
        moves = []
        for m in pokemon_json.get("moves", [])[:limit]:
            move_name = m["move"]["name"]
            moves.append({
                "name": move_name,
                "type": None,
                "category": None,
                "pp": None,
                "power": None,
                "accuracy": None,
                "effect_text": None
            })
        return moves

    def _get_evolution_chain(self, species_json: dict) -> Optional[Dict]:
        evo_url = species_json.get("evolution_chain", {}).get("url")
        if not evo_url:
            return None
        r = requests.get(evo_url, timeout=10)
        r.raise_for_status()
        evo_json = r.json()
        chain = []
        node = evo_json.get("chain", {})
        def traverse(n):
            if not n:
                return
            species = n.get("species", {}).get("name")
            evolves_to = n.get("evolves_to", [])
            conditions = []
            for evo in evolves_to:
                for detail in evo.get("evolution_details", []):
                    cond = {}
                    for k,v in detail.items():
                        if v:
                            cond[k] = v
                    conditions.append(cond)
            chain.append({"name": species, "evolves_to": [c.get("species",{}).get("name") for c in n.get("evolves_to",[])] or [], "conditions": conditions})
            for child in n.get("evolves_to", []):
                traverse(child)
        traverse(node)
        return {"chain": chain}

    def get_pokemon(self, name_or_id: str, fields: Optional[List[str]] = None, limit_moves: int = 20) -> Dict[str,Any]:
        """
        Return JSON with fields:
        id, name, national_number, base_stats, types, abilities, moves, evolution_chain, sprite_url
        """
        pj = self._fetch(name_or_id)
        species = self._fetch_species(pj.get("species", {}).get("name") or pj.get("id"))
        out = {}
        out["id"] = pj.get("id")
        out["name"] = pj.get("name")
        out["national_number"] = f"#{pj.get('id'):03d}"
        fields = fields or ["base_stats","types","abilities","moves","evolution_chain","sprite_url"]
        if "base_stats" in fields:
            out["base_stats"] = self._extract_base_stats(pj)
        if "types" in fields:
            types = [t["type"]["name"].capitalize() for t in pj.get("types", [])]
            out["types"] = types
        if "abilities" in fields:
            abs = []
            for a in pj.get("abilities", []):
                abs.append({"name": a["ability"]["name"], "effect": None})
            out["abilities"] = abs
        if "moves" in fields:
            out["moves"] = self._extract_moves(pj, limit=limit_moves)
        if "evolution_chain" in fields:
            out["evolution_chain"] = self._get_evolution_chain(species)
        if "sprite_url" in fields:
            sprite = pj.get("sprites", {}).get("other", {}).get("official-artwork", {}).get("front_default") or pj.get("sprites", {}).get("front_default")
            out["sprite_url"] = sprite
        return out
