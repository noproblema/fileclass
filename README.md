# File Classifier

A Python utility to scan directories and classify files into predefined categories based on their extensions and MIME types. It provides a comprehensive summary of the files found, including counts, sizes, and top extensions, with the option to export a detailed report.

## Features

- **Recursive Scanning**: Scans entire directory trees for all files.
- **Dual Classification**: Identifies file types using both file extensions and MIME type patterns.
- **Detailed Statistics**: Displays the number of files, percentage, and total size for each category.
- **Extension Breakdown**: Shows the top 3 most common extensions within each category.
- **Export to Text**: Option to save a detailed, sorted list of all classified files to a `.txt` report.
- **Human-Readable Sizes**: Automatically formats file sizes (B, KB, MB, GB, TB).
- **Zero Dependencies**: Built entirely using Python's standard library (`os`, `mimetypes`, `pathlib`, `collections`).

## Requirements

- Python 3.6 or higher (uses `pathlib` and f-strings).
- No external packages required.

## Usage

1. Download or clone the `file_classifier.py` script.
2. Open your terminal or command prompt.
3. Run the script:

```bash
python file_classifier.py
```

4. Enter the directory path you want to scan when prompted (or press `Enter` to scan the current directory).
5. View the summary in the console.
6. Choose whether to save a detailed report to a text file.

## Supported Categories

The classifier groups files into the following categories:

| Category       | Examples of Extensions / MIME Patterns                                                                 |
|----------------|--------------------------------------------------------------------------------------------------------|
| **Audio**      | `.mp3`, `.wav`, `.flac`, `.aac`, `.ogg`, `.m4a`, `.wma`                                               |
| **Video**      | `.mp4`, `.avi`, `.mkv`, `.mov`, `.wmv`, `.flv`, `.webm`, `.m4v`, `.mpg`                               |
| **Image**      | `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.tiff`, `.webp`, `.svg`, `.ico`                             |
| **Document**   | `.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.odt`, `.odp`                                              |
| **Spreadsheet**| `.xls`, `.xlsx`, `.ods`, `.csv`                                                                       |
| **Text**       | `.txt`, `.md`, `.rst`, `.log`, `.ini`, `.cfg`, `.conf`, `.xml`, `.json`, `.yaml`, `.yml`               |
| **Archive**    | `.zip`, `.rar`, `.7z`, `.tar`, `.gz`, `.bz2`                                                          |
| **Code**       | `.py`, `.js`, `.html`, `.css`, `.java`, `.cpp`, `.c`, `.h`, `.php`, `.rb`, `.go`, `.rs`               |
| **Executable** | `.exe`, `.msi`, `.deb`, `.rpm`, `.dmg`, `.app`, `.bat`, `.sh`                                         |
| **Other**      | Any file that does not match the above rules.                                                          |

## Example Output

```text
==================================================
FILE CLASSIFICATION SUMMARY
==================================================
Total files scanned: 1245
==================================================
AUDIO       :   45 files (  3.6%) - 1.2 GB 
              Top extensions: .mp3(30), .wav(10), .flac(5)
IMAGE       :  820 files ( 65.9%) - 4.5 GB 
              Top extensions: .jpg(500), .png(200), .gif(120)
DOCUMENT    :   50 files (  4.0%) - 150.0 MB 
              Top extensions: .pdf(40), .docx(10)
```

## API Usage (For Developers)

You can also import and use the `FileClassifier` class in your own Python scripts:

```python
from file_classifier import FileClassifier

classifier = FileClassifier()

# Scan a directory
results, total_files = classifier.scan_directory('/path/to/directory')

# Print summary to console
classifier.print_summary(results, total_files)

# Access raw data
for category, files in results.items():
    print(f"Found {len(files)} files in {category}")
```

## License

This project is open source and available under the [MIT License](LICENSE).
