import pytest

from src.shared.blob_storage import BlobStorage
from src.shared.errors import PayloadValidationError
from src.shared.set_snapshot_store import (
    SNAPSHOT_KEY,
    BlobSetSnapshotStore,
    JsonFileSetSnapshotStore,
)
from tests.fake_container import FakeContainer


@pytest.fixture(params=["file", "blob"])
def store(request, tmp_path):
    """Both stores have to behave the same."""
    if request.param == "file":
        return JsonFileSetSnapshotStore(tmp_path / "state" / "tcg_sets.json")
    return BlobSetSnapshotStore(BlobStorage(FakeContainer()))


def test_nothing_saved_means_first_run(store):
    assert store.load_seen_set_ids() is None


def test_saved_set_ids_are_loaded_back(store):
    store.save_seen_set_ids(frozenset({"me06", "base1"}))

    assert store.load_seen_set_ids() == frozenset({"me06", "base1"})


def test_saving_again_replaces_the_set_ids(store):
    store.save_seen_set_ids(frozenset({"base1"}))
    store.save_seen_set_ids(frozenset({"base1", "me06"}))

    assert store.load_seen_set_ids() == frozenset({"base1", "me06"})


def test_unreadable_file_raises(tmp_path):
    snapshot_path = tmp_path / "tcg_sets.json"
    snapshot_path.write_text("not json", encoding="utf-8")

    with pytest.raises(PayloadValidationError, match="snapshot"):
        JsonFileSetSnapshotStore(snapshot_path).load_seen_set_ids()


def test_unreadable_blob_raises():
    container = FakeContainer()
    container.blobs[SNAPSHOT_KEY] = b"not json"

    with pytest.raises(PayloadValidationError, match="snapshot"):
        BlobSetSnapshotStore(BlobStorage(container)).load_seen_set_ids()
