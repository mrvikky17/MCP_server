from pydantic import BaseModel
from typing import List, Optional, Dict

class AbilityModel(BaseModel):
    name: str
    effect: Optional[str] = None

class MoveModel(BaseModel):
    name: str
    type: str
    category: str  
    pp: Optional[int] = None
    power: Optional[int] = None
    accuracy: Optional[int] = None
    effect_text: Optional[str] = None

class PokemonModel(BaseModel):
    id: int
    name: str
    national_number: Optional[str]
    base_stats: Dict[str,int]
    types: List[str]
    abilities: List[AbilityModel]
    moves: List[MoveModel]
    evolution_chain: Optional[Dict] = None
    sprite_url: Optional[str] = None
