
import hashlib
import os
from pathlib import Path


SUPPORTED_ALGORITHMS = frozenset({"md5", "sha256"})


def _normalize_algorithm(algorithm: str) -> str:
    if not isinstance(algorithm, str):
        raise ValueError("Hashing algorithm must be text.")

    normalized = algorithm.strip().lower()
    if normalized not in SUPPORTED_ALGORITHMS:
        supported = ", ".join(sorted(SUPPORTED_ALGORITHMS))
        raise ValueError(
            f"Unsupported hashing algorithm: {algorithm}. "
            f"Supported algorithms: {supported}"
        )

    return normalized


def calculate_file_hash(
    file_path: Path,
    algorithm: str = "sha256",
    chunk_size: int = 65536,
) -> str:
    """Calculate a file hash without loading the entire file into memory."""

    if not file_path.is_file():
        raise ValueError("The specified path is not a file.")

    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int):
        raise ValueError("Chunk size must be a positive integer.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    normalized_algorithm = _normalize_algorithm(algorithm)
    hasher = hashlib.new(normalized_algorithm)

    try:
        with file_path.open("rb") as file:
            initial_stat = os.fstat(file.fileno())
            while chunk := file.read(chunk_size):
                hasher.update(chunk)
            final_stat = os.fstat(file.fileno())
    except OSError as error:
        raise OSError(f"Unable to read file for hashing: {error}") from error

    if (
        initial_stat.st_size != final_stat.st_size
        or getattr(initial_stat, "st_mtime_ns", initial_stat.st_mtime)
        != getattr(final_stat, "st_mtime_ns", final_stat.st_mtime)
    ):
        raise RuntimeError(
            "The file changed while its hash was being calculated."
        )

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
