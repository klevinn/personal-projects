
from datetime import datetime
from pathlib import Path
from typing import Callable

from forensics.file_identification import identify_file_type
from forensics.hashing import (
    calculate_file_hash,
    compare_files,
)
from forensics.metadata import get_file_metadata
from forensics.paths import validate_file_path


InputFunction = Callable[[str], str]
OutputFunction = Callable[[str], None]


def display_menu(output_func: OutputFunction = print) -> None:
    output_func("\n================================")
    output_func("     DIGITAL FORENSICS TOOL")
    output_func("================================")
    output_func("1. Select a file")
    output_func("2. Calculate file hashes")
    output_func("3. Examine file metadata")
    output_func("4. Identify file type")
    output_func("5. Exit")
    output_func("================================")


def prompt_for_file_path(
    input_func: InputFunction,
    output_func: OutputFunction = print,
) -> Path | None:
    while True:
        raw_path = input_func(
            "\nEnter the file path (or 'q' to return): "
        )

        if raw_path.strip().lower() == "q":
            return None

        try:
            return validate_file_path(raw_path)

        except ValueError as error:
            output_func(f"Invalid path: {error}")


def format_timestamp(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def display_file_metadata(
    file_path: Path,
    output_func: OutputFunction = print,
) -> None:
    try:
        metadata = get_file_metadata(file_path)

    except (ValueError, OSError) as error:
        output_func(f"\nUnable to retrieve metadata: {error}")
        return

    output_func("\n========== FILE METADATA ==========")
    output_func(f"File name: {metadata.name}")
    output_func(f"Extension: {metadata.extension or '[none]'}")
    output_func(f"File path: {metadata.path}")
    output_func(f"File size: {metadata.size_bytes} bytes")

    output_func(
        f"Last modified: {format_timestamp(metadata.modified_at)}"
    )

    output_func(
        "Last accessed (may be delayed or disabled): "
        f"{format_timestamp(metadata.accessed_at)}"
    )

    if metadata.created_at is not None:
        output_func(
            f"Created: {format_timestamp(metadata.created_at)}"
        )

    if metadata.metadata_changed_at is not None:
        output_func(
            "Metadata last changed: "
            f"{format_timestamp(metadata.metadata_changed_at)}"
        )

    output_func("===================================")


def display_file_identification(
    file_path: Path,
    output_func: OutputFunction = print,
) -> None:
    try:
        result = identify_file_type(file_path)

    except (ValueError, OSError) as error:
        output_func(f"\nUnable to identify file type: {error}")
        return

    output_func("\n========== FILE TYPE IDENTIFICATION ==========")
    output_func(f"File: {result.file_name}")
    output_func(f"Extension: {result.extension or '[none]'}")
    output_func(f"Detected type: {result.detected_type}")
    output_func(f"Extension assessment: {result.extension_status}")

    if result.expected_extensions:
        expected = ", ".join(result.expected_extensions)
        output_func(f"Usual extensions: {expected}")

    output_func(f"Details: {result.details}")
    output_func(
        "\nNote: File signatures are indicators, "
        "not proof of file safety or authenticity."
    )
    output_func("===============================================")


def display_file_hashes(
    file_path: Path,
    output_func: OutputFunction = print,
) -> None:
    output_func("\n========== FILE HASHES ==========")
    output_func(f"File: {file_path.name}")

    try:
        sha256_hash = calculate_file_hash(file_path, "sha256")
        md5_hash = calculate_file_hash(file_path, "md5")

    except (ValueError, OSError, RuntimeError) as error:
        output_func(f"Unable to calculate hashes: {error}")
        return

    output_func(f"SHA-256: {sha256_hash}")
    output_func(
        f"MD5:     {md5_hash} "
        "(compatibility only; not suitable for modern security verification)"
    )
    output_func("=================================")


def handle_hash_comparison(
    input_func: InputFunction,
    output_func: OutputFunction = print,
) -> None:
    output_func("\n========== FILE COMPARISON ==========")
    output_func("Select the first file.")

    first_file = prompt_for_file_path(input_func, output_func)

    if first_file is None:
        return

    output_func("\nSelect the second file.")

    second_file = prompt_for_file_path(input_func, output_func)

    if second_file is None:
        return

    try:
        identical = compare_files(first_file, second_file)

    except (ValueError, OSError, RuntimeError) as error:
        output_func(f"\nUnable to compare files: {error}")
        return

    output_func("\n========== COMPARISON RESULT ==========")
    output_func(f"First file:  {first_file.name}")
    output_func(f"Second file: {second_file.name}")

    if identical:
        output_func("Result: Files have matching SHA-256 hashes.")
    else:
        output_func("Result: Files have different SHA-256 hashes.")

    output_func("=======================================")


def handle_hash_menu(
    selected_file: Path | None,
    input_func: InputFunction,
    output_func: OutputFunction = print,
) -> None:
    if selected_file is None:
        output_func("\nPlease select a file first.")
        return

    while True:
        output_func("\n========== HASH ANALYSIS ==========")
        output_func("1. Calculate hashes for selected file")
        output_func("2. Compare two files")
        output_func("3. Return to main menu")
        output_func("===================================")

        choice = input_func("\nSelect an option: ").strip()

        if choice == "1":
            display_file_hashes(selected_file, output_func)

        elif choice == "2":
            handle_hash_comparison(input_func, output_func)

        elif choice == "3":
            break

        else:
            output_func("\nInvalid option. Please try again.")


def run_cli(
    input_func: InputFunction | None = None,
    output_func: OutputFunction = print,
) -> None:
    if input_func is None:
        input_func = input

    selected_file = None

    while True:
        display_menu(output_func)

        if selected_file is not None:
            output_func(f"Selected file: {selected_file.name}")

        choice = input_func("\nSelect an option: ").strip()

        if choice == "1":
            file_path = prompt_for_file_path(
                input_func,
                output_func,
            )

            if file_path is not None:
                selected_file = file_path
                output_func(f"\nFile selected: {selected_file}")

        elif choice == "2":
            handle_hash_menu(
                selected_file,
                input_func,
                output_func,
            )

        elif choice == "3":
            if selected_file is None:
                output_func("\nPlease select a file first.")
            else:
                display_file_metadata(
                    selected_file,
                    output_func,
                )

        elif choice == "4":
            if selected_file is None:
                output_func("\nPlease select a file first.")
            else:
                display_file_identification(
                    selected_file,
                    output_func,
                )

        elif choice == "5":
            output_func("\nExiting Digital Forensics Explorer.")
            break

        else:
            output_func("\nInvalid option. Please try again.")
