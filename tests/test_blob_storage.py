import pytest
from azure.core.exceptions import ServiceRequestError

from src.shared.blob_storage import BlobStorage
from src.shared.errors import ExternalServiceError
from tests.fake_container import BrokenContainer, FakeContainer


def test_written_text_is_read_back():
    container = FakeContainer()
    storage = BlobStorage(container)

    storage.write_text("notes/day.txt", "Brugge ☀️", "text/plain")

    assert storage.read_text("notes/day.txt") == "Brugge ☀️"
    assert container.media_types["notes/day.txt"] == "text/plain; charset=utf-8"


def test_missing_text_is_none():
    assert BlobStorage(FakeContainer()).read_text("missing.txt") is None


def test_has_tells_whether_a_key_exists():
    storage = BlobStorage(FakeContainer())
    storage.write_text("a.txt", "", "text/plain")

    assert storage.has("a.txt")
    assert not storage.has("b.txt")


@pytest.mark.parametrize(
    "use_storage",
    [
        lambda storage: storage.read_text("a.txt"),
        lambda storage: storage.write_text("a.txt", "", "text/plain"),
        lambda storage: storage.has("a.txt"),
    ],
)
def test_azure_error_becomes_a_briefing_error_without_its_text(use_storage):
    storage = BlobStorage(BrokenContainer(ServiceRequestError("dummy-account not found")))

    with pytest.raises(ExternalServiceError) as raised:
        use_storage(storage)

    assert raised.value.reason == "ServiceRequestError"
    assert "dummy-account" not in str(raised.value)
