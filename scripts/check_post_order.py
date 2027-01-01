#!/usr/bin/env python3
"""Check that generated blog lists and RSS feeds are ordered newest first.

Usage: python3 scripts/check_post_order.py [public]

Publication day comes first (descending), then the full publication time
(descending). Title ties must have the same order in the HTML list and RSS
feeds. Standard library only.
"""
import json
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
LANGS = {"en": "", "ru": "ru/", "zh": "zh/"}


def path_of(url):
    return urlsplit(url).path


def scalar(value):
    value = value.strip()
    if value.startswith('"'):
        return json.loads(value)
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def load_posts():
    posts = {}
    for lang, prefix in LANGS.items():
        base = ROOT / "content" / lang / "blog"
        for src in sorted(base.rglob("*.md")):
            if src.name == "_index.md":
                continue
            text = src.read_text(encoding="utf-8")
            lines = text.splitlines()
            if not lines or lines[0] != "---":
                raise ValueError(f"{src.relative_to(ROOT)}: expected YAML front matter")
            fm = {}
            for line in lines[1:]:
                if line == "---":
                    break
                if line.startswith(("date:", "title:")):
                    key, value = line.split(":", 1)
                    fm[key] = scalar(value)
            rel = src.relative_to(base)
            slug = (rel.parent if rel.name == "index.md" else rel.with_suffix("")).as_posix()
            url = f"/{prefix}blog/{slug}/"
            raw = fm.get("date")
            if not raw:
                raise ValueError(f"{src.relative_to(ROOT)}: missing date")
            if len(raw) == 10:
                day = date.fromisoformat(raw).isoformat()
                instant = datetime.fromisoformat(raw).replace(tzinfo=timezone.utc)
            else:
                instant = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                if instant.tzinfo is None:
                    instant = instant.replace(tzinfo=timezone.utc)
                day = instant.date().isoformat()
            posts[url] = {
                "url": url,
                "day": day,
                "instant": instant,
                "title": fm.get("title", ""),
                "lang": lang,
            }
    return posts


class PostLists(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.lists = []
        self.current = None
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "ul":
            if self.depth:
                self.depth += 1
            elif "posts" in (a.get("class") or "").split():
                self.depth = 1
                self.lists.append([])
        if not self.depth:
            return
        if tag == "li" and self.depth == 1:
            self.current = {"url": "", "title": "", "day": None}
            self.lists[-1].append(self.current)
        elif self.current is not None and tag == "a" and not self.current["url"]:
            self.current["url"] = path_of(a.get("href") or "")
            self.in_title = True
        elif self.current is not None and tag == "time":
            self.current["day"] = a.get("datetime")

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_title = False
        if tag == "ul" and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth and self.in_title and self.current is not None:
            self.current["title"] += data


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "public"
    if not out.is_dir():
        print(f"Build directory not found: {out}", file=sys.stderr)
        return 1
    posts = load_posts()
    errors = []

    def fail(name, message):
        errors.append(f"{name}: {message}")

    html = {}
    for file in sorted(out.rglob("*.html")):
        text = file.read_text(encoding="utf-8", errors="replace")
        if "posts" not in text:
            continue
        parser = PostLists()
        parser.feed(text)
        if parser.lists:
            html[file.relative_to(out).as_posix()] = parser.lists

    feeds = {}
    for file in sorted(out.rglob("index.xml")):
        name = file.relative_to(out).as_posix()
        try:
            root = ET.parse(file).getroot()
        except ET.ParseError as exc:
            fail(name, f"invalid XML: {exc}")
            continue
        if root.tag != "rss":
            continue
        feeds[name] = [
            {
                "url": path_of(node.findtext("link") or ""),
                "title": node.findtext("title") or "",
                "published": node.findtext("pubDate") or "",
            }
            for node in root.findall("./channel/item")
        ]

    def language(name):
        for lang, prefix in LANGS.items():
            if prefix and name.startswith(prefix):
                return lang
        return "en"

    references = {}
    for lang, prefix in LANGS.items():
        name = f"{prefix}blog/index.html"
        for required in (name, f"{prefix}blog/index.xml", f"{prefix}index.xml"):
            if not (out / required).is_file():
                fail(required, "missing generated file")
        lists = html.get(name, [])
        if len(lists) != 1:
            fail(name, f"expected one post list, found {len(lists)}")
            continue
        reference = [item["url"] for item in lists[0]]
        references[lang] = {url: i for i, url in enumerate(reference)}
        generated = {
            url for url, post in posts.items()
            if post["lang"] == lang and (out / url.lstrip("/") / "index.html").is_file()
        }
        if not reference:
            fail(name, "empty post list")
        if set(reference) != generated:
            fail(name, "list differs from generated posts; "
                 f"missing={sorted(generated - set(reference))}, "
                 f"extra={sorted(set(reference) - generated)}")

    def check(name, items):
        lang = language(name)
        reference = references.get(lang, {})
        urls = [item["url"] for item in items]
        if len(urls) != len(set(urls)):
            fail(name, "duplicate entries")
        previous = None
        count = 0
        for item in items:
            url = item["url"]
            post = posts.get(url)
            if post is None:
                if name in feeds and "/blog/" not in url:
                    # Home feeds also contain undated pages and glossary terms.
                    continue
                fail(name, f"unknown post {url}")
                continue
            count += 1
            if item["title"] != post["title"]:
                fail(name, f"{url} has unexpected title {item['title']!r}")
            if name in html and item.get("day") != post["day"]:
                fail(name, f"{url} displays {item.get('day')}, expected {post['day']}")
            if "published" in item:
                published = parsedate_to_datetime(item["published"])
                if published != post["instant"].replace(microsecond=0):
                    fail(name, f"{url} has RSS date {published}, expected {post['instant']}")
            if previous is not None:
                a = (previous["day"], previous["instant"])
                b = (post["day"], post["instant"])
                if a < b:
                    fail(name, f"{previous['day']} {previous['url']} appears before newer {post['day']} {url}")
                elif url in reference and previous["url"] in reference:
                    if reference[previous["url"]] > reference[url]:
                        fail(name, f"order differs from the blog index: {previous['url']} before {url}")

            previous = post

        if name in feeds:
            prefix = LANGS[lang]
            if name in (f"{prefix}blog/index.xml", f"{prefix}index.xml"):
                actual = [url for url in urls if url in posts]
                if set(actual) != set(reference):
                    fail(name, "RSS posts differ from the blog index")
                seen_undated = False
                for item in items:
                    if item["url"] not in posts and "/blog/" not in item["url"]:
                        if item.get("published", "").endswith("0001 00:00:00 +0000"):
                            seen_undated = True
                    elif item["url"] in posts and seen_undated:
                        fail(name, f"dated post {item['url']} appears after an undated page")
                        break
        print(f"{name}: {count} posts checked")

    for name, lists in sorted(html.items()):
        for items in lists:
            check(name, items)
    for name, items in sorted(feeds.items()):
        # Glossary feeds remain alphabetical.
        if name == LANGS[language(name)] + "glossary/index.xml":
            continue
        check(name, items)

    if errors:
        print("Post order check failed:", file=sys.stderr)
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        return 1
    print("Post order check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
