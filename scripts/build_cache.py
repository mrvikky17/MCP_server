

"""
Build a simple JSON cache by prefetching Pokemon data from PokeAPI.
Write to data/cache.json.

Usage:
    python scripts/build_cache.py --pokemon charizard pikachu
"""

import argparse
import json
import os
import time
from typing import List
import requests

API_BASE = "https://pokeapi.co/api/v2/pokemon/"

def fetch_pokemon(name: str) -> dict:
    r = requests.get(API_BASE + str(name).lower(), timeout=10)
    r.raise_for_status()
    return r.json()

def build_cache(names: List[str], out_path="data/cache.json"):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cache = {}
    for n in names:
        try:
            print("Fetching", n)
            cache[n.lower()] = fetch_pokemon(n)
            time.sleep(0.2)
        except Exception as e:
            print("Failed", n, e)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)
    print("Cache written to", out_path)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pokemon", nargs="+", required=True)
    parser.add_argument("--out", default="data/cache.json")
    args = parser.parse_args()
    build_cache(args.pokemon, args.out)
