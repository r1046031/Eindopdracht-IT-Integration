import pytest

from src.shared.errors import (
    BriefingError,
    ExternalServiceError,
    MissingSettingError,
    PayloadValidationError,
)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ExternalServiceError("Weather", "HTTP 503", 3), "HTTP 503 after 3 attempts"),
        (ExternalServiceError("Weather", "HTTP 404"), "HTTP 404 after 1 attempt"),
        (PayloadValidationError("Weather", "bad"), "the service sent an unexpected answer"),
        (MissingSettingError("WEATHERAPI_KEY"), "the setting WEATHERAPI_KEY is missing"),
        (BriefingError("raw text"), "something unexpected went wrong"),
    ],
)
def test_public_reason_is_short_and_clear(error, expected):
    assert error.public_reason == expected


@pytest.mark.parametrize(
    "error",
    [
        ExternalServiceError("Weather", "GraphQL error", log_details="dummy-secret"),
        PayloadValidationError("Weather", "dummy-secret"),
        BriefingError("dummy-secret"),
    ],
)
def test_raw_details_reach_the_logs_but_not_the_public_reason(error):
    assert "dummy-secret" in str(error)
    assert "dummy-secret" not in error.public_reason
