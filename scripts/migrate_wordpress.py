#!/usr/bin/env python3
"""Snapshot public WordPress content and import it without rewriting article prose.

Raw API snapshots and audit reports stay in ignored migration/ directories.
Only published, unprotected content and public comments become site files.
Original rendered HTML is retained to preserve code, tables and Gutenberg blocks.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
INBOX = ROOT / "migration/inbox"
REPORTS = ROOT / "migration/reports"
COLLECTIONS = ("posts", "pages", "categories", "tags", "media", "comments")
MEDIA_ATTRS = ("src", "poster", "data-src", "data-original", "data-lazy-src")
HEADERS = {"User-Agent": "SunBlogMigration/1.0 (owner-requested archival)", "Accept": "*/*"}


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def request(url, attempts=3):
    url = urllib.parse.quote(url, safe=":/?&=%+@,;!$'()*~[]#")
    for attempt in range(attempts):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30)
        except (OSError, urllib.error.URLError):
            if attempt + 1 == attempts:
                raise
            time.sleep(attempt + 1)


def snapshot(origin, refresh):
    meta = read_json(INBOX / "collection-meta.json", {})
    for endpoint in COLLECTIONS:
        target = INBOX / f"{endpoint}.json"
        if not refresh and endpoint in meta and target.exists():
            continue
        rows = []
        page = 1
        while True:
            url = f"{origin}/wp-json/wp/v2/{endpoint}?per_page=100&page={page}&orderby=id&order=asc"
            with request(url) as response:
                total = int(response.headers["X-WP-Total"])
                pages = int(response.headers["X-WP-TotalPages"])
                rows.extend(json.load(response))
            if page >= pages:
                break
            page += 1
        if len(rows) != total or len({x['id'] for x in rows}) != len(rows):
            write_json(INBOX / f"{endpoint}-incomplete.json", rows)
            if endpoint != "media":
                raise RuntimeError(f"{endpoint}: inconsistent snapshot, expected {total}, got {len(rows)}")
            print(f"AUDIT: media API reports {total} but returns {len(rows)}; server uploads backup required", flush=True)
        write_json(target, rows)
        meta[endpoint] = {"count": total, "received": len(rows), "origin": origin, "at": datetime.now(timezone.utc).isoformat()}
        write_json(INBOX / "collection-meta.json", meta)
        print(f"Snapshot {endpoint}: {total}", flush=True)
    return {name: read_json(INBOX / f"{name}.json") for name in COLLECTIONS}


def source_path(url, origin):
    parsed = urllib.parse.urlsplit(urllib.parse.urljoin(origin + "/", html.unescape(url)))
    own_hosts = {urllib.parse.urlsplit(origin).hostname, "www." + urllib.parse.urlsplit(origin).hostname}
    decoded = urllib.parse.unquote(parsed.path)
    if parsed.hostname in own_hosts and decoded.startswith("/wp-content/uploads/"):
        parts = Path(decoded).parts
        if ".." in parts or "\x00" in decoded or "\\" in decoded:
            raise ValueError(f"Unsafe upload path: {url}")
        return decoded
    extension = Path(decoded).suffix.lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,6}", extension):
        extension = ".bin"
    key = hashlib.sha256(url.encode()).hexdigest()[:24]
    return f"/media/remote/{key}{extension}"


def normalize_url(value, origin):
    if not value or value.startswith(("data:", "#", "mailto:", "tel:", "javascript:")):
        return None
    url = urllib.parse.urljoin(origin + "/", html.unescape(value))
    p = urllib.parse.urlsplit(url)
    if p.scheme not in {"http", "https"}:
        return None
    # Normalize URL spelling to avoid downloading encoded and unencoded variants twice.
    path = urllib.parse.quote(urllib.parse.unquote(p.path), safe="/!$&'()*+,;=:@~-._")
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, p.query, ""))


def collect_media(doc, origin):
    urls = set()
    for tag in doc.find_all(["img", "source", "video", "audio"]):
        for attr in MEDIA_ATTRS:
            if value := normalize_url(tag.get(attr), origin):
                urls.add(value)
        for attr in ("srcset", "data-srcset", "data-lazy-srcset"):
            for candidate in tag.get(attr, "").split(","):
                if candidate.strip() and (value := normalize_url(candidate.strip().split()[0], origin)):
                    urls.add(value)
    for tag in doc.find_all("a", href=True):
        value = normalize_url(tag["href"], origin)
        if value and "/wp-content/uploads/" in value:
            urls.add(value)
    return urls


def sanitize(doc):
    for tag in doc.find_all(["script", "style", "form", "input", "button", "base", "meta", "link"]):
        tag.decompose()
    for tag in doc.find_all(True):
        for key in list(tag.attrs):
            if key.lower().startswith("on") or key in {"srcdoc"}:
                del tag[key]
        for key in ("href", "src"):
            if str(tag.get(key, "")).strip().lower().startswith(("javascript:", "vbscript:")):
                del tag[key]
        if tag.name == "a" and tag.get("target") == "_blank":
            tag["rel"] = ["noopener", "noreferrer"]


def migrate(origin, source, workers, render_only=False):
    docs = {}
    urls = set()
    protected = []
    for item in source["posts"] + source["pages"]:
        if item["status"] != "publish" or item.get("content", {}).get("protected"):
            protected.append(item["id"])
            continue
        doc = BeautifulSoup(item["content"]["rendered"], "html.parser")
        sanitize(doc)
        docs[item["id"]] = doc
        urls.update(collect_media(doc, origin))
    public_parents = set(docs)
    for item in source["media"]:
        # An attachment belonging to a protected/private/draft record must not
        # be published just because the media library lists its metadata.
        # Public article references were already collected above and are kept.
        if item.get("post") and item["post"] not in public_parents:
            continue
        if value := normalize_url(item.get("source_url"), origin):
            urls.add(value)
    for item in source["comments"]:
        urls.update(collect_media(BeautifulSoup(item["content"]["rendered"], "html.parser"), origin))
    # The existing WordPress header avatar is not necessarily attached to a post.
    homepage = INBOX / "home.html"
    if homepage.exists():
        home = BeautifulSoup(homepage.read_text(), "html.parser")
        for tag in home.select(".navbar-brand img, #leftbar_overview_author_avatar img"):
            if value := normalize_url(tag.get("src"), origin):
                urls.add(value)
    previous = read_json(REPORTS / "media-manifest.json", {})
    manifest = {}
    def download(url):
        local = source_path(url, origin)
        target = ROOT / "static" / local.lstrip("/")
        old = previous.get(url, {})
        if target.exists():
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            if old.get("sha256") == digest and old.get("bytes") == target.stat().st_size:
                return url, old
        for attempt in range(3):
            try:
                with request(url, attempts=1) as response:
                    content_type = response.headers.get_content_type()
                    content = response.read()
                if not content or content_type == "text/html":
                    raise ValueError(f"Unexpected media response: {content_type}, {len(content)} bytes")
                target.parent.mkdir(parents=True, exist_ok=True)
                temp = target.with_name(target.name + ".part")
                temp.write_bytes(content)
                temp.replace(target)
                return url, {"path": local, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(), "type": content_type, "ok": True}
            except Exception as error:
                failure = {"path": local, "ok": False, "error": str(error)}
                if isinstance(error, urllib.error.HTTPError) and error.code in {403, 404, 410}:
                    break
                if attempt < 2:
                    time.sleep(attempt + 1)
        return url, failure
    if render_only:
        manifest = {url: previous[url] for url in urls if url in previous}
        print(f"Rendering from current media manifest ({len(manifest)}/{len(urls)} entries)", flush=True)
    else:
        print(f"Downloading/verifying {len(urls)} media URLs with {workers} workers", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(download, url) for url in sorted(urls)]
            for number, future in enumerate(as_completed(futures), 1):
                url, result = future.result()
                manifest[url] = result
                if number % 50 == 0 or number == len(urls):
                    write_json(REPORTS / "media-manifest.json", manifest)
                    print(f"Media {number}/{len(urls)}; failures {sum(not v['ok'] for v in manifest.values())}", flush=True)
    write_json(REPORTS / "media-manifest.json", manifest)
    own_host = urllib.parse.urlsplit(origin).hostname
    def localized(value):
        key = normalize_url(value, origin)
        if key in manifest and manifest[key]["ok"]:
            return urllib.parse.quote(manifest[key]["path"], safe="/!$&'()*+,;=:@~-._")
        if key and urllib.parse.urlsplit(key).hostname in {own_host, "www." + own_host}:
            p = urllib.parse.urlsplit(key)
            return urllib.parse.urlunsplit(("", "", p.path, p.query, p.fragment))
        return value
    taxonomy = {kind: {x["id"]: html.unescape(x["name"]) for x in source[kind]} for kind in ("categories", "tags")}
    urlmap = {}
    article_report = []
    shortcodes = []
    for item in source["posts"] + source["pages"]:
        if item["id"] not in docs:
            continue
        doc = docs[item["id"]]
        for tag in doc.find_all(True):
            for attr in (*MEDIA_ATTRS, "href"):
                if tag.has_attr(attr):
                    tag[attr] = localized(tag[attr])
            for attr in ("srcset", "data-srcset", "data-lazy-srcset"):
                if tag.get(attr):
                    candidates = []
                    for x in tag[attr].split(","):
                        parts = x.strip().split()
                        if parts:
                            candidates.append(" ".join([localized(parts[0]), *parts[1:]]))
                    tag[attr] = ", ".join(candidates)
            if tag.name == "img":
                # WordPress lazy-loading plugins must not remain required.
                lazy = tag.get("data-src") or tag.get("data-original") or tag.get("data-lazy-src")
                if lazy:
                    tag["src"] = lazy
                tag["loading"] = "lazy"
                tag["decoding"] = "async"
        path = urllib.parse.unquote(urllib.parse.urlsplit(item["link"]).path)
        front = {"title": html.unescape(item["title"]["rendered"]), "date": item["date"] + "+08:00", "lastmod": item["modified"] + "+08:00", "draft": False, "url": path, "wordpress_id": item["id"], "wordpress_source": item["link"], "description": BeautifulSoup(item.get("excerpt", {}).get("rendered", ""), "html.parser").get_text(" ", strip=True)[:180]}
        kind = "posts" if item["type"] == "post" else "pages"
        if kind == "posts":
            for tax in ("categories", "tags"):
                front[tax] = [taxonomy[tax][x] for x in item.get(tax, []) if x in taxonomy[tax]]
        else:
            front.update({"type": "page", "hiddenFromHomePage": True, "hiddenFromFeed": True})
        if item["slug"] == "youlian":
            friends = []
            for card in doc.select(".friend-link-container"):
                link = card.select_one(".friend-link-title a")
                if not link:
                    continue
                image = card.select_one("img")
                description = card.select_one(".friend-link-description")
                avatar = image.get("src", "") if image else ""
                failed_avatar = normalize_url(avatar, origin) in manifest and not manifest[normalize_url(avatar, origin)]["ok"]
                friend = {"name": link.get_text(strip=True), "url": link.get("href"), "avatar": "/favicon.svg" if failed_avatar else avatar, "description": description.get_text(strip=True) if description else ""}
                if failed_avatar:
                    friend["original_avatar"] = avatar
                friends.append(friend)
            write_json(ROOT / "data/friends.json", friends)
            front["layout"] = "friends"
            front["aliases"] = ["/friends/"]
            body = "<p>山水有相逢，来日皆可期。</p>"
        else:
            body = str(doc)
            page_aliases = {185: "/about/", 179: "/guestbook/", 170: "/notes/"}
            if item["id"] in page_aliases:
                front["aliases"] = [page_aliases[item["id"]]]
        if "{{<" in body or "{{%" in body:
            # Prevent Hugo from evaluating literal code as a shortcode.
            # Escape braces only: a text '{{' followed by a closing HTML tag
            # must not turn that actual tag into visible '&lt;/p>' text.
            body = body.replace("{{", "&#123;&#123;")
        target = ROOT / "content" / kind / f"wp-{item['id']}.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(front, ensure_ascii=False, indent=2) + "\n" + body + "\n", encoding="utf-8")
        urlmap[str(item["id"])] = path
        suspicious = re.findall(r"\[(?:[a-zA-Z][a-zA-Z0-9_-]*)(?:\s[^\]\n]*)?\]", doc.get_text())
        if suspicious:
            shortcodes.append({"id": item["id"], "candidates": list(set(suspicious))[:20]})
        article_report.append({"id": item["id"], "file": str(target.relative_to(ROOT)), "url": path, "title": front["title"], "images": len(doc.find_all("img")), "code_blocks": len(doc.find_all("pre")), "tables": len(doc.find_all("table")), "source_html_sha256": hashlib.sha256(item['content']['rendered'].encode()).hexdigest()})
    # Preserve taxonomy slugs and historical category/tag URLs as static aliases.
    for kind in ("categories", "tags"):
        for item in source[kind]:
            name = html.unescape(item["name"])
            slug = urllib.parse.unquote(item["slug"])
            if any(x in slug for x in ("/", "\\", "..", "\x00")):
                raise ValueError(f"Unsafe taxonomy slug {slug}")
            target = ROOT / "content" / kind / slug / "_index.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            front = {"title": name, "slug": slug, "aliases": [urllib.parse.unquote(urllib.parse.urlsplit(item['link']).path)]}
            target.write_text(json.dumps(front, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    comments = {}
    for item in source["comments"]:
        if item.get("status") != "approved":
            continue
        doc = BeautifulSoup(item["content"]["rendered"], "html.parser")
        sanitize(doc)
        for tag in doc.find_all(True):
            for attr in (*MEDIA_ATTRS, "href"):
                if tag.get(attr):
                    tag[attr] = localized(tag[attr])
        comments.setdefault(str(item["post"]), []).append({"id": item["id"], "parent": item.get("parent", 0), "author": item["author_name"], "date": item["date"], "content": str(doc)})
    write_json(ROOT / "data/legacy_comments.json", comments)
    write_json(ROOT / "data/wordpress_guids.json", {
        str(item["id"]): html.unescape(item["guid"]["rendered"])
        for item in source["posts"]
        if item["id"] in docs and item.get("guid", {}).get("rendered")
    })
    write_json(ROOT / "static/legacy-map.json", urlmap)
    counts = {"posts": sum(x["type"] == "post" and x["id"] in docs for x in source["posts"]), "protected_posts": len(protected), "pages": len(source["pages"]), "friends": len(read_json(ROOT / "data/friends.json", [])), "comments": sum(map(len, comments.values())), "media": len(manifest), "media_expected": len(urls), "media_pending": len(urls) - len(manifest), "media_ok": sum(x["ok"] for x in manifest.values()), "media_failed": sum(not x["ok"] for x in manifest.values())}
    write_json(ROOT / "data/migration.json", counts)
    write_json(REPORTS / "article-manifest.json", article_report)
    write_json(REPORTS / "review-needed.json", {"protected_skipped": protected, "possible_shortcodes": shortcodes})
    write_json(REPORTS / "summary.json", counts)
    print(json.dumps(counts, ensure_ascii=False, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://sun1028.top")
    parser.add_argument("--refresh", action="store_true", help="Refresh public API snapshots before importing")
    parser.add_argument("--snapshot-only", action="store_true")
    parser.add_argument("--render-only", action="store_true", help="Regenerate HTML from the current cached manifest without downloads; audit pending files before deployment")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.workers <= 8:
        parser.error("Use 1–8 workers")
    INBOX.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    source = snapshot(args.origin.rstrip("/"), args.refresh)
    if not args.snapshot_only:
        migrate(args.origin.rstrip("/"), source, args.workers, args.render_only)


if __name__ == "__main__":
    main()
