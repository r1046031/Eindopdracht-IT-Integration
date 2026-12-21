"""Keep only the network disturbances that touch the daily commute."""

import re
from collections.abc import Iterable

from src.shared.models.commute import TrainDisturbance


def select_commute_disturbances(
    disturbances: list[TrainDisturbance], station_names: Iterable[str]
) -> list[TrainDisturbance]:
    """Disturbances whose title or description names a commute station, in feed order."""
    station_pattern = _whole_word_pattern(station_names)
    return [
        disturbance
        for disturbance in disturbances
        if station_pattern.search(disturbance.title) or station_pattern.search(disturbance.description)
    ]


def _whole_word_pattern(words: Iterable[str]) -> re.Pattern[str]:
    alternatives = "|".join(re.escape(word) for word in words)
    return re.compile(rf"\b(?:{alternatives})\b", re.IGNORECASE)
