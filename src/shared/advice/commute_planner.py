"""Pick the train that gets to school on time, with room to cycle from the station."""

from datetime import datetime, timedelta

from src.shared.constants.commute import CYCLING_BUFFER
from src.shared.models.calendar import CalendarEvent
from src.shared.models.commute import CommutePlan, TrainConnection

BACKUP_TRAIN_COUNT = 1
COMPARABLE_DEPARTURE_WINDOW = timedelta(minutes=10)


def calculate_target_arrival(first_lesson: CalendarEvent) -> datetime:
    return first_lesson.start - CYCLING_BUFFER


def plan_commute(first_lesson: CalendarEvent, connections: list[TrainConnection]) -> CommutePlan:
    """Recommend the best on-time train, followed by the latest-leaving backups."""
    target_arrival = calculate_target_arrival(first_lesson)
    on_time_trains = [
        connection
        for connection in connections
        if not connection.is_canceled and connection.arrival.expected_time <= target_arrival
    ]
    return CommutePlan(
        first_lesson_start=first_lesson.start,
        target_arrival=target_arrival,
        trains=_rank_trains(on_time_trains),
    )


def _rank_trains(on_time_trains: list[TrainConnection]) -> list[TrainConnection]:
    if not on_time_trains:
        return []
    recommended = _choose_recommended_train(on_time_trains)
    backups = sorted(
        (train for train in on_time_trains if train is not recommended),
        key=lambda train: train.departure.expected_time,
        reverse=True,
    )
    return [recommended, *backups[:BACKUP_TRAIN_COUNT]]


def _choose_recommended_train(on_time_trains: list[TrainConnection]) -> TrainConnection:
    """Among the trains leaving close to the last one, prefer fewer transfers, then arriving first."""
    latest_departure = max(train.departure.expected_time for train in on_time_trains)
    comparable_trains = [
        train
        for train in on_time_trains
        if train.departure.expected_time >= latest_departure - COMPARABLE_DEPARTURE_WINDOW
    ]
    return min(comparable_trains, key=lambda train: (train.transfers, train.arrival.expected_time))
