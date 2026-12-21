"""iRail adapter: returns NMBS train connections between two stations and network disturbances."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

import httpx
from pydantic import BaseModel, ValidationError

from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.commute import (
    DisturbanceKind,
    TrainConnection,
    TrainDisturbance,
    TrainStop,
)

IRAIL_BASE_URL = "https://api.irail.be"
IRAIL_DATE_FORMAT = "%d%m%y"
IRAIL_TIME_FORMAT = "%H%M"
CONNECTION_RESULT_COUNT = 6
CANCELED_FLAG = 1
IRAIL_DISTURBANCE_KINDS = {
    "disturbance": DisturbanceKind.DISTURBANCE,
    "planned": DisturbanceKind.PLANNED_WORK,
}


@dataclass(frozen=True)
class NmbsClientSettings:
    base_url: str = IRAIL_BASE_URL
    retry_policy: RetryPolicy = RetryPolicy()


class NmbsClient:
    def __init__(self, http_client: httpx.Client, settings: NmbsClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_connections_arriving_by(
        self, origin: str, destination: str, arrive_by: datetime
    ) -> list[TrainConnection]:
        operation = f"iRail connections {origin} to {destination}"
        local_arrival = arrive_by.astimezone(LOCAL_TIMEZONE)
        response = send_with_retry(
            lambda: self._http_client.get(
                f"{self._settings.base_url}/connections/",
                params={
                    "from": origin,
                    "to": destination,
                    "date": local_arrival.strftime(IRAIL_DATE_FORMAT),
                    "time": local_arrival.strftime(IRAIL_TIME_FORMAT),
                    "timesel": "arrival",
                    "format": "json",
                    "lang": "en",
                    "results": CONNECTION_RESULT_COUNT,
                },
            ),
            operation,
            self._settings.retry_policy,
        )
        try:
            payload = _ConnectionsResponse.model_validate_json(response.content)
        except ValidationError as error:
            raise PayloadValidationError(operation, str(error)) from error
        return [_to_connection(connection) for connection in payload.connection]

    def fetch_disturbances(self) -> list[TrainDisturbance]:
        operation = "iRail disturbances"
        response = send_with_retry(
            lambda: self._http_client.get(
                f"{self._settings.base_url}/disturbances/",
                params={"format": "json", "lang": "en"},
            ),
            operation,
            self._settings.retry_policy,
        )
        try:
            payload = _DisturbancesResponse.model_validate_json(response.content)
        except ValidationError as error:
            raise PayloadValidationError(operation, str(error)) from error
        return [_to_disturbance(disturbance) for disturbance in payload.disturbance]


class _VehicleInfo(BaseModel):
    shortname: str


class _Stop(BaseModel):
    station: str
    time: int
    delay: int = 0
    platform: str = ""
    canceled: int = 0


class _DepartureStop(_Stop):
    vehicleinfo: _VehicleInfo


class _Vias(BaseModel):
    number: int = 0


class _Connection(BaseModel):
    departure: _DepartureStop
    arrival: _Stop
    vias: _Vias = _Vias()


class _ConnectionsResponse(BaseModel):
    connection: list[_Connection] = []


class _Disturbance(BaseModel):
    title: str
    description: str = ""
    type: Literal["disturbance", "planned"]
    timestamp: int
    link: str = ""


class _DisturbancesResponse(BaseModel):
    disturbance: list[_Disturbance] = []


def _to_connection(connection: _Connection) -> TrainConnection:
    return TrainConnection(
        departure=_to_train_stop(connection.departure),
        arrival=_to_train_stop(connection.arrival),
        train_name=connection.departure.vehicleinfo.shortname,
        transfers=connection.vias.number,
    )


def _to_train_stop(stop: _Stop) -> TrainStop:
    return TrainStop(
        station=stop.station,
        scheduled_time=datetime.fromtimestamp(stop.time, LOCAL_TIMEZONE),
        delay=timedelta(seconds=stop.delay),
        platform=stop.platform,
        is_canceled=stop.canceled == CANCELED_FLAG,
    )


def _to_disturbance(disturbance: _Disturbance) -> TrainDisturbance:
    return TrainDisturbance(
        title=disturbance.title,
        description=disturbance.description,
        kind=IRAIL_DISTURBANCE_KINDS[disturbance.type],
        published_at=datetime.fromtimestamp(disturbance.timestamp, LOCAL_TIMEZONE),
        link=disturbance.link,
    )
