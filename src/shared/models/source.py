from enum import Enum

from src.shared.constants.weather import HOME_LOCATION, SCHOOL_LOCATION
from src.shared.models.calendar import CalendarLabel


class SourceName(str, Enum):
    """Every source the briefing loads, named the way the mail names it when it fails."""

    HOME_WEATHER = f"Weather for {HOME_LOCATION}"
    SCHOOL_WEATHER = f"Weather for {SCHOOL_LOCATION}"
    SCHOOL_CALENDAR = "School calendar"
    SCHOOL_EXTRA_CALENDAR = "School extra calendar"
    PRIVATE_CALENDAR = "Private calendar"
    TRAIN_CONNECTIONS = "Train connections"
    TRAIN_DISTURBANCES = "Train disturbances"
    BELGIAN_NEWS = "Belgian news"
    TECH_NEWS = "Tech news"
    THEME_PARK_NEWS = "Theme park news"
    POKEMON_SETS = "Pokémon sets"
    CARD_PRICES = "Cardmarket prices"
    CAT_OF_THE_DAY = "Cat of the day"


CALENDAR_SOURCES = {
    CalendarLabel.SCHOOL: SourceName.SCHOOL_CALENDAR,
    CalendarLabel.SCHOOL_EXTRA: SourceName.SCHOOL_EXTRA_CALENDAR,
    CalendarLabel.PRIVATE: SourceName.PRIVATE_CALENDAR,
}
