#!/usr/bin/env python3
"""Compare a private WordPress WXR export with the public migration snapshot.

No private content is emitted or published. The report contains only counts and IDs.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
WP = {"wp": "http://wordpress.org/export/1.2/"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, help="Local WordPress XML/WXR export")
    args = parser.parse_args()
    content = args.export.read_bytes()
    if b"<!DOCTYPE" in content.upper() or b"<!ENTITY" in content.upper():
        parser.error("XML entity declarations are not accepted")
    # Real WXR exports may contain XML 1.0-illegal controls inside code examples.
    # Keep the original bytes untouched and repair only the in-memory audit copy.
    xml = content.decode("utf-8-sig")
    illegal = re.findall(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", xml)
    xml = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "\ufffd", xml)
    root = ET.fromstring(xml)
    items = root.findall("./channel/item")
    nonpublic_parents = {
        item.findtext("wp:post_id", namespaces=WP)
        for item in items
        if item.findtext("wp:post_type", namespaces=WP) == "post"
        and (item.findtext("wp:status", namespaces=WP) != "publish" or item.findtext("wp:post_password", namespaces=WP))
    }
    counts = Counter()
    public = {"post": set(), "page": set(), "attachment": set()}
    protected_ids = []
    comment_ids = set()
    excluded_attachments = []
    for item in items:
        get = lambda name: item.findtext("wp:" + name, default="", namespaces=WP)
        kind, status, identifier = get("post_type"), get("status"), get("post_id")
        counts[kind + ":" + status] += 1
        protected = bool(get("post_password"))
        if protected:
            protected_ids.append(identifier)
        attachment_to_nonpublic = kind == "attachment" and get("post_parent") in nonpublic_parents
        if attachment_to_nonpublic:
            excluded_attachments.append(identifier)
        if kind in public and not protected and not attachment_to_nonpublic and (status == "publish" or (kind == "attachment" and status == "inherit")):
            public[kind].add(identifier)
        for comment in item.findall("wp:comment", WP):
            if comment.findtext("wp:comment_approved", namespaces=WP) == "1":
                comment_ids.add(comment.findtext("wp:comment_id", namespaces=WP))
    differences = {}
    for kind, endpoint in [("post", "posts"), ("page", "pages"), ("attachment", "media")]:
        snapshot = ROOT / f"migration/inbox/{endpoint}.json"
        api_rows = json.loads(snapshot.read_text()) if snapshot.exists() else []
        imported = {str(item['id']) for item in api_rows if not item.get('content', {}).get('protected') and not (kind == 'attachment' and str(item.get('post')) in nonpublic_parents)}
        differences[kind] = {"xml_public_count": len(public[kind]), "api_count_raw": len(api_rows), "api_public_comparable_count": len(imported), "in_xml_missing_from_api": sorted(public[kind] - imported), "in_api_missing_from_xml": sorted(imported - public[kind])}
    comments = ROOT / "migration/inbox/comments.json"
    api_comments = {str(x['id']) for x in json.loads(comments.read_text())} if comments.exists() else set()
    report = {"source_sha256": hashlib.sha256(content).hexdigest(), "xml_controls_repaired_in_memory": dict(Counter(f"U+{ord(c):04X}" for c in illegal)), "export_status_counts": dict(counts), "password_protected_ids_not_for_publication": protected_ids, "attachment_ids_with_nonpublic_parent": excluded_attachments, "collections": differences, "comments": {"xml_approved_count": len(comment_ids), "api_public_count": len(api_comments), "xml_missing_from_api": sorted(comment_ids - api_comments), "api_missing_from_xml": sorted(api_comments - comment_ids)}}
    path = ROOT / "migration/reports/wxr-audit.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    inconsistent = any(value["in_xml_missing_from_api"] or value["in_api_missing_from_xml"] for value in differences.values()) or comment_ids != api_comments
    return int(inconsistent)


if __name__ == "__main__":
    sys.exit(main())
