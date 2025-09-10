from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel
from app.schemas.mcp_schemas import CAPABILITIES_SCHEMA
from app.resources.pokemon_resource import PokemonResource
from app.tools.battle_simulator import BattleSimulator, BattleInputSchema
from typing import Dict

app = FastAPI(title="Pokémon MCP Server", version="0.1.0")

pokemon_resource = PokemonResource()
simulator = BattleSimulator()

@app.get("/.well-known/mcp", response_class=JSONResponse)
@app.get("/mcp/capabilities", response_class=JSONResponse)
def mcp_capabilities():
    """
    MCP discovery endpoint returning both capabilities and their schemas.
    """
    return CAPABILITIES_SCHEMA

@app.get("/mcp/resource/pokemon/{name_or_id}")
def get_pokemon(name_or_id: str):
    try:
        data = pokemon_resource.get_pokemon(name_or_id)
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

class PokemonQuery(BaseModel):
    pokemon: str
    fields: list = []
    limit_moves: int = 20

@app.post("/mcp/resource/pokemon/query")
def query_pokemon(q: PokemonQuery):
    try:
        data = pokemon_resource.get_pokemon(q.pokemon, fields=q.fields, limit_moves=q.limit_moves)
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/mcp/tool/simulate_battle")
def simulate_battle(payload: Dict):
    # Validate input schema via BattleInputSchema pydantic model
    try:
        inp = BattleInputSchema.parse_obj(payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {e}")

    result = simulator.simulate(inp)
    return JSONResponse(result)

@app.get("/mcp/tool/simulate_battle/cli", response_class=PlainTextResponse)
def simulate_demo_cli():
    """
    A simple demo text output (for quick browser view).
    """
    sample = {
      "pokemon_a": {"name":"pikachu","level":50,"item":None,"ability":None,"moves":["thunderbolt","quick-attack","iron-tail","electro-ball"]},
      "pokemon_b": {"name":"charizard","level":50,"item":None,"ability":None,"moves":["flamethrower","air-slash","dragon-claw","roost"]},
      "seed": 42,
      "max_turns": 200
    }
    try:
        inp = BattleInputSchema.parse_obj(sample)
        result = simulator.simulate(inp)
        lines = []
        lines.append(f"Battle: {result['pokemon_a']['name']} vs {result['pokemon_b']['name']}")
        for turn in result["log"]:
            lines.append(str(turn))
        lines.append("Result: " + result["result"])
        return "\n".join(lines)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
