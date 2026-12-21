from datetime import datetime, timedelta
from enum import Enum

from pydantic import BaseModel, ConfigDict


class TrainStop(BaseModel):
    model_config = ConfigDict(frozen=True)

    station: str
    scheduled_time: datetime
    delay: timedelta = timedelta(0)
    platform: str = ""
    is_canceled: bool = False

    @property
    def expected_time(self) -> datetime:
        return self.scheduled_time + self.delay


class TrainConnection(BaseModel):
    model_config = ConfigDict(frozen=True)

    departure: TrainStop
    arrival: TrainStop
    train_name: str
    transfers: int = 0

    @property
    def is_canceled(self) -> bool:
        return self.departure.is_canceled or self.arrival.is_canceled


class DisturbanceKind(str, Enum):
    DISTURBANCE = "Disturbance"
    PLANNED_WORK = "Planned work"


class TrainDisturbance(BaseModel):
    """A disruption on the NMBS network, such as works, a signal failure or a strike."""

    model_config = ConfigDict(frozen=True)

    title: str
    description: str
    kind: DisturbanceKind
    published_at: datetime
    link: str


class CommutePlan(BaseModel):
    """Trains to reach school on time, the recommended train first and backups after it."""

    model_config = ConfigDict(frozen=True)

    first_lesson_start: datetime
    target_arrival: datetime
    trains: list[TrainConnection]
    disturbances: list[TrainDisturbance] = []
