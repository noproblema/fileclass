# Advanced File Classifier

A modular Python library and CLI utility to scan, classify, and analyze files by extension, MIME type, and MIME subtype. Designed for both automated data pipelines and interactive manual exploration.

## ✨ Features

- **Deep Hierarchical Classification**: Groups files into a 4-level tree: Category ➔ MIME Type ➔ MIME Subtype ➔ Extension.
- **Modular Architecture**: The core engine is completely separated from the CLI, making it easy to import into other projects.
- **Pipeline-Ready CLI**: Non-interactive by default, outputting strictly to `stdout`/`stderr` for easy piping and scripting.
- **Interactive Mode**: Optional legacy menu for manual exploration and on-the-fly rescanning.
- **Custom Configurations**: Define your own categories and rules via an external `config.json` file.
- **Data Export**: Export results to hierarchical JSON or flat CSV formats.
- **Advanced Analytics**: Calculate detailed statistics, average sizes, and identify the top N largest files.
- **Traversal Control**: Explicitly ignore hidden files (`.git`, `.venv`) and control symbolic link following.

## 📂 Project Structure

```text
.
├── file_classifier.py   # Core engine (FileClassifier & AdvancedFileClassifier classes)
├── classify_cli.py      # CLI utility (argparse, stdout/stderr)
├── config.json          # (Optional) Custom classification rules
└── README.md
```

## ⚙️ Requirements

- **Python 3.6+** 
- **Zero Dependencies**: Built entirely using Python's standard library (`os`, `mimetypes`, `pathlib`, `collections`, `json`, `csv`, `argparse`).

## 🚀 CLI Usage

The CLI utility (`classify_cli.py`) is non-interactive by default. If no action flags are provided, it outputs the **Full Hierarchy** to `stdout`.

**Basic Scan (Outputs Full Hierarchy):**
```bash
python classify_cli.py /path/to/scan
```

**Show Basic Summary Instead:**
```bash
python classify_cli.py /path/to/scan --summary
```

**Combine Multiple Actions:**
```bash
python classify_cli.py /path/to/scan --stats --largest 10
```

**Export to JSON and CSV:**
```bash
python classify_cli.py /path/to/scan --json report.json --csv data.csv
```

**Advanced Traversal (Ignore hidden files, follow symlinks):**
```bash
python classify_cli.py /path/to/scan --no-scan-hidden --follow-symlinks
```

**Launch Interactive Mode:**
```bash
python classify_cli.py /path/to/scan -i
```
*(In interactive mode, the script will show the basic summary after scanning and present a menu for further actions).*

## 🛠️ Custom Configuration

You can override the default categories by creating a `config.json` file in the same directory as the script, or by passing the `-c / --config` flag.

**Example `config.json`:**
```json
{
    "categories": {
        "my_custom_media": {
            "extensions": [".mp4", ".mkv", ".mp3", ".flac"],
            "mime_types": ["video", "audio"],
            "mime_subtypes": []
        },
        "sensitive_docs": {
            "extensions": [".pdf", ".docx", ".xlsx"],
            "mime_types": ["application"],
            "mime_subtypes": ["pdf", "vnd.openxmlformats"]
        }
    }
}
```

## 🐍 Library / API Usage

Because the core engine is isolated in `file_classifier.py`, you can easily import it into your own Python scripts or data pipelines.

```python
from file_classifier import AdvancedFileClassifier

# Initialize the classifier
classifier = AdvancedFileClassifier()

# Optional: Load a custom config
classifier.load_config('my_custom_config.json')

# Scan a directory
classifier.scan('/path/to/scan', ignore_hidden=True)

# Access the raw data
print(f"Total files found: {classifier.total_files}")

for category, files in classifier.results.items():
    print(f"{category}: {len(files)} files")

# Or use built-in methods
classifier.show_detailed_statistics()
classifier.export_to_json('pipeline_output.json')
```

## 📝 Example Output

**Full Hierarchy (Default CLI Output):**
```text
============================================================
FULL FILE HIERARCHY (Category > Type > Subtype > Ext)
============================================================

[IMAGE]
  ├─ Type: image
  │  ├─ Subtype: jpeg
  │  │  ├─ Ext: .jpg      |  145 files | 450.2 MB
  │  │  ├─ Ext: .jpeg     |   12 files |  30.5 MB
  │  ├─ Subtype: png
  │  │  ├─ Ext: .png      |   85 files | 120.1 MB

[CODE]
  ├─ Type: text
  │  ├─ Subtype: x-python
  │  │  ├─ Ext: .py       |   24 files |  15.3 KB
```

## 👤 Author & License

- **Author**: noproblema
- **Contact**: noproblema@geocities.com
- **Version**: 4.0.0
- **License**: MIT

---
*If you find this tool useful, feel free to star the repository or contribute!*
