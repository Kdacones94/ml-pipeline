#!/usr/bin/env python3


import os
import re
from pathlib import Path

# Directories and file extensions to ignore during scanning
IGNORED_DIRS = {
    ".git",
    ".github",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
}

IGNORED_FILES = {"todo.txt", "extract_todos.py"}
TODO_FILE_PATH = "todo.txt"

# Regular expression to match '# TODO' comments (case-insensitive)
TODO_PATTERN = re.compile(r"#\s*TODO[:\s]?(.*)", re.IGNORECASE)


def read_existing_todos(todo_file_path: str) -> set:
    """Reads existing TODO items from todo.py to prevent duplicate entries."""
    existing_items = set()
    if not os.path.exists(todo_file_path):
        return existing_items

    try:
        with open(todo_file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line_str = line.strip()
                # Store unique identifier based on file, line, and message
                if line_str.startswith("# [") or line_str.startswith('"""'):
                    existing_items.add(line_str)
    except Exception as e:
        print(f"[Warning] Error reading {todo_file_path}: {e}")

    return existing_items


def scan_files_for_todos(root_dir: str = ".") -> list:
    """Scans all non-ignored files in the repository for # TODO comments."""
    found_todos = []

    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Filter out ignored directories in-place
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]

        for filename in filenames:
            if filename in IGNORED_FILES:
                continue

            file_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(file_path, root_dir)

            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_number, line in enumerate(f, start=1):
                        match = TODO_PATTERN.search(line)
                        if match:
                            todo_text = match.group(1).strip()
                            if not todo_text:
                                todo_text = "No description provided"

                            entry_formatted = (
                                f"# [{rel_path}:{line_number}] {todo_text}"
                            )
                            found_todos.append(
                                (rel_path, line_number, todo_text, entry_formatted)
                            )
            except Exception:
                # Skip binary files or unreadable files gracefully
                continue

    return found_todos


def update_todo_file(found_todos: list, todo_file_path: str = TODO_FILE_PATH):
    """Creates todo.py if missing and appends new TODO items."""
    existing_items = read_existing_todos(todo_file_path)
    new_entries = []

    for rel_path, line_num, todo_text, entry_formatted in found_todos:
        if entry_formatted not in existing_items:
            new_entries.append((rel_path, line_num, todo_text, entry_formatted))

    if not new_entries:
        print("✅ No new # TODO comments found. todo.py is up to date.")
        return False

    # Initialize todo.py if it does not exist
    if not os.path.exists(todo_file_path):
        with open(todo_file_path, "w", encoding="utf-8") as f:
            f.write('"""\ntodo.py\nAutomatically generated TODO tracker file.\n"""\n\n')
            f.write("TODO_LIST = [\n")
            f.write("]\n")

    # Read existing content to append new items cleanly
    with open(todo_file_path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.splitlines()

    # Locate where TODO_LIST array is defined or append at bottom
    list_end_idx = -1
    for idx, line in enumerate(lines):
        if line.strip() == "]":
            list_end_idx = idx

    new_lines = []
    for rel_path, line_num, todo_text, entry_formatted in new_entries:
        dict_entry = (
            f'    {{"file": "{rel_path}", "line": {line_num}, "task": "{todo_text}"}},'
        )
        new_lines.append(f"    # TODO [{rel_path}:{line_num}]")
        new_lines.append(dict_entry)
        print(f"➕ Added new TODO: {entry_formatted}")

    if list_end_idx != -1:
        # Insert before closing bracket of TODO_LIST
        lines[list_end_idx:list_end_idx] = new_lines
    else:
        # Append to end of file
        lines.extend(new_lines)

    with open(todo_file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"🎉 Updated '{todo_file_path}' with {len(new_entries)} new TODO item(s).")
    return True


if __name__ == "__main__":
    todos = scan_files_for_todos(".")
    update_todo_file(todos)
