
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class FileMetadata:
    name: str
    extension: str
    path: str
    size_bytes: int
    modified_at: datetime
    accessed_at: datetime
    created_at: datetime | None
    metadata_changed_at: datetime | None


def get_file_metadata(file_path: Path) -> FileMetadata:
    """Retrieve basic metadata for an individual file."""

    if not file_path.is_file():
        raise ValueError("The specified path is not a file.")

    stat_result = file_path.stat()

    created_at = None
    metadata_changed_at = None

    # Windows uses st_ctime for file creation time.
    if os.name == "nt":
        created_at = datetime.fromtimestamp(stat_result.st_ctime)

    else:
        # Some Unix-like systems expose a separate birth time.
        birth_time = getattr(stat_result, "st_birthtime", None)

        if birth_time is not None:
            created_at = datetime.fromtimestamp(birth_time)
        else:
            # On Unix-like systems, st_ctime is metadata change time.
            metadata_changed_at = datetime.fromtimestamp(
                stat_result.st_ctime
            )

    return FileMetadata(
        name=file_path.name,
        extension=file_path.suffix,
        path=str(file_path.resolve()),
        size_bytes=stat_result.st_size,
        modified_at=datetime.fromtimestamp(stat_result.st_mtime),
        accessed_at=datetime.fromtimestamp(stat_result.st_atime),
        created_at=created_at,
        metadata_changed_at=metadata_changed_at,
    )
