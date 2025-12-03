"""
Operations Script Scanner and Indexer
Scans /integral/ops/scripts directory and indexes scripts into vector store
"""
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from .utils import logger


class ScriptScanner:
    """Scans and catalogs operations scripts from SVN/Git repositories"""

    def __init__(self, base_path: str = "/integral/ops/scripts"):
        """
        Initialize script scanner

        Args:
            base_path: Path to scripts directory (can be local or remote)
        """
        self.base_path = base_path
        self.script_extensions = ['.sh', '.py', '.pl', '.rb', '.js']

    def scan_directory(self, directory: str) -> List[Dict]:
        """
        Scan a directory for scripts

        Args:
            directory: Directory path to scan

        Returns:
            List of script metadata dictionaries
        """
        scripts = []

        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    # Check if file is a script
                    if any(file.endswith(ext) for ext in self.script_extensions):
                        file_path = os.path.join(root, file)
                        script_info = self.parse_script(file_path, directory)
                        if script_info:
                            scripts.append(script_info)

            logger.info(f"Scanned {directory}: found {len(scripts)} scripts")
            return scripts

        except Exception as e:
            logger.error(f"Error scanning directory {directory}: {e}")
            return []

    def parse_script(self, file_path: str, base_dir: str) -> Optional[Dict]:
        """
        Parse script file and extract metadata

        Args:
            file_path: Full path to script file
            base_dir: Base directory for relative path calculation

        Returns:
            Dictionary with script metadata
        """
        try:
            # Get relative path and category
            rel_path = os.path.relpath(file_path, base_dir)
            path_parts = rel_path.split(os.sep)

            category = path_parts[0] if len(path_parts) > 1 else "uncategorized"
            filename = os.path.basename(file_path)
            extension = os.path.splitext(filename)[1]

            # Read script content
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read(10000)  # Read first 10KB
            except Exception as e:
                logger.warning(f"Could not read {file_path}: {e}")
                return None

            # Extract metadata from script
            description = self._extract_description(content)
            functions = self._extract_functions(content, extension)
            usage = self._extract_usage(content)
            dependencies = self._extract_dependencies(content, extension)

            # Get file stats
            stat = os.stat(file_path)
            size = stat.st_size
            modified = datetime.fromtimestamp(stat.st_mtime)

            return {
                'path': file_path,
                'relative_path': rel_path,
                'filename': filename,
                'category': category,
                'extension': extension,
                'description': description,
                'functions': functions,
                'usage': usage,
                'dependencies': dependencies,
                'size': size,
                'modified': modified.isoformat(),
                'language': self._detect_language(extension)
            }

        except Exception as e:
            logger.warning(f"Error parsing script {file_path}: {e}")
            return None

    def _extract_description(self, content: str) -> str:
        """Extract description from script comments"""
        lines = content.split('\n')

        # Look for description in first 20 lines
        description_patterns = [
            r'^#\s*Description:\s*(.+)$',
            r'^#\s*Purpose:\s*(.+)$',
            r'^"""\s*(.+)"""',
            r"^'''\s*(.+)'''",
            r'^#\s+(.{20,100})$',  # Comment line with substantial text
        ]

        for i, line in enumerate(lines[:20]):
            for pattern in description_patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    return match.group(1).strip()

        return "No description available"

    def _extract_functions(self, content: str, extension: str) -> List[str]:
        """Extract function names from script"""
        functions = []

        if extension == '.sh':
            # Bash functions
            pattern = r'^function\s+(\w+)|\b(\w+)\s*\(\)\s*\{'
        elif extension == '.py':
            # Python functions
            pattern = r'^def\s+(\w+)\('
        elif extension == '.pl':
            # Perl subroutines
            pattern = r'^sub\s+(\w+)'
        else:
            return functions

        for line in content.split('\n'):
            match = re.search(pattern, line)
            if match:
                func_name = match.group(1) or match.group(2)
                if func_name and not func_name.startswith('_'):
                    functions.append(func_name)

        return functions[:20]  # Limit to first 20 functions

    def _extract_usage(self, content: str) -> str:
        """Extract usage information from script"""
        lines = content.split('\n')

        # Look for usage patterns
        usage_patterns = [
            r'^#\s*Usage:\s*(.+)$',
            r'^#\s*Example:\s*(.+)$',
            r'echo\s+"Usage:\s*(.+)"',
        ]

        for line in lines[:50]:  # Check first 50 lines
            for pattern in usage_patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    return match.group(1).strip()

        return "See script for usage"

    def _extract_dependencies(self, content: str, extension: str) -> List[str]:
        """Extract dependencies/requirements from script"""
        dependencies = []

        if extension == '.sh':
            # Common bash dependencies
            patterns = ['source ', 'curl ', 'wget ', 'jq ', 'awk ', 'sed ']
            for pattern in patterns:
                if pattern in content:
                    dependencies.append(pattern.strip())

        elif extension == '.py':
            # Python imports
            import_pattern = r'^import\s+(\w+)|^from\s+(\w+)'
            for line in content.split('\n')[:100]:
                match = re.search(import_pattern, line)
                if match:
                    module = match.group(1) or match.group(2)
                    if module:
                        dependencies.append(module)

        return list(set(dependencies))[:10]  # Unique, limit to 10

    def _detect_language(self, extension: str) -> str:
        """Detect script language from extension"""
        language_map = {
            '.sh': 'bash',
            '.py': 'python',
            '.pl': 'perl',
            '.rb': 'ruby',
            '.js': 'javascript',
        }
        return language_map.get(extension, 'unknown')

    def scan_svn_scripts(self, svn_path: str = None) -> List[Dict]:
        """
        Scan SVN repository for scripts

        Args:
            svn_path: Path to SVN working copy (defaults to /integral/ops/scripts)

        Returns:
            List of script metadata
        """
        svn_path = svn_path or self.base_path

        if not os.path.exists(svn_path):
            logger.warning(f"SVN path not found: {svn_path}")
            return []

        # Check if it's an SVN working copy
        svn_dir = os.path.join(svn_path, '.svn')
        is_svn = os.path.exists(svn_dir)

        if is_svn:
            logger.info(f"Scanning SVN working copy: {svn_path}")
            # Get SVN info
            try:
                result = subprocess.run(
                    ['svn', 'info', svn_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0:
                    logger.info(f"SVN info:\n{result.stdout}")
            except Exception as e:
                logger.warning(f"Could not get SVN info: {e}")

        # Scan directory for scripts
        return self.scan_directory(svn_path)

    def generate_script_document(self, script_info: Dict) -> str:
        """
        Generate a semantic-rich document for vector store indexing

        Args:
            script_info: Script metadata dictionary

        Returns:
            Formatted document string for embedding
        """
        doc = f"""
Operations Script: {script_info['filename']}
Category: {script_info['category']}
Path: {script_info['relative_path']}
Language: {script_info['language']}
Description: {script_info['description']}
Usage: {script_info['usage']}
Functions: {', '.join(script_info['functions'][:10]) if script_info['functions'] else 'N/A'}
Dependencies: {', '.join(script_info['dependencies']) if script_info['dependencies'] else 'N/A'}
Size: {script_info['size']} bytes
Last Modified: {script_info['modified']}
Full Path: {script_info['path']}
"""
        return doc.strip()


def scan_and_index_scripts(
    script_path: str = "/integral/ops/scripts",
    fallback_path: str = None
) -> Dict:
    """
    Scan scripts directory and return indexable data

    Args:
        script_path: Primary path to scan (e.g., /integral/ops/scripts on production)
        fallback_path: Fallback path if primary doesn't exist (e.g., local copy)

    Returns:
        Dictionary with scan results
    """
    scanner = ScriptScanner()

    # Try primary path
    if os.path.exists(script_path):
        scripts = scanner.scan_svn_scripts(script_path)
    elif fallback_path and os.path.exists(fallback_path):
        logger.info(f"Primary path not found, using fallback: {fallback_path}")
        scripts = scanner.scan_directory(fallback_path)
    else:
        # Return metadata from hardcoded knowledge (infrastructure.py)
        from .infrastructure import ScriptCategory
        return {
            "status": "metadata_only",
            "message": f"Scripts directory not accessible. Using hardcoded metadata.",
            "categories": len(ScriptCategory.CATEGORIES),
            "total_scripts": sum(cat['script_count'] for cat in ScriptCategory.CATEGORIES.values())
        }

    # Group by category
    by_category = {}
    for script in scripts:
        category = script['category']
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(script)

    return {
        "status": "success",
        "total_scripts": len(scripts),
        "categories": len(by_category),
        "scripts": scripts,
        "by_category": by_category,
        "scan_path": script_path if os.path.exists(script_path) else fallback_path
    }
