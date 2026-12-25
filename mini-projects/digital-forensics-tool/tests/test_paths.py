
import tempfile
import unittest
from pathlib import Path

from forensics.paths import validate_file_path


class TestValidateFilePath(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)

        self.test_file = self.directory / "sample file.txt"
        self.test_file.write_text("Forensics test file", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_file_path(self):
        result = validate_file_path(str(self.test_file))

        self.assertEqual(result, self.test_file)

    def test_file_path_with_spaces(self):
        result = validate_file_path(str(self.test_file))

        self.assertTrue(result.is_file())
        self.assertEqual(result.name, "sample file.txt")

    def test_quoted_file_path(self):
        quoted_path = f'"{self.test_file}"'

        result = validate_file_path(quoted_path)

        self.assertEqual(result, self.test_file)

    def test_single_quoted_file_path(self):
        quoted_path = f"'{self.test_file}'"

        result = validate_file_path(quoted_path)

        self.assertEqual(result, self.test_file)

    def test_quoted_empty_path(self):
        with self.assertRaises(ValueError):
            validate_file_path('""')

    def test_non_string_path(self):
        with self.assertRaises(ValueError):
            validate_file_path(None)

    def test_empty_path(self):
        with self.assertRaises(ValueError):
            validate_file_path("")

    def test_nonexistent_path(self):
        missing_path = self.directory / "missing.txt"

        with self.assertRaises(ValueError):
            validate_file_path(str(missing_path))

    def test_directory_path(self):
        with self.assertRaises(ValueError):
            validate_file_path(str(self.directory))


if __name__ == "__main__":
    unittest.main()
