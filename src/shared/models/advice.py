from datetime import datetime

from pydantic import BaseModel, ConfigDict


class OutfitAdvice(BaseModel):
    model_config = ConfigDict(frozen=True)

    items: list[str]
    reason: str


class ClothingAdvice(BaseModel):
    model_config = ConfigDict(frozen=True)

    outside: OutfitAdvice
    running: OutfitAdvice


class RainPeriod(BaseModel):
    model_config = ConfigDict(frozen=True)

    location: str
    start: datetime
    end: datetime
    max_chance_percent: int
