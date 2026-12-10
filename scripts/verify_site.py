#!/usr/bin/env python3
"""Fail the build for broken local URLs, missing article pages or changed code blocks."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--maintenance",
    action="store_true",
    help="Check the current site without comparing intentional edits against WordPress migration snapshots and original media checksums.",
)
args = parser.parse_args()

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
errors = []
external_media = set()
html_files = sorted(PUBLIC.rglob("*.html"))
own_hosts = {"sun1028.top", "www.sun1028.top", "sun1028sun.github.io", "localhost", "127.0.0.1"}
checked_links = 0
checked_images = 0
checked_redirects = 0


def resolve_path(value, page_url):
    value = value.strip()
    if not value or value.startswith(("#", "data:", "mailto:", "tel:", "javascript:")):
        return None
    parsed = urlsplit(urljoin(page_url, value))
    if parsed.scheme not in ("", "http", "https") or (parsed.hostname and parsed.hostname not in own_hosts):
        return None
    path = unquote(parsed.path).lstrip("/")
    target = PUBLIC / path
    if target.is_dir():
        target = target / "index.html"
    elif not target.exists() and not Path(path).suffix:
        target = target / "index.html"
    return target


for page in html_files:
    relative = page.relative_to(PUBLIC).as_posix()
    page_url = "/" + relative.removesuffix("index.html")
    doc = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    for tag in doc.find_all(["a", "img", "script", "link", "source", "video", "audio"]):
        attr = "href" if tag.name in ("a", "link") else "src"
        candidates = [tag.get(attr, "")]
        if tag.get("srcset"):
            candidates.extend(x.strip().split()[0] for x in tag["srcset"].split(",") if x.strip())
        for value in candidates:
            if tag.name in ("img", "source"):
                checked_images += 1
                if urlsplit(value).hostname and urlsplit(value).hostname not in own_hosts:
                    external_media.add(value)
            if target := resolve_path(value, page_url):
                checked_links += 1
                if not target.is_file():
                    errors.append({"page": relative, "url": value, "reason": "missing local target"})
    if not doc.title or not doc.title.get_text(strip=True):
        errors.append({"page": relative, "reason": "missing page title"})
    for meta in doc.find_all("meta"):
        if meta.get("http-equiv", "").lower() != "refresh":
            continue
        checked_redirects += 1
        match = re.fullmatch(r"\s*\d+(?:\.\d+)?\s*;\s*url\s*=\s*(.+?)\s*", meta.get("content", ""), re.I)
        destination = match.group(1).strip("\"'") if match else ""
        parsed = urlsplit(destination)
        # A production-host redirect can pass file checks yet leave localhost
        # for an unpublished page. Alias destinations must retain the origin.
        if not destination.startswith("/") or parsed.scheme or parsed.netloc:
            errors.append({"page": relative, "url": destination, "reason": "redirect must stay on the current origin"})
        elif not (target := resolve_path(destination, page_url)) or not target.is_file():
            errors.append({"page": relative, "url": destination, "reason": "missing redirect target"})

# Every imported record must be present at its original URL.
mapping_file = ROOT / "static/legacy-map.json"
if mapping_file.exists():
    mapping = json.loads(mapping_file.read_text())
    for wordpress_id, path in mapping.items():
        target = resolve_path(path, "/")
        if not target or not target.is_file():
            errors.append({"wordpress_id": wordpress_id, "url": path, "reason": "missing legacy URL"})
    search = json.loads((PUBLIC / "search.json").read_text())
    search_paths = {unquote(item["url"]) for item in search}
    for path in mapping.values():
        if unquote(path) not in search_paths:
            errors.append({"url": path, "reason": "missing from search index"})

# Compare code text and image/table counts directly with ignored WordPress snapshots.
# Available locally during migration; CI still performs all public-file checks.
audited_articles = 0
audited_code_blocks = 0
snapshot_names = () if args.maintenance else ("posts", "pages")
for name in snapshot_names:
    snapshot = ROOT / f"migration/inbox/{name}.json"
    if not snapshot.exists():
        continue
    for item in json.loads(snapshot.read_text()):
        if item.get("status") != "publish" or item.get("content", {}).get("protected") or item.get("slug") == "youlian":
            continue
        target = resolve_path(item["link"], "/")
        if not target or not target.exists():
            continue
        source = BeautifulSoup(item["content"]["rendered"], "html.parser")
        rendered = BeautifulSoup(target.read_text(), "html.parser").select_one("#article-content")
        if not rendered:
            errors.append({"wordpress_id": item["id"], "reason": "article content missing"})
            continue
        normalize = lambda text: text.replace("\r\n", "\n").replace("\r", "\n")
        before = [normalize(x.get_text()) for x in source.find_all("pre")]
        after = [normalize(x.get_text()) for x in rendered.find_all("pre")]
        if before != after:
            errors.append({"wordpress_id": item["id"], "reason": "code block text changed"})
        for tag in ("img", "table"):
            if len(source.find_all(tag)) != len(rendered.find_all(tag)):
                errors.append({"wordpress_id": item["id"], "reason": f"{tag} count changed"})
        before_text = re.sub(r"\s+", "", source.get_text())
        after_text = re.sub(r"\s+", "", rendered.get_text())
        if before_text != after_text:
            errors.append({"wordpress_id": item["id"], "reason": "article text changed"})
        audited_articles += 1
        audited_code_blocks += len(before)

manifest_file = ROOT / "migration/reports/media-manifest.json"
verified_media = 0
media_failures = []
if manifest_file.exists() and not args.maintenance:
    manifest = json.loads(manifest_file.read_text())
    for url, record in manifest.items():
        if not record["ok"]:
            media_failures.append({"url": url, "error": record.get("error")})
            continue
        target = ROOT / "static" / record["path"].lstrip("/")
        if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != record["sha256"]:
            errors.append({"url": url, "reason": "media checksum mismatch"})
        verified_media += 1

for path in [PUBLIC / "index.xml", PUBLIC / "sitemap.xml"]:
    try:
        ET.parse(path)
    except (ET.ParseError, OSError) as error:
        errors.append({"file": str(path.relative_to(ROOT)), "reason": str(error)})

# RSS links follow the final domain, while imported article identifiers stay
# stable so switching from WordPress does not assign them new feed identities.
guid_path = ROOT / "data/wordpress_guids.json"
if guid_path.exists():
    original_guids = json.loads(guid_path.read_text())
    mapping = json.loads(mapping_file.read_text())
    ids_by_path = {unquote(path): identifier for identifier, path in mapping.items()}
    try:
        channel = ET.parse(PUBLIC / "index.xml").getroot().find("channel")
        feed_host = urlsplit(channel.findtext("link", "")).hostname
        for item in channel.findall("item"):
            link = item.findtext("link", "")
            if not feed_host or urlsplit(link).hostname != feed_host:
                errors.append({"url": link, "reason": "RSS article does not use the feed domain"})
            identifier = ids_by_path.get(unquote(urlsplit(link).path))
            if identifier in original_guids:
                guid = item.find("guid")
                if guid is None or guid.text != original_guids[identifier] or guid.get("isPermaLink") != "false":
                    errors.append({"wordpress_id": identifier, "reason": "original RSS identifier changed"})
    except (ET.ParseError, OSError) as error:
        errors.append({"file": "index.xml", "reason": str(error)})

report = {"mode": "maintenance" if args.maintenance else "migration-audit", "html_pages": len(html_files), "checked_local_links": checked_links, "checked_redirects": checked_redirects, "checked_image_references": checked_images, "original_records_audited": audited_articles, "code_blocks_audited": audited_code_blocks, "media_checksums_verified": verified_media, "external_media_remaining": sorted(external_media), "media_download_failures": media_failures, "errors": errors}
report_dir = ROOT / "migration/reports"
report_dir.mkdir(parents=True, exist_ok=True)
(report_dir / "site-validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({key: value for key, value in report.items() if key != "errors"}, ensure_ascii=False, indent=2))
if errors:
    print(f"FAIL: {len(errors)} errors", file=sys.stderr)
    print(json.dumps(errors[:30], ensure_ascii=False, indent=2), file=sys.stderr)
    sys.exit(1)
if args.maintenance:
    print("PASS: local links, original URLs, redirects, RSS identifiers and sitemap (maintenance mode; migration fidelity audit skipped)")
else:
    print("PASS: local links, original URLs, article fidelity, media checksums, RSS and sitemap")
