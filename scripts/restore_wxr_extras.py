#!/usr/bin/env python3
"""Restore published shuoshuo notes from a private WXR export without publishing other records."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from migrate_wordpress import sanitize, write_json

ROOT = Path(__file__).resolve().parents[1]
NS = {"wp": "http://wordpress.org/export/1.2/", "content": "http://purl.org/rss/1.0/modules/content/"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    raw = args.export.read_bytes()
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        parser.error("XML entity declarations are not accepted")
    xml = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "\ufffd", raw.decode("utf-8-sig"))
    root = ET.fromstring(xml)
    report = []
    mapping_path = ROOT / "static/legacy-map.json"
    mapping = json.loads(mapping_path.read_text())
    for item in root.findall("./channel/item"):
        get = lambda name: item.findtext("wp:" + name, default="", namespaces=NS)
        if get("post_type") != "shuoshuo" or get("status") != "publish" or get("post_password"):
            continue
        identifier = get("post_id")
        url = unquote(urlsplit(item.findtext("link", "")).path)
        if not url.startswith("/shuoshuo/") or ".." in Path(url).parts:
            raise ValueError("Unexpected custom post URL")
        body = item.findtext("content:encoded", "", NS)
        doc = BeautifulSoup(body, "html.parser")
        sanitize(doc)
        for heading in doc.find_all(re.compile("^h[1-6]$")):
            if not heading.get_text(strip=True):
                heading.decompose()
        front = {"title": item.findtext("title", "随记"), "date": get("post_date").replace(" ", "T") + "+08:00", "lastmod": get("post_modified").replace(" ", "T") + "+08:00", "draft": False, "type": "note", "url": url, "wordpress_id": int(identifier), "hiddenFromHomePage": True, "hiddenFromFeed": True}
        path = ROOT / "content/notes" / f"wp-{identifier}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(front, ensure_ascii=False, indent=2) + '\n<div class="note-poem">' + str(doc) + "</div>\n")
        mapping[identifier] = url
        report.append({"id": identifier, "file": str(path.relative_to(ROOT)), "url": url, "source_sha256": hashlib.sha256(body.encode()).hexdigest()})
    write_json(mapping_path, mapping)
    write_json(ROOT / "migration/reports/wxr-extra-notes.json", report)
    write_json(ROOT / "data/migration_extras.json", {"published_notes": len(report)})
    print(f"Restored {len(report)} published notes. Draft/private/password-protected records remain in the private export.")


if __name__ == "__main__":
    main()
