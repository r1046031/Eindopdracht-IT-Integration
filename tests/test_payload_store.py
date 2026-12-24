from datetime import datetime, timedelta, timezone

import pytest

from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.shared.blob_storage import BlobStorage
from src.shared.errors import PayloadValidationError
from src.shared.models.source import SourceName
from src.shared.payload_store import PayloadStore
from tests.conftest import TEST_DAY
from tests.fake_container import FakeContainer
from tests.test_html_email_formatter import make_briefing

RUN_TIME = datetime(2026, 11, 30, 5, 45, 1, tzinfo=timezone.utc)
BRIEFING_KEY = "briefings/2026-11-30/054501.json"
EMAIL_KEY = "emails/2026-11-30/054501.html"


@pytest.fixture
def container() -> FakeContainer:
    return FakeContainer()


@pytest.fixture
def store(container) -> PayloadStore:
    return PayloadStore(BlobStorage(container))


def test_briefing_is_saved_as_json_under_a_timestamped_key(store, container):
    key = store.save_briefing(make_briefing(), RUN_TIME)

    assert key == BRIEFING_KEY
    assert container.media_types[key].startswith("application/json")


def test_key_uses_utc_whatever_the_time_zone_of_the_run(store):
    local_run_time = RUN_TIME.astimezone(timezone(timedelta(hours=1)))

    assert store.save_briefing(make_briefing(), local_run_time) == BRIEFING_KEY


def test_loaded_briefing_gives_the_same_email(store):
    briefing = make_briefing(failures={SourceName.CAT_OF_THE_DAY: "HTTP 503 after 3 attempts"})

    loaded = store.load_briefing(store.save_briefing(briefing, RUN_TIME))

    assert loaded == briefing
    assert HtmlEmailFormatter().format(loaded) == HtmlEmailFormatter().format(briefing)


def test_missing_briefing_raises(store):
    with pytest.raises(PayloadValidationError, match="nothing under"):
        store.load_briefing(BRIEFING_KEY)


def test_invalid_briefing_raises_without_quoting_its_data(store, container):
    container.blobs[BRIEFING_KEY] = b'{"calendar": "dummy private event"}'

    with pytest.raises(PayloadValidationError) as raised:
        store.load_briefing(BRIEFING_KEY)

    assert "dummy" not in str(raised.value)
    assert raised.value.__context__ is None


def test_email_exists_only_after_it_was_saved(store, container):
    assert not store.has_email(TEST_DAY, RUN_TIME)

    store.save_email("<p>Hello</p>", TEST_DAY, RUN_TIME)

    assert store.has_email(TEST_DAY, RUN_TIME)
    assert container.blobs[EMAIL_KEY] == b"<p>Hello</p>"
    assert container.media_types[EMAIL_KEY].startswith("text/html")
