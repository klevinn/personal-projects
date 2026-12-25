
from pathlib import Path


def validate_file_path(raw_path: str) -> Path:
    """Validate a user-supplied path and return it as a Path object."""

    if not isinstance(raw_path, str):
        raise ValueError("File path must be text.")

    cleaned_path = raw_path.strip()

    if not cleaned_path:
        raise ValueError("File path cannot be empty.")

    if (
        len(cleaned_path) >= 2
        and cleaned_path[0] == cleaned_path[-1]
        and cleaned_path[0] in {'"', "'"}
    ):
        cleaned_path = cleaned_path[1:-1]

    if not cleaned_path.strip():
        raise ValueError("File path cannot be empty.")

    file_path = Path(cleaned_path).expanduser()

    try:
        exists = file_path.exists()
        is_file = file_path.is_file()
    except OSError as error:
        raise ValueError(f"Unable to access the specified path: {error}") from error

    if not exists:
        raise ValueError("The specified path does not exist.")

    if not is_file:
        raise ValueError("The specified path is not a file.")

    return file_path
