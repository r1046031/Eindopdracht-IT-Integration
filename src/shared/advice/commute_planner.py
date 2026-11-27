"""Pick the train that gets to school on time, with room to cycle from the station."""

from datetime import datetime

from src.shared.constants import CYCLING_BUFFER
from src.shared.models.commute import CommutePlan, TrainConnection
from src.shared.models.schedule import Lesson

BACKUP_TRAIN_COUNT = 1


def calculate_target_arrival(first_lesson: Lesson) -> datetime:
    return first_lesson.start - CYCLING_BUFFER


def plan_commute(first_lesson: Lesson, connections: list[TrainConnection]) -> CommutePlan:
    """Recommend the latest train that is expected on time, followed by an earlier backup."""
    target_arrival = calculate_target_arrival(first_lesson)
    on_time_trains = sorted(
        (
            connection
            for connection in connections
            if not connection.is_canceled and connection.arrival.expected_time <= target_arrival
        ),
        key=lambda connection: connection.arrival.expected_time,
        reverse=True,
    )
    return CommutePlan(
        first_lesson_start=first_lesson.start,
        target_arrival=target_arrival,
        trains=on_time_trains[: 1 + BACKUP_TRAIN_COUNT],
    )
