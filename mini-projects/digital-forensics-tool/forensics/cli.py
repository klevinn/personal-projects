from pathlib import Path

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


def run_cli(input_func=None, output_func=print):
    if input_func is None:
        input_func = input

    while True:
        display_menu(output_func)

        choice = input_func("\nSelect an option: ").strip()

        if choice == "1":
            file_path = prompt_for_file_path(
                input_func,
                output_func
            )

            if file_path is not None:
                output_func(f"\nFile selected: {file_path}")

        elif choice in ("2", "3", "4"):
            output_func(
                "\nThis feature will be implemented "
                "in a future milestone."
            )

        elif choice == "5":
            output_func("\nExiting Digital Forensics Explorer.")
            break

        else:
            output_func("\nInvalid option. Please try again.")
