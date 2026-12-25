# Digital Forensics Explorer

Digital Forensics Explorer is a small, read-only command-line Python project for
inspecting an individual file. It reports basic metadata and calculates SHA-256
and MD5 hashes for compatibility with older forensic references.

## Features

- Interactive CLI navigation
- Validation of file paths, including paths containing spaces or surrounding quotes
- File name, extension, size, timestamps, and resolved path
- SHA-256 and MD5 hash calculation
- SHA-256 comparison of two files
- Clear handling of missing files, directories, invalid input, and read errors

## Requirements

- Python 3.11 or newer

No runtime dependencies are required.

## Run the application

From this directory:

```powershell
python main.py
```

At the main menu, select a file, then inspect it from the metadata or hash
options.

Example:

```text
================================
     DIGITAL FORENSICS TOOL
================================
1. Select a file
2. Calculate file hashes
3. Examine file metadata
4. Identify file type
5. Exit
================================

Select an option: 1

Enter the file path (or 'q' to return): "C:\Evidence\sample.txt"

File selected: C:\Evidence\sample.txt
```

## Repository structure

```text
digital-forensics-tool/
├── main.py                 # Application entry point
├── pyproject.toml          # Python metadata and development tooling
├── forensics/
│   ├── cli.py              # Interactive CLI presentation
│   ├── hashing.py          # Chunked hash calculation and file comparison
│   ├── metadata.py         # File metadata extraction
│   └── paths.py            # File path validation
└── tests/
    ├── test_hashing.py
    ├── test_metadata.py
    └── test_paths.py
```

## Testing

The project uses the Python standard-library `unittest` framework:

```powershell
python -m unittest discover -s tests -v
```

## Technical decisions

- Files are hashed in binary mode using fixed-size chunks so that large files do not
  need to be loaded into memory.
- Hash calculation is limited to SHA-256 and MD5. SHA-256 is used for file
  comparisons.
- Hashing checks the open file's size and modification time before and after the
  read and reports an error if a change is detected.
- On Unix-like systems, `st_ctime` is metadata change time, not creation time.
- Access timestamps are not always reliable because operating systems may delay or
  disable access-time updates.
- Metadata and hash results describe a point-in-time view of the file; a result can
  become stale if the file changes later.

## Limitations

- File type identification is not implemented.
- MD5 is provided only for compatibility with older forensic references. It is not
  suitable for modern security-sensitive integrity verification.
- A matching hash does not establish that a file is safe or trustworthy.
- The application inspects one file at a time and does not perform directory-wide
  or recursive scanning.
