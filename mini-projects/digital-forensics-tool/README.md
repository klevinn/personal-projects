# Digital Forensics Explorer

Digital Forensics Explorer is a small, read-only command-line Python project for inspecting individual files. It provides basic metadata extraction, file hashing, and file type identification using known file signatures.

The project is intended as a lightweight exploration of file analysis and basic digital forensics concepts.

## Features

- Interactive command-line interface
- File path validation, including paths containing spaces or surrounding quotes
- File metadata extraction:
  - File name and extension
  - File size
  - Resolved file path
  - Available timestamps
- SHA-256 and MD5 hash calculation
- SHA-256 comparison between two files
- File type identification using known file signatures
- Comparison between detected file signatures and filename extensions
- Handling of missing files, directories, invalid input, and read errors

## Requirements

- Python 3.11 or newer

No runtime dependencies are required.

## Running the application

Open a terminal in the project directory and run:

```powershell
python main.py
```

The main menu provides the following options:

1. Select a file
2. Calculate file hashes
3. Examine file metadata
4. Identify file type
5. Exit

Select a file before using the analysis options. You can enter an absolute file path, including paths containing spaces.

## File type identification

The application reads the beginning of a file and compares its contents against a collection of known signatures.

Currently supported signatures include:

| File type | Signature |
|---|---|
| PNG | PNG header |
| JPEG | JPEG header |
| PDF | `%PDF-` |
| GIF | GIF87a / GIF89a |
| BMP | `BM` |
| ZIP | ZIP container signatures |
| DOS/Windows executable | MZ header |

The application also compares the detected signature against the file extension.

A mismatch may indicate that a file has been renamed or does not match its expected format. However, this is an investigative clue rather than proof of malicious activity.

Some formats, such as DOCX, XLSX and APK, use ZIP containers. Identifying a ZIP signature alone cannot establish which specific format the file contains.

## Hashing

The application supports:

- SHA-256
- MD5

Files are read in binary mode using fixed-size chunks, avoiding the need to load an entire file into memory.

SHA-256 is used when comparing two files. MD5 is included for compatibility with older forensic references and should not be used for modern security-sensitive integrity verification.

The hashing process checks file size and modification time before and after reading to detect certain changes during calculation.

## Repository structure

```text
digital-forensics-explorer/
├── main.py
├── pyproject.toml
├── forensics/
│   ├── __init__.py
│   ├── cli.py
│   ├── file_identification.py
│   ├── hashing.py
│   ├── metadata.py
│   └── paths.py
└── tests/
    ├── test_cli.py
    ├── test_file_identification.py
    ├── test_hashing.py
    ├── test_metadata.py
    └── test_paths.py
```

## Testing

The project uses Python's standard-library `unittest` framework.

Run the complete test suite from the project directory:

```powershell
python -m unittest discover -s tests -v
```

## Technical decisions

- Files are inspected individually rather than through directory-wide scanning.
- Hashes are calculated in chunks to support larger files without loading them entirely into memory.
- File identification uses signatures at the beginning of files rather than relying solely on filename extensions.
- File identification is limited to a defined set of signatures and does not attempt to fully parse file formats.
- File size and modification time are checked before and after hashing to detect certain changes during the read.
- On Unix-like systems, `st_ctime` represents metadata change time rather than creation time.
- Access timestamps may be unreliable because operating systems can delay or disable access-time updates.
- Metadata and hash results describe a point-in-time view of a file and may become stale if the file changes later.

## Limitations

- The application examines one file at a time.
- It does not perform recursive directory scanning.
- File signatures do not establish whether a file is safe, authentic, or malicious.
- An identified signature does not guarantee that the file is complete or structurally valid.
- ZIP-based formats cannot be distinguished reliably through their shared container signature alone.
- An MZ header alone does not verify that a file is a valid Windows PE executable.
- MD5 is not suitable for modern security-sensitive integrity verification.
- The application does not modify the files being examined.