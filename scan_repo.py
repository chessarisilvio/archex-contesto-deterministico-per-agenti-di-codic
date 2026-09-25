#!/usr/bin/env python3
"""
scan_repo.py: Scan a repository for Python files, extract symbols and imports,
and build a dependency graph.

Usage:
    python scan_repo.py [repository_path] [output_path]

Writes the JSON dependency graph to output_path (default: repo_graph.json).
"""

import ast
import json
import os
import sys
from typing import Dict, List, Set, Tuple, Any


def extract_symbols_and_imports(filepath: str) -> Tuple[Set[str], List[str]]:
    """
    Extract module-level symbols (functions, classes, variables) and imports from a Python file.

    Returns:
        (symbols, imports)
        symbols: set of symbol names defined at module level
        imports: list of imported module names (as strings)
    """
    symbols = set()
    imports = []

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except (UnicodeDecodeError, IOError):
        # Skip non-text or unreadable files
        return symbols, imports

    try:
        tree = ast.parse(content, filename=filepath)
    except SyntaxError:
        # Skip files with syntax errors
        return symbols, imports

    for node in ast.walk(tree):
        # Collect module-level symbols: FunctionDef, ClassDef, Assign (for variables)
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            symbols.add(node.name)
        elif isinstance(node, ast.Assign):
            # Simple assignment: assume we are capturing variable names
            for target in node.targets:
                if isinstance(target, ast.Name):
                    symbols.add(target.id)
                # Ignore more complex assignments (e.g., a.b = 1) for simplicity

        # Collect imports
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                # We store the module name; relative imports (node.level > 0) are stored as is.
                imports.append(node.module)

    return symbols, imports


def resolve_import_to_file(import_name: str, search_dir: str, current_file: str) -> str:
    """
    Try to resolve an import to a file path within the repository.

    Returns the relative path to the file if found, otherwise None.
    """
    # Handle relative imports: e.g., from . import x -> level=1
    # We'll ignore relative imports for simplicity in this example.
    # A full implementation would resolve them relative to current_file's directory.
    if import_name.startswith('.'):
        return None

    # Convert module name to potential file paths
    # e.g., 'module' -> module.py or module/__init__.py
    parts = import_name.split('.')
    # Try as a file: module.py
    for base in [search_dir, os.path.join(search_dir, *parts[:-1]) if len(parts) > 1 else search_dir]:
        if not base:
            continue
        candidate = os.path.join(base, parts[-1] + '.py')
        if os.path.isfile(candidate):
            # Return path relative to search_dir
            return os.path.relpath(candidate, search_dir)
        # Try as a package: module/__init__.py
        candidate = os.path.join(base, parts[-1], '__init__.py')
        if os.path.isfile(candidate):
            return os.path.relpath(candidate, search_dir)

    return None


def build_dependency_graph(repo_path: str) -> Dict[str, Any]:
    """
    Walk the repository, extract symbols and imports, and build a dependency graph.

    Returns a dictionary representing the graph.
    """
    # Normalize the repo path
    repo_path = os.path.abspath(repo_path)
    if not os.path.isdir(repo_path):
        raise ValueError(f"Repository path does not exist: {repo_path}")

    # Collect all Python files in the repository
    py_files = []
    for root, dirs, files in os.walk(repo_path):
        # Skip hidden directories and common build directories
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('__pycache__', 'build', 'dist')]
        for f in files:
            if f.endswith('.py'):
                full_path = os.path.join(root, f)
                py_files.append(full_path)

    # Map from relative file path to its data
    files_data = {}
    # Map from module name (without .py) to relative file path for quick lookup
    module_to_file = {}

    for full_path in py_files:
        rel_path = os.path.relpath(full_path, repo_path)
        # Compute module name: replace path separators with dots and remove .py
        module_name = rel_path.replace(os.sep, '.')
        if module_name.endswith('.py'):
            module_name = module_name[:-3]
        module_to_file[module_name] = rel_path

        symbols, imports = extract_symbols_and_imports(full_path)
        files_data[rel_path] = {
            'symbols': sorted(list(symbols)),
            'imports': imports  # raw import strings as found
        }

    # Build dependencies: for each file, see which imports resolve to other files in the repo
    dependencies = []  # list of {"from": fileA, "to": fileB}
    for rel_path, data in files_data.items():
        for imp in data['imports']:
            resolved = resolve_import_to_file(imp, repo_path, os.path.join(repo_path, rel_path))
            if resolved and resolved in files_data:
                dependencies.append({
                    "from": rel_path,
                    "to": resolved
                })

    # Remove duplicate dependencies
    seen = set()
    unique_deps = []
    for dep in dependencies:
        key = (dep["from"], dep["to"])
        if key not in seen:
            seen.add(key)
            unique_deps.append(dep)

    graph = {
        "files": files_data,
        "dependencies": unique_deps
    }
    return graph


def main():
    if len(sys.argv) > 3:
        print("Usage: python scan_repo.py [repository_path] [output_path]", file=sys.stderr)
        sys.exit(1)

    repo_path = sys.argv[1] if len(sys.argv) >= 2 else '.'
    output_path = sys.argv[2] if len(sys.argv) == 3 else 'repo_graph.json'
    try:
        graph = build_dependency_graph(repo_path)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(graph, f, indent=2, sort_keys=True)
        print(f"Repository graph written to {output_path}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()