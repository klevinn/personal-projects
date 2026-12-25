
import hashlib
from pathlib import Path


def calculate_file_hash(
    file_path: Path,
    algorithm: str = "sha256",
    chunk_size: int = 65536
) -> str:
    """Calculate a file hash without loading the entire file into memory."""

    if not file_path.is_file():
        raise ValueError("The specified path is not a file.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    try:
        hasher = hashlib.new(algorithm)
    except ValueError as error:
        raise ValueError(
            f"Unsupported hashing algorithm: {algorithm}"
        ) from error

    with file_path.open("rb") as file:
        while chunk := file.read(chunk_size):
            hasher.update(chunk)

    return hasher.hexdigest()


def compare_files(
    first_file: Path,
    second_file: Path,
    algorithm: str = "sha256"
) -> bool:
    """Compare two files using their calculated hashes."""

    first_hash = calculate_file_hash(first_file, algorithm)
    second_hash = calculate_file_hash(second_file, algorithm)

    return first_hash == second_hash
