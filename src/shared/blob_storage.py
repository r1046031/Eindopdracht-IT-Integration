"""Read and write text files in one Blob Storage container.

The Azure package retries temporary problems itself, so there is no retry here.
"""

from azure.core.exceptions import ResourceNotFoundError
from azure.storage.blob import ContainerClient, ContentSettings

from src.shared.azure_errors import translate_azure_errors

ENCODING = "utf-8"
JSON_MEDIA_TYPE = "application/json"
HTML_MEDIA_TYPE = "text/html"


class BlobStorage:
    def __init__(self, container: ContainerClient) -> None:
        self._container = container

    def read_text(self, key: str) -> str | None:
        """The text stored under this key, or None when there is nothing."""
        with translate_azure_errors(f"Reading {key}"):
            try:
                return self._container.download_blob(key, encoding=ENCODING).readall()
            except ResourceNotFoundError:
                return None

    def write_text(self, key: str, text: str, media_type: str) -> None:
        """Store the text, replacing what was there."""
        content_settings = ContentSettings(content_type=f"{media_type}; charset={ENCODING}")
        with translate_azure_errors(f"Writing {key}"):
            self._container.upload_blob(
                key, text.encode(ENCODING), overwrite=True, content_settings=content_settings
            )

    def has(self, key: str) -> bool:
        with translate_azure_errors(f"Looking for {key}"):
            return self._container.get_blob_client(key).exists()
