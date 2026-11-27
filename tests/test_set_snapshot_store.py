import pytest

from src.shared.errors import PayloadValidationError
from src.shared.set_snapshot_store import JsonFileSetSnapshotStore


def test_missing_file_means_first_run(tmp_path):
    store = JsonFileSetSnapshotStore(tmp_path / "state" / "tcg_sets.json")

    assert store.load_seen_set_ids() is None


def test_saved_set_ids_are_loaded_back(tmp_path):
    store = JsonFileSetSnapshotStore(tmp_path / "state" / "tcg_sets.json")

    store.save_seen_set_ids(frozenset({"me06", "base1"}))

    assert store.load_seen_set_ids() == frozenset({"me06", "base1"})


def test_unreadable_file_raises(tmp_path):
    snapshot_path = tmp_path / "tcg_sets.json"
    snapshot_path.write_text("not json", encoding="utf-8")

    with pytest.raises(PayloadValidationError, match="snapshot"):
        JsonFileSetSnapshotStore(snapshot_path).load_seen_set_ids()
