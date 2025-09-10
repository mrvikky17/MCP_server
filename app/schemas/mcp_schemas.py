"""
Static JSON schema info for MCP discovery endpoint.
This is a concise representation so LLMs can programmatically understand endpoints.
"""

CAPABILITIES_SCHEMA = {
  "capabilities": [
    {
      "id": "pokemon_data_resource",
      "type": "resource",
      "name": "Pokémon Data Resource",
      "description": "Read-only resource exposing Pokémon data (stats, types, abilities, moves, evolutions).",
      "entrypoints": [
        {
          "url": "/mcp/resource/pokemon/{name_or_id}",
          "method": "GET",
          "input_schema": {"path": {"name_or_id": "string"}},
          "output_schema": "See app/schemas/pokemon_models.PokemonModel"
        },
        {
          "url": "/mcp/resource/pokemon/query",
          "method": "POST",
          "input_schema": {
            "pokemon": "string",
            "fields": ["base_stats","types","abilities","moves","evolution_chain","sprite_url"],
            "limit_moves": "int (optional)"
          },
          "output_schema": "See app/schemas/pokemon_models.PokemonModel"
        }
      ]
    },
    {
      "id": "battle_simulation_tool",
      "type": "tool",
      "name": "Battle Simulation Tool",
      "description": "Simulate deterministic battle between two Pokémon and return a turn-by-turn log and winner.",
      "entrypoints": [
        {
          "url": "/mcp/tool/simulate_battle",
          "method": "POST",
          "input_schema": {
            "pokemon_a": {"name":"string","level":"int","item":"string|null","ability":"string|null","moves":["string"]},
            "pokemon_b": {"name":"string","level":"int","item":"string|null","ability":"string|null","moves":["string"]},
            "seed": "int",
            "max_turns": "int"
          },
          "output_schema": {
            "pokemon_a": "object",
            "pokemon_b": "object",
            "log": ["events..."],
            "result": "winner or draw",
            "turns": "int"
          }
        }
      ]
    }
  ]
}
