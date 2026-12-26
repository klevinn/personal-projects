
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from forensics.file_identification import identify_file_type


class TestFileIdentification(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_file(self, name, content):
        file_path = self.directory / name
        file_path.write_bytes(content)
        return file_path

    def test_identifies_png(self):
        result = identify_file_type(
            self.create_file("image.png", b"\x89PNG\r\n\x1a\nrest")
        )
        self.assertEqual(result.detected_type, "PNG image")
        self.assertEqual(result.extension_status, "consistent")

    def test_identifies_jpeg(self):
        result = identify_file_type(
            self.create_file("image.jpg", b"\xff\xd8\xff\xe0rest")
        )
        self.assertEqual(result.detected_type, "JPEG image")
        self.assertEqual(result.extension_status, "consistent")

    def test_jpeg_accepts_jpeg_extension(self):
        result = identify_file_type(
            self.create_file("image.JPEG", b"\xff\xd8\xffrest")
        )
        self.assertEqual(result.extension_status, "consistent")

    def test_identifies_pdf(self):
        result = identify_file_type(
            self.create_file("document.pdf", b"%PDF-1.7 rest")
        )
        self.assertEqual(result.detected_type, "PDF document")
        self.assertEqual(result.extension_status, "consistent")

    def test_identifies_gif(self):
        result = identify_file_type(
            self.create_file("animation.gif", b"GIF89a rest")
        )
        self.assertEqual(result.detected_type, "GIF image (89a)")
        self.assertEqual(result.extension_status, "consistent")

    def test_identifies_bmp(self):
        result = identify_file_type(
            self.create_file("image.bmp", b"BMrest")
        )
        self.assertEqual(result.detected_type, "Windows bitmap image")

    def test_identifies_zip(self):
        result = identify_file_type(
            self.create_file("archive.zip", b"PK\x03\x04rest")
        )
        self.assertEqual(result.detected_type, "ZIP archive")
        self.assertEqual(result.extension_status, "consistent")

    def test_zip_based_document_is_not_claimed_as_verified(self):
        result = identify_file_type(
            self.create_file("document.docx", b"PK\x03\x04rest")
        )
        self.assertEqual(result.extension_status, "not conclusive")

    def test_identifies_mz_header(self):
        result = identify_file_type(
            self.create_file("program.exe", b"MZrest")
        )
        self.assertEqual(
            result.detected_type,
            "DOS/Windows executable (MZ header)",
        )
        self.assertIn("does not verify", result.details)

    def test_detects_extension_mismatch(self):
        result = identify_file_type(
            self.create_file("renamed.pdf", b"\x89PNG\r\n\x1a\nrest")
        )
        self.assertEqual(result.detected_type, "PNG image")
        self.assertEqual(result.extension_status, "mismatch")

    def test_unknown_signature_is_not_assessed(self):
        result = identify_file_type(
            self.create_file("sample.bin", b"not a known signature")
        )
        self.assertEqual(result.detected_type, "Unknown or unsupported")
        self.assertEqual(result.extension_status, "not assessed")

    def test_empty_file_is_reported(self):
        result = identify_file_type(self.create_file("empty.txt", b""))
        self.assertEqual(result.detected_type, "Empty file")
        self.assertEqual(result.extension_status, "not assessed")

    def test_file_without_extension_is_not_assessed(self):
        result = identify_file_type(
            self.create_file("image", b"\x89PNG\r\n\x1a\nrest")
        )
        self.assertEqual(result.extension_status, "not assessed")

    def test_rejects_directory(self):
        with self.assertRaises(ValueError):
            identify_file_type(self.directory)

    def test_reports_read_error(self):
        file_path = self.create_file(
            "image.png",
            b"\x89PNG\r\n\x1a\n",
        )

        with patch.object(
            Path,
            "open",
            side_effect=PermissionError("denied"),
        ):
            with self.assertRaisesRegex(OSError, "Unable to read file"):
                identify_file_type(file_path)


if __name__ == "__main__":
    unittest.main()
