"""Local file storage outside any public/executable directory.

Files are addressed only by server-generated keys (`<uuid>.pdf`), never by user input.
"""

import re
import uuid
from pathlib import Path

from app.core.config import get_settings

_KEY_PATTERN = re.compile(r"^[0-9a-f-]{36}\.pdf$")


def _path_for(key: str) -> Path:
    if not _KEY_PATTERN.match(key):
        raise ValueError("Invalid storage key")
    return get_settings().storage_dir / key


def save_file(document_id: uuid.UUID, data: bytes) -> str:
    key = f"{document_id}.pdf"
    path = _path_for(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return key


def file_path(key: str) -> Path:
    return _path_for(key)


def delete_file(key: str) -> None:
    _path_for(key).unlink(missing_ok=True)
