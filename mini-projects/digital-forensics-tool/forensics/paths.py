
from pathlib import Path


def validate_file_path(raw_path: str) -> Path:
    """Validate a user-supplied path and return it as a Path object."""

    cleaned_path = raw_path.strip()

    if not cleaned_path:
        raise ValueError("File path cannot be empty.")

    # Allow paths copied with surrounding quotation marks.
    if (
        len(cleaned_path) >= 2
        and cleaned_path[0] == '"'
        and cleaned_path[-1] == '"'
    ):
        cleaned_path = cleaned_path[1:-1]

    file_path = Path(cleaned_path).expanduser()

    if not file_path.exists():
        raise ValueError("The specified path does not exist.")

    if not file_path.is_file():
        raise ValueError("The specified path is not a file.")

    return file_path
