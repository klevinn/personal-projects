
from datetime import datetime
from pathlib import Path

from forensics.metadata import get_file_metadata
from forensics.paths import validate_file_path


def display_menu(output_func=print):
    output_func("\n================================")
    output_func("     DIGITAL FORENSICS TOOL")
    output_func("================================")
    output_func("1. Select a file")
    output_func("2. Calculate file hashes")
    output_func("3. Examine file metadata")
    output_func("4. Identify file type")
    output_func("5. Exit")
    output_func("================================")


def prompt_for_file_path(input_func, output_func=print) -> Path | None:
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


def display_file_metadata(file_path: Path, output_func=print):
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


def run_cli(input_func=None, output_func=print):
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
                output_func
            )

            if file_path is not None:
                selected_file = file_path
                output_func(f"\nFile selected: {selected_file}")

        elif choice == "2":
            output_func(
                "\nHash calculation will be implemented "
                "in Milestone 3."
            )

        elif choice == "3":
            if selected_file is None:
                output_func(
                    "\nPlease select a file first."
                )
            else:
                display_file_metadata(
                    selected_file,
                    output_func
                )

        elif choice == "4":
            output_func(
                "\nFile type identification will be implemented "
                "in Milestone 4."
            )

        elif choice == "5":
            output_func("\nExiting Digital Forensics Explorer.")
            break

        else:
            output_func("\nInvalid option. Please try again.")
