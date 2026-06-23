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
        # Define file type categories
        self.categories = {
            'audio': {'extensions': {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'}, 'mime_patterns': ['audio/']},
            'video': {'extensions': {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.mpg'}, 'mime_patterns': ['video/']},
            'image': {'extensions': {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg', '.ico'}, 'mime_patterns': ['image/']},
            'document': {'extensions': {'.pdf', '.doc', '.docx', '.ppt', '.pptx', '.odt', '.odp'}, 'mime_patterns': ['application/pdf', 'application/msword', 'application/vnd.ms-powerpoint']},
            'spreadsheet': {'extensions': {'.xls', '.xlsx', '.ods', '.csv'}, 'mime_patterns': ['application/vnd.ms-excel', 'application/vnd.openxmlformats']},
            'text': {'extensions': {'.txt', '.md', '.rst', '.log', '.ini', '.cfg', '.conf', '.xml', '.json', '.yaml', '.yml'}, 'mime_patterns': ['text/']},
            'archive': {'extensions': {'.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'}, 'mime_patterns': ['application/zip', 'application/x-rar-compressed']},
            'code': {'extensions': {'.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.h', '.php', '.rb', '.go', '.rs'}, 'mime_patterns': ['text/x-', 'application/x-']},
            'executable': {'extensions': {'.exe', '.msi', '.deb', '.rpm', '.dmg', '.app', '.bat', '.sh'}, 'mime_patterns': ['application/x-executable', 'application/x-msdownload']}
        }
        mimetypes.init()

    def classify_file(self, file_path):
        """Classify a single file by type"""
        path = Path(file_path)
        ext = path.suffix.lower()
        mime_type, _ = mimetypes.guess_type(str(file_path))
        
        for category, rules in self.categories.items():
            if ext in rules['extensions']:
                return category
            if mime_type:
                for pattern in rules['mime_patterns']:
                    if mime_type.startswith(pattern):
                        return category 
        return 'other'

    def scan_directory(self, root_path, follow_symlinks=False):
        """Scan directory tree and classify all files"""
        root = Path(root_path)
        if not root.exists():
            raise ValueError(f"Directory does not exist: {root_path}")
        if not root.is_dir():
            raise ValueError(f"Path is not a directory: {root_path}")
        
        results = defaultdict(list)
        total_files = 0
        
        for file_path in root.rglob('*'):
            if follow_symlinks and file_path.is_symlink():
                try:
                    file_path = file_path.resolve()
                except Exception:
                    continue
            
            if file_path.is_file():
                try:
                    file_type = self.classify_file(file_path)
                    results[file_type].append({
                        'path': str(file_path),
                        'name': file_path.name,
                        'size': file_path.stat().st_size,
                        'extension': file_path.suffix.lower()
                    })
                    total_files += 1
                except PermissionError:
                    continue
                    
        return dict(results), total_files

    def print_summary(self, results, total_files):
        """Print a summary of the classification results"""
        print(f"\n{'='*50}")
        print("FILE CLASSIFICATION SUMMARY")
        print(f"{'='*50}")
        print(f"Total files scanned: {total_files}")
        print(f"{'='*50}")
        
        for category, files in sorted(results.items()):
            count = len(files)
            percentage = (count / total_files * 100) if total_files > 0 else 0
            total_size = sum(f['size'] for f in files)
            print(f"{category.upper():<12}: {count:>4} files ({percentage:5.1f}%) - {self._format_size(total_size)}")
            
            extensions = defaultdict(int)
            for file in files:
                extensions[file['extension']] += 1
             
            top_extensions = sorted(extensions.items(), key=lambda x: x[1], reverse=True)[:3]
            if top_extensions:
                ext_str = ", ".join([f"{ext}({count})" for ext, count in top_extensions])
                print(f"              Top extensions: {ext_str}")

    def _format_size(self, size_bytes):
        """Format file size in human-readable format"""
        if size_bytes == 0:
            return "0 B"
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

    def scan(self, root_path, follow_symlinks=False):
        print(f"Scanning {os.path.abspath(root_path)}... Please wait.")
        self.scanned_path = os.path.abspath(root_path)
        self.results, self.total_files = self.scan_directory(root_path, follow_symlinks)
        print(f"Scan complete! Found {self.total_files} files.")
        
        # Automatically print the summary after scanning
        self.print_summary(self.results, self.total_files)
        
        return self.results, self.total_files

    def show_largest_files(self, top_n=10):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        all_files = []
        for cat, files in self.results.items():
            for f in files:
                all_files.append((f['name'], f['path'], f['size'], cat))
                
        all_files.sort(key=lambda x: x[2], reverse=True)
        
        print(f"\n--- TOP {top_n} LARGEST FILES ---")
        for i, (name, path, size, cat) in enumerate(all_files[:top_n], 1):
            print(f"{i:2}. [{cat.upper():<11}] {self._format_size(size):>8} | {name}")
            print(f"    Path: {path}")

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
            "categories": self.results
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        print(f"Successfully exported to {os.path.abspath(filename)}")

    def export_to_csv(self, filename=None):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        if not filename:
            folder_name = Path(self.scanned_path).name or "root"
            filename = f"report_{folder_name}.csv"
            
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Category', 'Name', 'Extension', 'Size (Bytes)', 'Size (Human)', 'Path'])
            
            for category, files in self.results.items():
                for file in sorted(files, key=lambda x: x['size'], reverse=True):
                    writer.writerow([
                        category,
                        file['name'],
                        file['extension'],
                        file['size'],
                        self._format_size(file['size']),
                        file['path']
                    ])
        print(f"Successfully exported to {os.path.abspath(filename)}")

    def browse_category(self):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        categories = sorted(self.results.keys())
        print("\n--- AVAILABLE CATEGORIES ---")
        for i, cat in enumerate(categories, 1):
            print(f"{i}. {cat.upper()} ({len(self.results[cat])} files)")
            
        choice = input("\nEnter category name or number to browse: ").strip().lower()
        
        selected_cat = None
        if choice.isdigit() and 1 <= int(choice) <= len(categories):
            selected_cat = categories[int(choice) - 1]
        elif choice in categories:
            selected_cat = choice
            
        if not selected_cat:
            print("Invalid selection.")
            return
            
        files = sorted(self.results[selected_cat], key=lambda x: x['size'], reverse=True)
        print(f"\n--- FILES IN '{selected_cat.upper()}' (Sorted by Size) ---")
        for f in files:
            print(f"[{self._format_size(f['size']):>8}] {f['name']}")

    def show_detailed_statistics(self):
        if not self.results:
            print("No data available. Please scan a directory first.")
            return
            
        all_files = [f for files in self.results.values() for f in files]
        if not all_files:
            print("No files found in the scanned directory.")
            return

        total_size = sum(f['size'] for f in all_files)
        avg_size = total_size / len(all_files)
        largest = max(all_files, key=lambda x: x['size'])
        smallest = min(all_files, key=lambda x: x['size'])
        unique_exts = len(set(f['extension'] for f in all_files))
        
        print("\n" + "="*50)
        print("DETAILED STATISTICS")
        print("="*50)
        print(f"Scanned Path     : {self.scanned_path}")
        print(f"Total Files      : {self.total_files}")
        print(f"Total Size       : {self._format_size(total_size)}")
        print(f"Average File Size: {self._format_size(avg_size)}")
        print(f"Unique Extensions: {unique_exts}")
        print("-" * 50)
        print(f"Largest File     : {largest['name']} ({self._format_size(largest['size'])})")
        print(f"Smallest File    : {smallest['name']} ({self._format_size(smallest['size'])})")
        print("="*50)


def main():
    # Allow directory to be passed as a command-line parameter
    parser = argparse.ArgumentParser(description="Advanced File Classifier")
    parser.add_argument('directory', nargs='?', default='.', help='Directory path to scan (default: current directory)')
    args = parser.parse_args()
    
    classifier = AdvancedFileClassifier()
    
    # Scan the directory provided as parameter (or default to '.')
    classifier.scan(args.directory)
    
    # Interactive menu for further actions
    while True:
        print("\n" + "="*30)
        print("  ADVANCED FILE CLASSIFIER  ")
        print("="*30)
        print("1. Scan Another Directory")
        print("2. Show Largest Files")
        print("3. Show Detailed Statistics")
        print("4. Browse by Category")
        print("5. Export to JSON")
        print("6. Export to CSV")
        print("7. Exit")
        
        choice = input("\nSelect an option (1-7): ").strip()
        
        if choice == '1':
            path = input("Enter directory path (or press Enter for current): ").strip()
            if not path: path = "."
            classifier.scan(path)
        elif choice == '2':
            n = input("How many top files to show? (Default 10): ").strip()
            n = int(n) if n.isdigit() else 10
            classifier.show_largest_files(n)
        elif choice == '3':
            classifier.show_detailed_statistics()
        elif choice == '4':
            classifier.browse_category()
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
