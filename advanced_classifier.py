import os
import sys
import json
import csv
import mimetypes
import argparse
from pathlib import Path
from collections import defaultdict

class FileClassifier:
    def __init__(self):
        # Default categories (used if no config file is provided)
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
                print(f"✅ Successfully loaded custom configuration from '{config_path}'")
            else:
                print("⚠️ Warning: 'categories' key not found in config file. Using defaults.")
        except FileNotFoundError:
            print(f"❌ Error: Config file '{config_path}' not found. Using defaults.")
        except json.JSONDecodeError:
            print(f"❌ Error: '{config_path}' is not valid JSON. Using defaults.")

    def classify_file(self, file_path):
        """Classify a single file and return category, mime_type, and mime_subtype."""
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
        """Scan directory tree and classify all files."""
        root = Path(root_path)
        if not root.exists():
            raise ValueError(f"Directory does not exist: {root_path}")
        if not root.is_dir():
            raise ValueError(f"Path is not a directory: {root_path}")
        
        results = defaultdict(list)
        total_files = 0
        
        for file_path in root.rglob('*'):
            # 1. Ignore hidden files and directories if requested
            if ignore_hidden:
                if any(part.startswith('.') for part in file_path.relative_to(root).parts):
                    continue
            
            # 2. Handle symlinks
            if follow_symlinks and file_path.is_symlink():
                try:
                    file_path = file_path.resolve()
                except Exception:
                    continue
            
            if file_path.is_file():
                try:
                    file_type, mime_type, mime_subtype = self.classify_file(file_path)
                    results[file_type].append({
                        'path': str(file_path),
                        'name': file_path.name,
                        'size': file_path.stat().st_size,
                        'extension': file_path.suffix.lower() or 'no_extension',
                        'mime_type': mime_type,
                        'mime_subtype': mime_subtype
                    })
                    total_files += 1
                except PermissionError:
                    continue
                    
        return dict(results), total_files

    def _format_size(self, size_bytes):
        """Format file size in human-readable format."""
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
        """Scan directory and automatically print the basic summary."""
        print(f"\nScanning {os.path.abspath(root_path)}... Please wait.")
        self.scanned_path = os.path.abspath(root_path)
        self.results, self.total_files = self.scan_directory(root_path, follow_symlinks, ignore_hidden)
        print(f"Scan complete! Found {self.total_files} files.")

    def _build_hierarchy(self):
        """Builds the nested dictionary structure for JSON and Hierarchy display."""
        hierarchy = {}
        for category, files in self.results.items():
            hierarchy[category] = {}
            for f in files:
                m_type = f.get('mime_type', 'unknown')
                m_sub = f.get('mime_subtype', 'unknown')
                ext = f.get('extension', 'no_extension')

                if m_type not in hierarchy[category]:
                    hierarchy[category][m_type] = {}
                if m_sub not in hierarchy[category][m_type]:
                    hierarchy[category][m_type][m_sub] = {}
                if ext not in hierarchy[category][m_type][m_sub]:
                    hierarchy[category][m_type][m_sub][ext] = []

                hierarchy[category][m_type][m_sub][ext].append({
                    'name': f['name'],
                    'path': f['path'],
                    'size': f['size']
                })
        return hierarchy

    def show_full_hierarchy(self):
        """Print the console output grouped by Category -> Type -> Subtype -> Extension."""
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
        hierarchy = self._build_hierarchy()
        print(f"\n{'='*60}")
        print("FULL FILE HIERARCHY (Category > Type > Subtype > Ext)")
        print(f"{'='*60}")
        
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
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        all_files = [f for files in self.results.values() for f in files]
        all_files.sort(key=lambda x: x['size'], reverse=True)
        
        print(f"\n--- TOP {top_n} LARGEST FILES ---")
        for i, f in enumerate(all_files[:top_n], 1):
            print(f"{i:2}. [{f['mime_type']}/{f['mime_subtype']}] {self._format_size(f['size']):>8} | {f['name']}")
            print(f"    Path: {f['path']}")

    def export_to_json(self, filename=None):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        if not filename:
            folder_name = Path(self.scanned_path).name or "root"
            filename = f"report_{folder_name}.json"
            
        data = {
            "metadata": {
                "scanned_path": self.scanned_path,
                "total_files": self.total_files
            },
            "hierarchy": self._build_hierarchy()
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        print(f"Successfully exported hierarchical JSON to {os.path.abspath(filename)}")

    def export_to_csv(self, filename=None):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        if not filename:
            folder_name = Path(self.scanned_path).name or "root"
            filename = f"report_{folder_name}.csv"
            
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Category', 'MIME Type', 'MIME Subtype', 'Extension', 'Name', 'Size (Bytes)', 'Size (Human)', 'Path'])
            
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
                        file['path']
                    ])
        print(f"Successfully exported CSV to {os.path.abspath(filename)}")

    def show_detailed_statistics(self):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        all_files = [f for files in self.results.values() for f in files]
        if not all_files:
            print("No files found.")
            return

        total_size = sum(f['size'] for f in all_files)
        avg_size = total_size / len(all_files)
        largest = max(all_files, key=lambda x: x['size'])
        smallest = min(all_files, key=lambda x: x['size'])
        
        print("\n" + "="*50)
        print("DETAILED STATISTICS")
        print("="*50)
        print(f"Scanned Path     : {self.scanned_path}")
        print(f"Total Files      : {self.total_files}")
        print(f"Total Size       : {self._format_size(total_size)}")
        print(f"Average File Size: {self._format_size(avg_size)}")
        print("-" * 50)
        print(f"Largest File     : {largest['name']} ({self._format_size(largest['size'])})")
        print(f"Smallest File    : {smallest['name']} ({self._format_size(smallest['size'])})")
        print("="*50)


def main():
    parser = argparse.ArgumentParser(description="Advanced File Classifier")
    parser.add_argument('directory', nargs='?', default='.', help='Directory path to scan')
    parser.add_argument('-c', '--config', type=str, help='Path to custom JSON configuration file')
    
    # New parameters for symlinks and hidden files
    parser.add_argument('--follow-symlinks', action='store_true', help='Follow symbolic links')
    parser.add_argument('--no-follow-symlinks', dest='follow_symlinks', action='store_false', help='Do not follow symbolic links (default)')
    parser.add_argument('--no-scan-hidden', action='store_true', help='Ignore hidden files and directories (e.g., .git, .venv)')
    parser.set_defaults(follow_symlinks=False)
    
    args = parser.parse_args()
    
    classifier = AdvancedFileClassifier()
    
    # Load custom config if provided
    if args.config:
        classifier.load_config(args.config)
    elif os.path.exists('config.json'):
        classifier.load_config('config.json')

    # Initial scan using CLI arguments
    classifier.scan(args.directory, follow_symlinks=args.follow_symlinks, ignore_hidden=args.no_scan_hidden)
    
    # Streamlined Interactive Menu
    while True:
        print("\n" + "="*35)
        print("  ADVANCED FILE CLASSIFIER MENU  ")
        print("="*35)
        print("1. Scan Another Directory")
        print("2. Show Full Hierarchy (Type/Subtype/Ext)")
        print("3. Show Largest Files")
        print("4. Show Detailed Statistics")
        print("5. Export to JSON (Hierarchical)")
        print("6. Export to CSV (Flat)")
        print("7. Exit")
        
        choice = input("\nSelect an option (1-7): ").strip()
        
        if choice == '1':
            path = input("Enter directory path (or press Enter for current): ").strip()
            if not path: path = "."
            
            # Prompt for scan options in interactive mode
            follow_input = input("Follow symlinks? (y/n) [default: n]: ").strip().lower()
            follow = follow_input == 'y'
            
            hidden_input = input("Ignore hidden files? (y/n) [default: n]: ").strip().lower()
            ignore_hidden = hidden_input == 'y'
            
            classifier.scan(path, follow_symlinks=follow, ignore_hidden=ignore_hidden)
        elif choice == '2':
            classifier.show_full_hierarchy()
        elif choice == '3':
            n = input("How many top files to show? (Default 10): ").strip()
            n = int(n) if n.isdigit() else 10
            classifier.show_largest_files(n)
        elif choice == '4':
            classifier.show_detailed_statistics()
        elif choice == '5':
            classifier.export_to_json()
        elif choice == '6':
            classifier.export_to_csv()
        elif choice == '7':
            print("Goodbye!")
            break
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    main()
