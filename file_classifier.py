import os
import sys
import mimetypes
import argparse
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Tuple, Any

class FileClassifier:
    def __init__(self):
        # Define file type categories
        self.categories = {
            'audio': {
                'extensions': {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'},
                'mime_patterns': ['audio/']
            },
            'video': {
                'extensions': {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.mpg'},
                'mime_patterns': ['video/']
            },
            'image': {
                'extensions': {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg', '.ico'},
                'mime_patterns': ['image/']
            },
            'document': {
                'extensions': {'.pdf', '.doc', '.docx', '.ppt', '.pptx', '.odt', '.odp'},
                'mime_patterns': ['application/pdf', 'application/msword', 'application/vnd.ms-powerpoint']
            },
            'spreadsheet': {
                'extensions': {'.xls', '.xlsx', '.ods', '.csv'},
                'mime_patterns': ['application/vnd.ms-excel', 'application/vnd.openxmlformats']
            },
            'text': {
                'extensions': {'.txt', '.md', '.rst', '.log', '.ini', '.cfg', '.conf', '.xml', '.json', '.yaml', '.yml'},
                'mime_patterns': ['text/']
            },
            'archive': {
                'extensions': {'.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'},
                'mime_patterns': ['application/zip', 'application/x-rar-compressed']
            },
            'code': {
                'extensions': {'.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.h', '.php', '.rb', '.go', '.rs'},
                'mime_patterns': ['text/x-', 'application/x-']
            },
            'executable': {
                'extensions': {'.exe', '.msi', '.deb', '.rpm', '.dmg', '.app', '.bat', '.sh'},
                'mime_patterns': ['application/x-executable', 'application/x-msdownload']
            }
        }
        # Initialize mimetypes database
        mimetypes.init()

    def classify_file(self, file_path: Path) -> str:
        """Classify a single file by type based on extension, falling back to MIME type."""
        ext = file_path.suffix.lower()
        
        # 1. Check by extension first (Fastest method)
        for category, rules in self.categories.items():
            if ext in rules['extensions']:
                return category
        
        # 2. Fallback to MIME type only if extension didn't match
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type:
            for category, rules in self.categories.items():
                for pattern in rules['mime_patterns']:
                    if mime_type.startswith(pattern):
                        return category 
        
        # If no category matches, return 'other'
        return 'other'

    def scan_directory(self, root_path: str, ignore_hidden: bool = False) -> Tuple[Dict[str, List[dict]], int]:
        """Scan directory tree and classify all files."""
        root = Path(root_path)
        if not root.exists():
            raise ValueError(f"Directory does not exist: {root_path}")
        if not root.is_dir():
            raise ValueError(f"Path is not a directory: {root_path}")
        
        results = defaultdict(list)
        total_files = 0
        
        # Use os.walk for better control over permissions and hidden files
        for dirpath, dirnames, filenames in os.walk(root):
            # Filter out hidden directories if requested (modifies dirnames in-place)
            if ignore_hidden:
                dirnames[:] = [d for d in dirnames if not d.startswith('.')]
                
            for filename in filenames:
                if ignore_hidden and filename.startswith('.'):
                    continue
                    
                file_path = Path(dirpath) / filename
                
                try:
                    if file_path.is_file():
                        file_type = self.classify_file(file_path)
                        results[file_type].append({
                            'path': str(file_path),
                            'name': file_path.name,
                            'size': file_path.stat().st_size,
                            'extension': file_path.suffix.lower()
                        })
                        total_files += 1
                except PermissionError:
                    # Skip files/folders we don't have permission to read
                    continue
                except OSError as e:
                    # Catch other OS-level errors (e.g., broken symlinks)
                    print(f"Warning: Could not process {file_path}: {e}", file=sys.stderr)
                    continue
    
        return dict(results), total_files

    def print_summary(self, results: Dict[str, List[dict]], total_files: int) -> None:
        """Print a summary of the classification results."""
        print(f"\n{'='*50}")
        print(f"FILE CLASSIFICATION SUMMARY")
        print(f"{'='*50}")
        print(f"Total files scanned: {total_files}")
        print(f"{'='*50}")
        
        for category, files in sorted(results.items()):
            count = len(files)
            percentage = (count / total_files * 100) if total_files > 0 else 0
            total_size = sum(f['size'] for f in files)
            print(f"{category.upper():<12}: {count:>4} files ({percentage:5.1f}%) - {self._format_size(total_size)}")
            
            # Show top 3 extensions for this category
            extensions = defaultdict(int)
            for file in files:
                extensions[file['extension']] += 1
             
            top_extensions = sorted(extensions.items(), key=lambda x: x[1], reverse=True)[:3]
            if top_extensions:
                ext_str = ", ".join([f"{ext}({count})" for ext, count in top_extensions])
                print(f"              Top extensions: {ext_str}")

    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"

def main():
    # Set up command line arguments
    parser = argparse.ArgumentParser(description="Scan and classify files in a directory.")
    parser.add_argument("directory", nargs="?", default=".", help="Directory path to scan (default: current directory)")
    parser.add_argument("--ignore-hidden", action="store_true", help="Ignore hidden files and directories (e.g., .git, .venv)")
    parser.add_argument("--save", action="store_true", help="Automatically save detailed results to a text file")
    
    args = parser.parse_args()
    directory_path = args.directory

    classifier = FileClassifier()

    try:
        print(f"Scanning {os.path.abspath(directory_path)}...")
        results, total_files = classifier.scan_directory(directory_path, ignore_hidden=args.ignore_hidden)
        classifier.print_summary(results, total_files)
        
        # Option to save detailed results
        save_details = args.save
        if not args.save:
            save_input = input("\nSave detailed results to file? (y/n): ").lower().strip()
            save_details = (save_input == 'y')
            
        if save_details:
            folder_name = Path(directory_path).name or "root"
            filename = f"file_classification_{folder_name}.txt"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"File Classification Report for: {os.path.abspath(directory_path)}\n")
                f.write(f"Total files: {total_files}\n\n")
                
                for category, files in sorted(results.items()):
                    f.write(f"\n{category.upper()} ({len(files)} files):\n")
                    f.write("-" * 50 + "\n")
                    for file_info in sorted(files, key=lambda x: x['path']):
                        f.write(f"{file_info['path']} ({classifier._format_size(file_info['size'])})\n")
            
            print(f"\nDetailed results saved to: {os.path.abspath(filename)}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
