#!/usr/bin/env python3
"""Stream a private uploads archive and compare published local assets byte for byte."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import tarfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    manifest = json.loads((ROOT / "migration/reports/media-manifest.json").read_text())
    wanted = defaultdict(list)
    for url, entry in manifest.items():
        parsed = urlsplit(url)
        if not entry.get("ok") or parsed.hostname not in {"sun1028.top", "www.sun1028.top", "39.107.115.191"}:
            continue
        prefix = "/wp-content/uploads/"
        if unquote(parsed.path).startswith(prefix):
            wanted[unquote(parsed.path).removeprefix(prefix)].append((url, entry["sha256"]))
    verified, mismatches, seen = [], [], set()
    archive_files = 0
    archive_bytes = 0
    inventory = []
    with tarfile.open(args.archive, "r|gz") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            if name.startswith("/") or ".." in Path(name).parts or member.issym() or member.islnk():
                raise ValueError("Unsafe archive member")
            if not member.isfile():
                continue
            archive_files += 1
            archive_bytes += member.size
            stream = archive.extractfile(member)
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
            checksum = digest.hexdigest()
            inventory.append({"path": name, "bytes": member.size, "sha256": checksum})
            if name in wanted:
                seen.add(name)
                for url, expected in wanted[name]:
                    if checksum == expected:
                        verified.append(url)
                    else:
                        mismatches.append({"url": url, "archive_path": name})
    missing = sorted(set(wanted) - seen)
    report = {"archive_files": archive_files, "archive_bytes": archive_bytes, "published_upload_url_records": sum(map(len, wanted.values())), "verified_url_records": len(verified), "verified_unique_paths": len(seen), "missing_from_backup": missing, "different_bytes": mismatches, "unused_variants_retained_in_private_backup": archive_files - len(seen)}
    report_dir = ROOT / "migration/reports"
    (report_dir / "uploads-backup-inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n")
    (report_dir / "uploads-backup-validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(missing or mismatches))


if __name__ == "__main__":
    sys.exit(main())
