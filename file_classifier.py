"""
file_classifier.py - Core Engine for Advanced File Classification

This module contains the pure, isolated Python classes (`FileClassifier` and
`AdvancedFileClassifier`) used to scan directory trees and categorize files
based on extensions, MIME types, and MIME subtypes.

It is designed to be imported by external CLI utilities, GUI applications,
or data pipelines. It contains no execution logic or interactive prompts.

Metadata:
    Author:      noproblema
    Email:       noproblema@geocities.com
    Version:     3.0.0
    License:     MIT
    Date:        2026-06-24
"""

# Copyright (c) 2026 noproblema. All rights reserved.
# SPDX-License-Identifier: MIT

import csv
import json
import mimetypes
import os
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Default size units used by the human-readable formatter.
_SIZE_UNITS = ("B", "KB", "MB", "GB", "TB")


class ConfigError(Exception):
    """Raised when a classification configuration file cannot be loaded."""


class FileClassifier:
    """Core engine that classifies files into categories.

    A category matches a file if any of the following rules apply:

    * The file extension is listed in ``extensions``.
    * The MIME top-level type is listed in ``mime_types`` and the category
      defines no subtype restrictions.
    * The MIME top-level type matches and the MIME subtype matches (exactly
      or by prefix) one of the patterns in ``mime_subtypes``.
    """

    #: Default category rules: name -> {extensions, mime_types, mime_subtypes}
    DEFAULT_CATEGORIES: Dict[str, Dict[str, set]] = {
        'audio': {'extensions': {'.mp3', '.wav', '.flac'},
                  'mime_types': {'audio'}, 'mime_subtypes': set()},
        'video': {'extensions': {'.mp4', '.avi', '.mkv'},
                  'mime_types': {'video'}, 'mime_subtypes': set()},
        'image': {'extensions': {'.jpg', '.jpeg', '.png', '.gif'},
                  'mime_types': {'image'}, 'mime_subtypes': set()},
        'document': {'extensions': {'.pdf', '.doc', '.docx'},
                     'mime_types': {'application'},
                     'mime_subtypes': {'pdf', 'msword'}},
        'text': {'extensions': {'.txt', '.md', '.log'},
                 'mime_types': {'text'}, 'mime_subtypes': set()},
        'archive': {'extensions': {'.zip', '.rar', '.7z', '.tar'},
                    'mime_types': {'application'},
                    'mime_subtypes': {'zip', 'x-tar'}},
        'code': {'extensions': {'.py', '.js', '.html', '.css'},
                 'mime_types': {'text', 'application'},
                 'mime_subtypes': {'x-python', 'javascript'}},
        'executable': {'extensions': {'.exe', '.msi', '.sh'},
                       'mime_types': {'application'},
                       'mime_subtypes': {'x-executable', 'x-msdownload'}},
    }

    def __init__(self):
        # Deep-copy the rule sets so instances never share mutable state.
        self.categories: Dict[str, Dict[str, set]] = {
            name: {key: set(rules) for key, rules in ruleset.items()}
            for name, ruleset in self.DEFAULT_CATEGORIES.items()
        }
        mimetypes.init()

    def load_config(self, config_path):
        """Loads custom categories from a JSON configuration file.

        Raises:
            ConfigError: If the file is missing, malformed, or does not
                contain a valid ``categories`` mapping.
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as handle:
                config_data = json.load(handle)
        except OSError as exc:
            raise ConfigError(f"Cannot read config file '{config_path}': {exc}") from exc
        except json.JSONDecodeError as exc:
            raise ConfigError(f"Invalid JSON in config file '{config_path}': {exc}") from exc

        raw_categories = config_data.get('categories')
        if not isinstance(raw_categories, dict):
            raise ConfigError(
                f"Config file '{config_path}' must contain a 'categories' object."
            )

        self.categories = {
            cat_name: {
                'extensions': set(rules.get('extensions', [])),
                'mime_types': set(rules.get('mime_types', [])),
                'mime_subtypes': set(rules.get('mime_subtypes', [])),
            }
            for cat_name, rules in raw_categories.items()
        }

    @staticmethod
    def _split_mime(mime_str: Optional[str]) -> Tuple[str, str]:
        """Splits a MIME string into (type, subtype), defaulting to 'unknown'."""
        if mime_str and '/' in mime_str:
            mime_type, mime_subtype = mime_str.split('/', 1)
            return mime_type, mime_subtype
        if mime_str:
            return mime_str, 'unknown'
        return 'unknown', 'unknown'

    def _matches(self, ext: str, mime_type: str, mime_subtype: str, rules) -> bool:
        """Returns True if the file metadata matches a single category's rules."""
        if ext in rules['extensions']:
            return True
        if mime_type not in rules['mime_types']:
            return False
        if not rules['mime_subtypes']:
            return True
        return any(
            mime_subtype == pattern or mime_subtype.startswith(pattern)
            for pattern in rules['mime_subtypes']
        )

    def classify_file(self, file_path) -> Tuple[str, str, str]:
        """Classifies a file path.

        Returns:
            Tuple of (category, mime_type, mime_subtype). The category is
            'other' when no rules match.
        """
        ext = Path(file_path).suffix.lower()
        mime_type, mime_subtype = self._split_mime(
            mimetypes.guess_type(str(file_path))[0]
        )

        for category, rules in self.categories.items():
            if self._matches(ext, mime_type, mime_subtype, rules):
                return category, mime_type, mime_subtype
        return 'other', mime_type, mime_subtype

    @staticmethod
    def _is_hidden(relative_path: Path) -> bool:
        """True if any component of the relative path starts with a dot."""
        return any(part.startswith('.') for part in relative_path.parts)

    def _describe_file(self, file_path: Path) -> dict:
        """Builds the per-file record stored in scan results."""
        file_type, mime_type, mime_subtype = self.classify_file(file_path)
        return {
            'category': file_type,
            'path': str(file_path),
            'name': file_path.name,
            'size': file_path.stat().st_size,
            'extension': file_path.suffix.lower() or 'no_extension',
            'mime_type': mime_type,
            'mime_subtype': mime_subtype,
        }

    def scan_directory(self, root_path, follow_symlinks=False, ignore_hidden=False):
        """Recursively scans a directory and groups file records by category.

        Args:
            root_path: Directory to scan.
            follow_symlinks: Resolve symbolic links before scanning them.
            ignore_hidden: Skip hidden files and directories.

        Returns:
            Tuple of (results dict keyed by category, total file count).

        Raises:
            ValueError: If root_path is not an existing directory.
        """
        root = Path(root_path)
        if not root.is_dir():
            raise ValueError(f"Invalid directory: {root_path}")

        results: Dict[str, List[dict]] = defaultdict(list)
        total_files = 0

        for file_path in root.rglob('*'):
            relative = file_path.relative_to(root)
            if ignore_hidden and self._is_hidden(relative):
                continue
            if follow_symlinks and file_path.is_symlink():
                try:
                    file_path = file_path.resolve()
                except OSError:
                    continue

            if not file_path.is_file():
                continue
            try:
                record = self._describe_file(file_path)
            except PermissionError:
                continue

            results[record.pop('category')].append(record)
            total_files += 1

        return dict(results), total_files

    @staticmethod
    def _format_size(size_bytes) -> str:
        """Formats a byte count as a short human-readable string."""
        magnitude = float(size_bytes)
        for unit in _SIZE_UNITS[:-1]:
            if magnitude < 1024:
                return f"{magnitude:.1f} {unit}"
            magnitude /= 1024.0
        return f"{magnitude:.1f} {_SIZE_UNITS[-1]}"


class AdvancedFileClassifier(FileClassifier):
    """Stateful classifier that caches scan results and adds reporting."""

    def __init__(self):
        super().__init__()
        self.results: Dict[str, List[dict]] = {}
        self.total_files = 0
        self.scanned_path = ""

    @property
    def all_files(self) -> List[dict]:
        """Flat list of every file record from the last scan."""
        return [f for files in self.results.values() for f in files]

    def scan(self, root_path, follow_symlinks=False, ignore_hidden=False):
        """Scans a directory and caches the results for later reporting."""
        self.scanned_path = os.path.abspath(root_path)
        self.results, self.total_files = self.scan_directory(
            root_path, follow_symlinks, ignore_hidden
        )

    def print_basic_summary(self):
        """Prints a per-category file count, percentage, and total size."""
        width = 50
        print(f"\n{'=' * width}\nFILE CLASSIFICATION SUMMARY\n{'=' * width}")
        print(f"Total files scanned: {self.total_files}\n{'=' * width}")
        for category, files in sorted(self.results.items()):
            count = len(files)
            percentage = (count / self.total_files * 100) if self.total_files else 0
            total_size = sum(f['size'] for f in files)
            print(f"{category.upper():<12}: {count:>4} files "
                  f"({percentage:5.1f}%) - {self._format_size(total_size)}")

    def _build_hierarchy(self) -> dict:
        """Nests results into Category > MIME Type > Subtype > Extension."""
        hierarchy: dict = {}
        for category, files in self.results.items():
            category_node = hierarchy.setdefault(category, {})
            for f in files:
                leaf = (category_node
                        .setdefault(f.get('mime_type', 'unknown'), {})
                        .setdefault(f.get('mime_subtype', 'unknown'), {})
                        .setdefault(f.get('extension', 'no_extension'), []))
                leaf.append({'name': f['name'], 'path': f['path'], 'size': f['size']})
        return hierarchy

    def show_full_hierarchy(self):
        """Prints the full 4-level classification tree."""
        width = 60
        hierarchy = self._build_hierarchy()
        print(f"\n{'=' * width}\nFULL FILE HIERARCHY (Category > Type > Subtype > Ext)\n{'=' * width}")
        for cat, types in hierarchy.items():
            print(f"\n[{cat.upper()}]")
            for m_type, subtypes in types.items():
                print(f"  ├─ Type: {m_type}")
                for m_sub, exts in subtypes.items():
                    print(f"  │  ├─ Subtype: {m_sub}")
                    for ext, files in exts.items():
                        total_size = sum(f['size'] for f in files)
                        print(f"  │  │  ├─ Ext: {ext:<10} | {len(files):>4} files "
                              f"| {self._format_size(total_size)}")

    def show_largest_files(self, top_n=10):
        """Prints the top N largest files across all categories."""
        ranked = sorted(self.all_files, key=lambda x: x['size'], reverse=True)
        print(f"\n--- TOP {top_n} LARGEST FILES ---")
        for i, f in enumerate(ranked[:top_n], 1):
            print(f"{i:2}. [{f['mime_type']}/{f['mime_subtype']}] "
                  f"{self._format_size(f['size']):>8} | {f['name']}")
            print(f"    Path: {f['path']}")

    def _default_report_name(self, suffix: str) -> str:
        """Builds a default export filename from the scanned directory name."""
        base = Path(self.scanned_path).name or 'root'
        return f"report_{base}.{suffix}"

    def export_to_json(self, filename=None):
        """Exports the nested hierarchy to a JSON file."""
        if not filename:
            filename = self._default_report_name('json')
        data = {
            "metadata": {
                "scanned_path": self.scanned_path,
                "total_files": self.total_files,
            },
            "hierarchy": self._build_hierarchy(),
        }
        with open(filename, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=4)
        print(f"Successfully exported hierarchical JSON to {os.path.abspath(filename)}")

    def export_to_csv(self, filename=None):
        """Exports a flat, size-sorted file listing to a CSV file."""
        if not filename:
            filename = self._default_report_name('csv')
        header = ['Category', 'MIME Type', 'MIME Subtype', 'Extension',
                  'Name', 'Size (Bytes)', 'Size (Human)', 'Path']
        with open(filename, 'w', newline='', encoding='utf-8') as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            for category, files in self.results.items():
                for file in sorted(files, key=lambda x: x['size'], reverse=True):
                    writer.writerow([
                        category,
                        file.get('mime_type', 'unknown'),
                        file.get('mime_subtype', 'unknown'),
                        file['extension'],
                        file['name'],
                        file['size'],
                        self._format_size(file['size']),
                        file['path'],
                    ])
        print(f"Successfully exported CSV to {os.path.abspath(filename)}")

    def show_detailed_statistics(self):
        """Prints aggregate statistics for the last scan."""
        files = self.all_files
        if not files:
            return
        width = 50
        total_size = sum(f['size'] for f in files)
        largest = max(files, key=lambda x: x['size'])
        smallest = min(files, key=lambda x: x['size'])
        print(f"\n{'=' * width}\nDETAILED STATISTICS\n{'=' * width}")
        print(f"Scanned Path     : {self.scanned_path}")
        print(f"Total Files      : {self.total_files}")
        print(f"Total Size       : {self._format_size(total_size)}")
        print(f"Average File Size: {self._format_size(total_size / len(files))}")
        print(f"{'-' * width}")
        print(f"Largest File     : {largest['name']} ({self._format_size(largest['size'])})")
        print(f"Smallest File    : {smallest['name']} ({self._format_size(smallest['size'])})")
        print('=' * width)
