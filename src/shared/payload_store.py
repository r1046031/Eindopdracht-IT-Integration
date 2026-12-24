"""Keep the briefing of each run, and the e-mail made from it, in Blob Storage."""

from datetime import date, datetime, timezone

from pydantic import ValidationError

from src.shared.blob_storage import BlobStorage
from src.shared.errors import PayloadValidationError
from src.shared.models.briefing import DailyBriefing

READ_OPERATION = "Reading the stored briefing"
JSON_MEDIA_TYPE = "application/json"
HTML_MEDIA_TYPE = "text/html"


class PayloadStore:
    def __init__(self, storage: BlobStorage) -> None:
        self._storage = storage

    def save_briefing(self, briefing: DailyBriefing, run_time: datetime) -> str:
        """Store the briefing as JSON and return the key it can be loaded with."""
        key = f"briefings/{_describe_run(briefing.day, run_time)}.json"
        self._storage.write_text(key, briefing.model_dump_json(indent=2), JSON_MEDIA_TYPE)
        return key

    def load_briefing(self, key: str) -> DailyBriefing:
        text = self._storage.read_text(key)
        if text is None:
            raise PayloadValidationError(READ_OPERATION, f"there is nothing under {key}")
        try:
            return DailyBriefing.model_validate_json(text)
        except ValidationError as error:
            reason = f"{error.error_count()} field(s) under {key} are not valid"
        # Raised outside the except block, because the original error quotes calendar data.
        raise PayloadValidationError(READ_OPERATION, reason)

    def save_email(self, html: str, day: date, run_time: datetime) -> None:
        self._storage.write_text(_make_email_key(day, run_time), html, HTML_MEDIA_TYPE)

    def has_email(self, day: date, run_time: datetime) -> bool:
        return self._storage.has(_make_email_key(day, run_time))


def _make_email_key(day: date, run_time: datetime) -> str:
    return f"emails/{_describe_run(day, run_time)}.html"


def _describe_run(day: date, run_time: datetime) -> str:
    """The day of the briefing and the UTC time it was made, for example 2026-12-24/054500."""
    return f"{day.isoformat()}/{run_time.astimezone(timezone.utc):%H%M%S}"
