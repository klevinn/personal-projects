
import tempfile
import unittest
from pathlib import Path

from forensics.metadata import get_file_metadata


class TestFileMetadata(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)

        self.test_file = self.directory / "sample.txt"
        self.test_content = "Digital forensics test file"

        self.test_file.write_text(
            self.test_content,
            encoding="utf-8"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_file_name(self):
        metadata = get_file_metadata(self.test_file)

        self.assertEqual(metadata.name, "sample.txt")

    def test_file_extension(self):
        metadata = get_file_metadata(self.test_file)

        self.assertEqual(metadata.extension, ".txt")

    def test_file_size(self):
        metadata = get_file_metadata(self.test_file)

        self.assertEqual(
            metadata.size_bytes,
            len(self.test_content.encode("utf-8"))
        )

    def test_file_path(self):
        metadata = get_file_metadata(self.test_file)

        self.assertEqual(
            metadata.path,
            str(self.test_file.resolve())
        )

    def test_modified_timestamp_exists(self):
        metadata = get_file_metadata(self.test_file)

        self.assertIsNotNone(metadata.modified_at)

    def test_accessed_timestamp_exists(self):
        metadata = get_file_metadata(self.test_file)

        self.assertIsNotNone(metadata.accessed_at)

    def test_creation_or_metadata_change_timestamp(self):
        metadata = get_file_metadata(self.test_file)

        has_relevant_timestamp = (
            metadata.created_at is not None
            or metadata.metadata_changed_at is not None
        )

        self.assertTrue(has_relevant_timestamp)

    def test_directory_is_rejected(self):
        with self.assertRaises(ValueError):
            get_file_metadata(self.directory)


if __name__ == "__main__":
    unittest.main()
