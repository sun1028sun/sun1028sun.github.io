#!/usr/bin/env python3
"""Compare an extracted private uploads backup with local migrated files.

Read-only: never extracts archives, overwrites website files or publishes private files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("uploads", type=Path, help="Extracted wp-content/uploads directory")
    args = parser.parse_args()
    source = args.uploads.resolve()
    if not source.is_dir():
        parser.error("Provide a directory, not an archive")
    destination = ROOT / "static/wp-content/uploads"
    missing, different, matching = [], [], 0
    for file in source.rglob('*'):
        if not file.is_file() or file.is_symlink() or file.name in {'.DS_Store', '.htaccess', 'index.php', 'index.html'}:
            continue
        relative = file.relative_to(source)
        if not (destination / relative).is_file():
            missing.append(relative.as_posix())
        elif sha(file) != sha(destination / relative):
            different.append(relative.as_posix())
        else:
            matching += 1
    report = {"matching": matching, "missing_local": missing, "different_bytes": different, "note": "Missing originals or size variants need review; executable/private backup files must not be copied wholesale into the public site."}
    path = ROOT / "migration/reports/uploads-audit.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(missing or different))


if __name__ == '__main__':
    sys.exit(main())
