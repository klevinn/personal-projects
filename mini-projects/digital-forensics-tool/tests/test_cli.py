
import tempfile
import unittest
from pathlib import Path

from forensics.cli import run_cli


class TestCliNavigation(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_file = Path(self.temp_dir.name) / "sample file.txt"
        self.test_file.write_text("CLI test file", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_cli_with_answers(self, answers):
        answers = iter(answers)
        output = []

        run_cli(
            input_func=lambda _prompt: next(answers),
            output_func=output.append,
        )

        return output

    def test_exit_main_menu(self):
        output = self.run_cli_with_answers(["5"])

        self.assertTrue(
            any("Exiting Digital Forensics Explorer" in line for line in output)
        )

    def test_invalid_main_menu_option(self):
        output = self.run_cli_with_answers(["invalid", "5"])

        self.assertIn(
            "\nInvalid option. Please try again.",
            output,
        )

    def test_select_file_and_show_metadata(self):
        output = self.run_cli_with_answers(
            ["1", f'"{self.test_file}"', "3", "5"]
        )

        self.assertTrue(
            any("File selected:" in line for line in output)
        )
        self.assertTrue(
            any("FILE METADATA" in line for line in output)
        )

    def test_select_file_and_calculate_hashes(self):
        output = self.run_cli_with_answers(
            ["1", str(self.test_file), "2", "1", "3", "5"]
        )

        self.assertTrue(
            any("SHA-256:" in line for line in output)
        )
        self.assertTrue(
            any("compatibility only" in line for line in output)
        )

    def test_hash_menu_requires_selected_file(self):
        output = self.run_cli_with_answers(["2", "5"])

        self.assertIn(
            "\nPlease select a file first.",
            output,
        )

    def test_select_file_and_identify_type(self):
        png_file = Path(self.temp_dir.name) / "sample.png"
        png_file.write_bytes(b"\x89PNG\r\n\x1a\nrest")

        output = self.run_cli_with_answers(
            ["1", str(png_file), "4", "5"]
        )

        self.assertTrue(
            any("FILE TYPE IDENTIFICATION" in line for line in output)
        )
        self.assertTrue(
            any("Detected type: PNG image" in line for line in output)
        )

    def test_identification_requires_selected_file(self):
        output = self.run_cli_with_answers(["4", "5"])

        self.assertIn(
            "\nPlease select a file first.",
            output,
        )


if __name__ == "__main__":
    unittest.main()
