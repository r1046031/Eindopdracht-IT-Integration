"""Remember which Pokémon set IDs were seen, so tomorrow's briefing can spot new ones.

The local JSON file is for previewing; a Blob Storage store can implement the same protocol.
"""

import json
from pathlib import Path
from typing import Protocol

from src.shared.errors import PayloadValidationError

SET_IDS_KEY = "set_ids"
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
        try:
            set_ids = json.loads(self._snapshot_path.read_text(encoding="utf-8"))[SET_IDS_KEY]
        except (ValueError, KeyError, TypeError) as error:
            raise PayloadValidationError(READ_OPERATION, "the snapshot file is unreadable") from error
        return frozenset(str(set_id) for set_id in set_ids)

    def save_seen_set_ids(self, set_ids: frozenset[str]) -> None:
        self._snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps({SET_IDS_KEY: sorted(set_ids)}, indent=2)
        self._snapshot_path.write_text(content, encoding="utf-8")
