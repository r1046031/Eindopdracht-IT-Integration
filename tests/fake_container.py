"""A stand-in for an Azure blob container that keeps everything in memory."""

from types import SimpleNamespace

from azure.core.exceptions import ResourceNotFoundError


class FakeContainer:
    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}
        self.media_types: dict[str, str] = {}

    def upload_blob(self, name, data, *, overwrite, content_settings) -> None:
        assert overwrite, "a second upload to the same key would fail"
        self.blobs[name] = data
        self.media_types[name] = content_settings.content_type

    def download_blob(self, blob, *, encoding):
        if blob not in self.blobs:
            raise ResourceNotFoundError("The specified blob does not exist.")
        return SimpleNamespace(readall=lambda: self.blobs[blob].decode(encoding))

    def get_blob_client(self, blob):
        return SimpleNamespace(exists=lambda: blob in self.blobs)


class BrokenContainer:
    """Raises the given error for every request."""

    def __init__(self, error: Exception) -> None:
        self._error = error

    def _fail(self, *_arguments, **_options):
        raise self._error

    upload_blob = download_blob = get_blob_client = _fail
