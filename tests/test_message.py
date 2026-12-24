from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.shared.models.message import BriefingFailure, BriefingMessage, BriefingStep
from tests.conftest import TEST_DAY

RUN_TIME = datetime(2026, 11, 30, 5, 45, tzinfo=timezone.utc)
BRIEFING_KEY = "briefings/2026-11-30/054500.json"
FAILURE = BriefingFailure(step=BriefingStep.GATHERING_DATA, reason="RuntimeError")


@pytest.mark.parametrize("content", [{"briefing_key": BRIEFING_KEY}, {"failure": FAILURE}])
def test_message_survives_the_trip_through_json(content):
    message = BriefingMessage(day=TEST_DAY, run_time=RUN_TIME, **content)

    assert BriefingMessage.model_validate_json(message.model_dump_json()) == message


@pytest.mark.parametrize("content", [{}, {"briefing_key": BRIEFING_KEY, "failure": FAILURE}])
def test_message_needs_exactly_one_of_briefing_and_failure(content):
    with pytest.raises(ValidationError, match="either a briefing key or a failure"):
        BriefingMessage(day=TEST_DAY, run_time=RUN_TIME, **content)


def test_message_refuses_other_data():
    with pytest.raises(ValidationError, match="calendar"):
        BriefingMessage(day=TEST_DAY, run_time=RUN_TIME, briefing_key=BRIEFING_KEY, calendar=[])
