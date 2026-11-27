from datetime import date

from pydantic import BaseModel, ConfigDict

from src.shared.models.advice import ClothingAdvice, RainPeriod
from src.shared.models.commute import CommutePlan
from src.shared.models.schedule import Lesson
from src.shared.models.weather import WeatherForecast


class DailyBriefing(BaseModel):
    """Everything the morning mail shows. A section is None when its source failed."""

    model_config = ConfigDict(frozen=True)

    day: date
    forecasts: list[WeatherForecast]
    rain_periods: list[RainPeriod]
    clothing: ClothingAdvice | None
    lessons: list[Lesson] | None
    commute: CommutePlan | None
    warnings: list[str]
