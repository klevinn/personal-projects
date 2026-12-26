
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FileIdentification:
    """Result of checking a file's leading bytes against known signatures."""

    file_name: str
    extension: str
    detected_type: str
    expected_extensions: tuple[str, ...]
    extension_status: str
    details: str


# These signatures are checked at the beginning of the file (offset zero).
_SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "PNG image", (".png",)),
    (b"\xff\xd8\xff", "JPEG image", (".jpg", ".jpeg", ".jpe")),
    (b"%PDF-", "PDF document", (".pdf",)),
    (b"GIF87a", "GIF image (87a)", (".gif",)),
    (b"GIF89a", "GIF image (89a)", (".gif",)),
    (b"BM", "Windows bitmap image", (".bmp",)),
    (b"PK\x03\x04", "ZIP archive", (".zip",)),
    (b"PK\x05\x06", "ZIP archive (empty)", (".zip",)),
    (b"PK\x07\x08", "ZIP archive (spanned)", (".zip",)),
    (
        b"MZ",
        "DOS/Windows executable (MZ header)",
        (".exe", ".dll", ".sys"),
    ),
)

_ZIP_BASED_EXTENSIONS = frozenset(
    {
        ".docx",
        ".xlsx",
        ".pptx",
        ".odt",
        ".ods",
        ".odp",
        ".jar",
        ".apk",
        ".epub",
    }
)


def _compare_extension(
    extension: str,
    expected_extensions: tuple[str, ...],
    detected_type: str,
) -> tuple[str, str]:
    """Return a cautious extension assessment and its explanation."""

    if not extension:
        return "not assessed", "The file has no extension to compare."

    if extension in expected_extensions:
        return (
            "consistent",
            "The extension is consistent with the detected signature.",
        )

    if (
        detected_type.startswith("ZIP archive")
        and extension in _ZIP_BASED_EXTENSIONS
    ):
        return (
            "not conclusive",
            "This extension can use a ZIP container. The signature alone "
            "cannot confirm the specific document or archive format.",
        )

    return (
        "mismatch",
        "The extension does not match the detected signature's usual extension.",
    )


def identify_file_type(file_path: Path) -> FileIdentification:
    """Identify a supported file signature by reading only the first bytes."""

    try:
        if not file_path.is_file():
            raise ValueError("The specified path is not a file.")

        with file_path.open("rb") as file:
            header = file.read(16)

    except OSError as error:
        raise OSError(
            f"Unable to read file for type identification: {error}"
        ) from error

    extension = file_path.suffix.lower()

    if not header:
        return FileIdentification(
            file_name=file_path.name,
            extension=extension,
            detected_type="Empty file",
            expected_extensions=(),
            extension_status="not assessed",
            details="The file contains no bytes, so no signature can be identified.",
        )

    for signature, detected_type, expected_extensions in _SIGNATURES:
        if header.startswith(signature):
            extension_status, details = _compare_extension(
                extension,
                expected_extensions,
                detected_type,
            )

            if detected_type.startswith("ZIP archive"):
                details = (
                    f"{details} ZIP signatures identify the container, "
                    "not its specific contents."
                )

            if detected_type == "DOS/Windows executable (MZ header)":
                details = (
                    f"{details} The MZ header alone does not verify that "
                    "the file is a valid or complete Windows PE executable."
                )

            return FileIdentification(
                file_name=file_path.name,
                extension=extension,
                detected_type=detected_type,
                expected_extensions=expected_extensions,
                extension_status=extension_status,
                details=details,
            )

    return FileIdentification(
        file_name=file_path.name,
        extension=extension,
        detected_type="Unknown or unsupported",
        expected_extensions=(),
        extension_status="not assessed",
        details="No supported signature matched the beginning of the file.",
    )
