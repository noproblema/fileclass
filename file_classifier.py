import os
import mimetypes
from pathlib import Path
from collections import defaultdict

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
        
        # Initialize mimetypes
        mimetypes.init()

    def classify_file(self, file_path):
        """Classify a single file by type"""
        path = Path(file_path)
        
        # Get file extension
        ext = path.suffix.lower()
        
        # Get MIME type
        mime_type, _ = mimetypes.guess_type(file_path)
        
        # Check each category
        for category, rules in self.categories.items():
            # Check by extension
            if ext in rules['extensions']:
                return category
            
            # Check by MIME type
            if mime_type:
                for pattern in rules['mime_patterns']:
                    if mime_type.startswith(pattern):
                        return category
        
        # If no category matches, return 'other'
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
                except:
                    continue
            
            if file_path.is_file():
                file_type = self.classify_file(file_path)
                results[file_type].append({
                    'path': str(file_path),
                    'name': file_path.name,
                    'size': file_path.stat().st_size,
                    'extension': file_path.suffix.lower()
                })
                total_files += 1
        
        return dict(results), total_files

    def print_summary(self, results, total_files):
        """Print a summary of the classification results"""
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
            
            # Show top 5 extensions for this category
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

# Usage example
def main():
    classifier = FileClassifier()
    
    # Scan current directory
    directory_path = input("Enter directory path (or press Enter for current directory): ").strip()
    if not directory_path:
        directory_path = "."
    
    try:
        results, total_files = classifier.scan_directory(directory_path)
        classifier.print_summary(results, total_files)
        
        # Option to save detailed results
        save_details = input("\nSave detailed results to file? (y/n): ").lower().strip()
        if save_details == 'y':
            filename = f"file_classification_{Path(directory_path).name}.txt"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"File Classification Report for: {directory_path}\n")
                f.write(f"Total files: {total_files}\n\n")
                
                for category, files in sorted(results.items()):
                    f.write(f"\n{category.upper()} ({len(files)} files):\n")
                    f.write("-" * 50 + "\n")
                    for file_info in sorted(files, key=lambda x: x['path']):
                        f.write(f"{file_info['path']} ({classifier._format_size(file_info['size'])})\n")
            
            print(f"Detailed results saved to: {filename}")
    
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
