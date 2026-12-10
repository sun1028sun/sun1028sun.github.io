#!/usr/bin/env python3
"""Preserve public WordPress view counts without exporting nonpublic records."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
WP = {"wp": "http://wordpress.org/export/1.2/"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("home_snapshot", type=Path)
    parser.add_argument("--snapshot-date", required=True, help="Date the public homepage was saved, YYYY-MM-DD")
    args = parser.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.snapshot_date):
        parser.error("snapshot-date must use YYYY-MM-DD")
    raw = args.export.read_bytes()
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        parser.error("XML entity declarations are not accepted")
    xml = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "\ufffd", raw.decode("utf-8-sig"))
    root = ET.fromstring(xml)
    public_ids = set(json.loads((ROOT / "static/legacy-map.json").read_text()))
    views = {}
    for item in root.findall("./channel/item"):
        get = lambda name: item.findtext("wp:" + name, default="", namespaces=WP)
        identifier = get("post_id")
        if identifier not in public_ids or get("status") != "publish" or get("post_password"):
            continue
        for meta in item.findall("wp:postmeta", WP):
            if meta.findtext("wp:meta_key", namespaces=WP) != "views":
                continue
            value = meta.findtext("wp:meta_value", default="", namespaces=WP).strip()
            if value.isdecimal():
                views[identifier] = int(value)
    footer = BeautifulSoup(args.home_snapshot.read_text(), "html.parser").select_one("footer")
    match = re.search(r"总访问量\s*([\d,]+)\s*次", footer.get_text(" ", strip=True) if footer else "")
    if not match:
        parser.error("The public homepage snapshot has no total view count")
    record = {
        "source": "WordPress public footer and WXR export",
        "snapshotDate": args.snapshot_date,
        "siteViews": int(match.group(1).replace(",", "")),
        "posts": views,
    }
    (ROOT / "data/legacy_stats.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    print(f"Preserved {len(views)} public reading counters; historical site views: {record['siteViews']}")


if __name__ == "__main__":
    main()
