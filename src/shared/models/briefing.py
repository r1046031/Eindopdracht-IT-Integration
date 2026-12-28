from datetime import date

from pydantic import BaseModel, ConfigDict

from src.shared.models.advice import ClothingAdvice, RainPeriod
from src.shared.models.api_status import ApiStatus
from src.shared.models.calendar import CalendarDay
from src.shared.models.cat import CatPicture
from src.shared.models.card import CardAvailability
from src.shared.models.commute import CommutePlan
from src.shared.models.news import NewsItem
from src.shared.models.source import SourceName
from src.shared.models.tcg import SetReleaseNotice
from src.shared.models.weather import Daylight, HourlyStrip, WeatherForecast


class DailyBriefing(BaseModel):
    """Everything the morning mail shows. A section is None when its source failed.

    Failures holds the reason per failed source, in wording that is safe to show in the mail.
    The My Meal Planner status is always there, because an API that is down is a result to show.
    The weather is for home; school weather only appears as notices where it differs.
    """

    model_config = ConfigDict(frozen=True)

    day: date
    forecast: WeatherForecast | None
    weather_alerts: list[str]
    school_weather_notices: list[str]
    hourly_strip: HourlyStrip | None
    rain_periods: list[RainPeriod]
    clothing: ClothingAdvice | None
    daylight: Daylight | None
    calendar: CalendarDay
    is_commute_needed: bool
    commute: CommutePlan | None
    belgian_news: list[NewsItem] | None
    tech_news: list[NewsItem] | None
    theme_park_news: list[NewsItem] | None
    meal_planner_status: ApiStatus
    set_notices: list[SetReleaseNotice] | None
    card_availability: CardAvailability | None
    cat_of_the_day: CatPicture | None
    failures: dict[SourceName, str]
