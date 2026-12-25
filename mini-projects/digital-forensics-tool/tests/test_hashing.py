
import hashlib
import tempfile
import unittest
from pathlib import Path

from forensics.hashing import (
    calculate_file_hash,
    compare_files,
)


class TestFileHashing(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)

        self.first_file = self.directory / "first.txt"
        self.second_file = self.directory / "second.txt"
        self.third_file = self.directory / "third.txt"

        self.first_file.write_bytes(b"Digital forensics")
        self.second_file.write_bytes(b"Digital forensics")
        self.third_file.write_bytes(b"Different content")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_sha256_hash(self):
        expected = hashlib.sha256(
            b"Digital forensics"
        ).hexdigest()

        result = calculate_file_hash(self.first_file)

        self.assertEqual(result, expected)

    def test_md5_hash(self):
        expected = hashlib.md5(
            b"Digital forensics"
        ).hexdigest()

        result = calculate_file_hash(
            self.first_file,
            "md5"
        )

        self.assertEqual(result, expected)

    def test_identical_files(self):
        self.assertTrue(
            compare_files(
                self.first_file,
                self.second_file
            )
        )

    def test_different_files(self):
        self.assertFalse(
            compare_files(
                self.first_file,
                self.third_file
            )
        )

    def test_invalid_file_path(self):
        missing_file = self.directory / "missing.txt"

        with self.assertRaises(ValueError):
            calculate_file_hash(missing_file)

    def test_invalid_algorithm(self):
        with self.assertRaises(ValueError):
            calculate_file_hash(
                self.first_file,
                "invalid-algorithm"
            )

    def test_invalid_chunk_size(self):
        with self.assertRaises(ValueError):
            calculate_file_hash(
                self.first_file,
                chunk_size=0
            )

    def test_float_chunk_size(self):
        with self.assertRaises(ValueError):
            calculate_file_hash(
                self.first_file,
                chunk_size=1.5
            )

    def test_boolean_chunk_size(self):
        with self.assertRaises(ValueError):
            calculate_file_hash(
                self.first_file,
                chunk_size=True
            )

    def test_algorithm_is_case_insensitive(self):
        expected = hashlib.sha256(
            b"Digital forensics"
        ).hexdigest()

        result = calculate_file_hash(
            self.first_file,
            " SHA256 "
        )

        self.assertEqual(result, expected)

    def test_directory_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_file_hash(self.directory)


if __name__ == "__main__":
    unittest.main()
