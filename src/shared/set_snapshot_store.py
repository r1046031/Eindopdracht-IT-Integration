"""Remember which Pokémon set IDs were seen, so tomorrow's briefing can spot new ones.

The local commands use a JSON file; the fetcher in Azure uses Blob Storage, because files in a
Function App are not kept.
"""

import json
from pathlib import Path
from typing import Protocol

from src.shared.blob_storage import JSON_MEDIA_TYPE, BlobStorage
from src.shared.errors import PayloadValidationError

SET_IDS_KEY = "set_ids"
SNAPSHOT_KEY = "state/tcg_sets.json"
READ_OPERATION = "Set snapshot read"


class SetSnapshotStore(Protocol):
    def load_seen_set_ids(self) -> frozenset[str] | None:
        """The saved set IDs, or None before the very first run."""
        ...

    def save_seen_set_ids(self, set_ids: frozenset[str]) -> None: ...


class JsonFileSetSnapshotStore:
    def __init__(self, snapshot_path: Path) -> None:
        self._snapshot_path = snapshot_path

    def load_seen_set_ids(self) -> frozenset[str] | None:
        if not self._snapshot_path.exists():
            return None
        return _parse_set_ids(self._snapshot_path.read_text(encoding="utf-8"))

    def save_seen_set_ids(self, set_ids: frozenset[str]) -> None:
        self._snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        self._snapshot_path.write_text(_write_as_json(set_ids), encoding="utf-8")


class BlobSetSnapshotStore:
    def __init__(self, storage: BlobStorage) -> None:
        self._storage = storage

    def load_seen_set_ids(self) -> frozenset[str] | None:
        text = self._storage.read_text(SNAPSHOT_KEY)
        return None if text is None else _parse_set_ids(text)

    def save_seen_set_ids(self, set_ids: frozenset[str]) -> None:
        self._storage.write_text(SNAPSHOT_KEY, _write_as_json(set_ids), JSON_MEDIA_TYPE)


def _parse_set_ids(text: str) -> frozenset[str]:
    try:
        set_ids = json.loads(text)[SET_IDS_KEY]
    except (ValueError, KeyError, TypeError) as error:
        raise PayloadValidationError(READ_OPERATION, "the snapshot is unreadable") from error
    return frozenset(str(set_id) for set_id in set_ids)


def _write_as_json(set_ids: frozenset[str]) -> str:
    return json.dumps({SET_IDS_KEY: sorted(set_ids)}, indent=2)
