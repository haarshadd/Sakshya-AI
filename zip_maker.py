import os
import zipfile
from pathlib import Path

# Run this script from your project root
PROJECT_DIR = Path.cwd()
OUTPUT_ZIP = PROJECT_DIR.parent / f"{PROJECT_DIR.name}_AI_Upload.zip"

# Directories to exclude
EXCLUDE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".idea",
    ".vscode",
    "dist",
    "build",
    "logs",
    "outputs",
    "temp",
    "tmp",
    "recordings",
    "uploads",
}

# Files and extensions to exclude
EXCLUDE_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "secrets.toml",
    "credentials.json",
    "token.json",
    "Thumbs.db",
    ".DS_Store",
}

EXCLUDE_EXTENSIONS = {
    ".pyc",
    ".pyo",
    ".log",
    ".zip",
    ".rar",
    ".7z",
    ".tar",
}

# Additional patterns
EXCLUDE_PREFIXES = (
    ".env.",
)

included = []
excluded = []

with zipfile.ZipFile(
    OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
) as archive:

    for file in PROJECT_DIR.rglob("*"):

        if not file.is_file():
            continue

        relative = file.relative_to(PROJECT_DIR)

        if file == OUTPUT_ZIP:
            continue

        if any(part in EXCLUDE_DIRS for part in relative.parts):
            excluded.append(str(relative))
            continue

        if file.name in EXCLUDE_FILES:
            excluded.append(str(relative))
            continue

        if file.name.startswith(EXCLUDE_PREFIXES):
            excluded.append(str(relative))
            continue

        if file.suffix.lower() in EXCLUDE_EXTENSIONS:
            excluded.append(str(relative))
            continue

        archive.write(file, relative)
        included.append(str(relative))

print("\n========== ZIP CREATED ==========")
print(f"Output: {OUTPUT_ZIP}")
print(f"Included files: {len(included)}")
print(f"Excluded files: {len(excluded)}")
print(f"ZIP size: {OUTPUT_ZIP.stat().st_size / (1024*1024):.2f} MB")

print("\nIncluded files:")
for f in included:
    print(" +", f)

print("\nExcluded files:")
for f in excluded:
    print(" -", f)

print("\nReady for AI platform upload.")