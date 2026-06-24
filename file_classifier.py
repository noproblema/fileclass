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

import os
import json
import csv
import mimetypes
from pathlib import Path
from collections import defaultdict

class FileClassifier:
    def __init__(self):
        self.categories = {
            'audio': {'extensions': {'.mp3', '.wav', '.flac'}, 'mime_types': {'audio'}, 'mime_subtypes': set()},
            'video': {'extensions': {'.mp4', '.avi', '.mkv'}, 'mime_types': {'video'}, 'mime_subtypes': set()},
            'image': {'extensions': {'.jpg', '.jpeg', '.png', '.gif'}, 'mime_types': {'image'}, 'mime_subtypes': set()},
            'document': {'extensions': {'.pdf', '.doc', '.docx'}, 'mime_types': {'application'}, 'mime_subtypes': {'pdf', 'msword'}},
            'text': {'extensions': {'.txt', '.md', '.log'}, 'mime_types': {'text'}, 'mime_subtypes': set()},
            'archive': {'extensions': {'.zip', '.rar', '.7z', '.tar'}, 'mime_types': {'application'}, 'mime_subtypes': {'zip', 'x-tar'}},
            'code': {'extensions': {'.py', '.js', '.html', '.css'}, 'mime_types': {'text', 'application'}, 'mime_subtypes': {'x-python', 'javascript'}},
            'executable': {'extensions': {'.exe', '.msi', '.sh'}, 'mime_types': {'application'}, 'mime_subtypes': {'x-executable', 'x-msdownload'}}
        }
        mimetypes.init()

    def load_config(self, config_path):
        """Loads custom categories from a JSON configuration file."""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            if 'categories' in config_data:
                self.categories = {}
                for cat_name, rules in config_data['categories'].items():
                    self.categories[cat_name] = {
                        'extensions': set(rules.get('extensions', [])),
                        'mime_types': set(rules.get('mime_types', [])),
                        'mime_subtypes': set(rules.get('mime_subtypes', []))
                    }
        except Exception:
            pass

    def classify_file(self, file_path):
        path = Path(file_path)
        ext = path.suffix.lower()
        mime_str, _ = mimetypes.guess_type(str(file_path))
        if mime_str and '/' in mime_str:
            mime_type, mime_subtype = mime_str.split('/', 1)
        else:
            mime_type = mime_str if mime_str else 'unknown'
            mime_subtype = 'unknown'
        
        for category, rules in self.categories.items():
            if ext in rules['extensions']:
                return category, mime_type, mime_subtype
            if mime_type in rules['mime_types']:
                if not rules['mime_subtypes']:
                    return category, mime_type, mime_subtype
                else:
                    if mime_subtype:
                        for sub_pattern in rules['mime_subtypes']:
                            if mime_subtype == sub_pattern or mime_subtype.startswith(sub_pattern):
                                return category, mime_type, mime_subtype
        return 'other', mime_type, mime_subtype

    def scan_directory(self, root_path, follow_symlinks=False, ignore_hidden=False):
        root = Path(root_path)
        if not root.exists() or not root.is_dir():
            raise ValueError(f"Invalid directory: {root_path}")
        
        results = defaultdict(list)
        total_files = 0
        
        for file_path in root.rglob('*'):
            if ignore_hidden and any(part.startswith('.') for part in file_path.relative_to(root).parts):
                continue
            if follow_symlinks and file_path.is_symlink():
                try: file_path = file_path.resolve()
                except Exception: continue
            
            if file_path.is_file():
                try:
                    file_type, mime_type, mime_subtype = self.classify_file(file_path)
                    results[file_type].append({
                        'path': str(file_path), 'name': file_path.name,
                        'size': file_path.stat().st_size,
                        'extension': file_path.suffix.lower() or 'no_extension',
                        'mime_type': mime_type, 'mime_subtype': mime_subtype
                    })
                    total_files += 1
                except PermissionError:
                    continue
        return dict(results), total_files

    def _format_size(self, size_bytes):
        if size_bytes == 0: return "0 B"
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"


class AdvancedFileClassifier(FileClassifier):
    def __init__(self):
        super().__init__()
        self.results = {}
        self.total_files = 0
        self.scanned_path = ""

    def scan(self, root_path, follow_symlinks=False, ignore_hidden=False):
        self.scanned_path = os.path.abspath(root_path)
        self.results, self.total_files = self.scan_directory(root_path, follow_symlinks, ignore_hidden)

    def print_basic_summary(self):
        print(f"\n{'='*50}\nFILE CLASSIFICATION SUMMARY\n{'='*50}")
        print(f"Total files scanned: {self.total_files}\n{'='*50}")
        for category, files in sorted(self.results.items()):
            count = len(files)
            percentage = (count / self.total_files * 100) if self.total_files > 0 else 0
            total_size = sum(f['size'] for f in files)
            print(f"{category.upper():<12}: {count:>4} files ({percentage:5.1f}%) - {self._format_size(total_size)}")

    def _build_hierarchy(self):
        hierarchy = {}
        for category, files in self.results.items():
            hierarchy[category] = {}
            for f in files:
                m_type, m_sub, ext = f.get('mime_type', 'unknown'), f.get('mime_subtype', 'unknown'), f.get('extension', 'no_extension')
                hierarchy[category].setdefault(m_type, {}).setdefault(m_sub, {}).setdefault(ext, []).append({'name': f['name'], 'path': f['path'], 'size': f['size']})
        return hierarchy

    def show_full_hierarchy(self):
        hierarchy = self._build_hierarchy()
        print(f"\n{'='*60}\nFULL FILE HIERARCHY (Category > Type > Subtype > Ext)\n{'='*60}")
        for cat, types in hierarchy.items():
            print(f"\n[{cat.upper()}]")
            for m_type, subtypes in types.items():
                print(f"  ├─ Type: {m_type}")
                for m_sub, exts in subtypes.items():
                    print(f"  │  ├─ Subtype: {m_sub}")
                    for ext, files in exts.items():
                        total_size = sum(f['size'] for f in files)
                        print(f"  │  │  ├─ Ext: {ext:<10} | {len(files):>4} files | {self._format_size(total_size)}")

    def show_largest_files(self, top_n=10):
        all_files = [f for files in self.results.values() for f in files]
        all_files.sort(key=lambda x: x['size'], reverse=True)
        print(f"\n--- TOP {top_n} LARGEST FILES ---")
        for i, f in enumerate(all_files[:top_n], 1):
            print(f"{i:2}. [{f['mime_type']}/{f['mime_subtype']}] {self._format_size(f['size']):>8} | {f['name']}")
            print(f"    Path: {f['path']}")

    def export_to_json(self, filename=None):
        if not filename:
            filename = f"report_{Path(self.scanned_path).name or 'root'}.json"
        data = {"metadata": {"scanned_path": self.scanned_path, "total_files": self.total_files}, "hierarchy": self._build_hierarchy()}
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        print(f"Successfully exported hierarchical JSON to {os.path.abspath(filename)}")

    def export_to_csv(self, filename=None):
        if not filename:
            filename = f"report_{Path(self.scanned_path).name or 'root'}.csv"
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Category', 'MIME Type', 'MIME Subtype', 'Extension', 'Name', 'Size (Bytes)', 'Size (Human)', 'Path'])
            for category, files in self.results.items():
                for file in sorted(files, key=lambda x: x['size'], reverse=True):
                    writer.writerow([category, file.get('mime_type', 'unknown'), file.get('mime_subtype', 'unknown'), file['extension'], file['name'], file['size'], self._format_size(file['size']), file['path']])
        print(f"Successfully exported CSV to {os.path.abspath(filename)}")

    def show_detailed_statistics(self):
        all_files = [f for files in self.results.values() for f in files]
        if not all_files: return
        total_size = sum(f['size'] for f in all_files)
        largest = max(all_files, key=lambda x: x['size'])
        smallest = min(all_files, key=lambda x: x['size'])
        print(f"\n{'='*50}\nDETAILED STATISTICS\n{'='*50}")
        print(f"Scanned Path     : {self.scanned_path}")
        print(f"Total Files      : {self.total_files}")
        print(f"Total Size       : {self._format_size(total_size)}")
        print(f"Average File Size: {self._format_size(total_size / len(all_files))}")
        print(f"{'-'*50}\nLargest File     : {largest['name']} ({self._format_size(largest['size'])})")
        print(f"Smallest File    : {smallest['name']} ({self._format_size(smallest['size'])})\n{'='*50}")
