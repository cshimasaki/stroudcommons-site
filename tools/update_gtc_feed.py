#!/usr/bin/env python3
"""Refresh the 'Latest from the Growing the Commons blog' lists on the site.

Reads the Growing the Commons Substack feed and rewrites the block between
<!-- gtc-feed:start --> and <!-- gtc-feed:end --> in every page that has one.
GitHub runs this every morning (.github/workflows/gtc-feed.yml); it can also be run by hand.
If the feed can't be read, the pages are left as they were. Standard library only.
"""
import html
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://growingcommons.substack.com/feed"
COUNT = 4
ROOT = pathlib.Path(__file__).resolve().parent.parent
START, END = "<!-- gtc-feed:start -->", "<!-- gtc-feed:end -->"
CREATOR = "{http://purl.org/dc/elements/1.1/}creator"
UA = "Mozilla/5.0 (compatible; site feed refresher)"


def latest():
    req = urllib.request.Request(FEED, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    posts = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith("https://"):
            continue
        posts.append({
            "title": title,
            "link": link,
            "author": (item.findtext(CREATOR) or "").strip(),
            "date": parsedate_to_datetime(item.findtext("pubDate")),
        })
        if len(posts) == COUNT:
            break
    return posts


def render(posts, pad):
    lines = ['<ol class="gtc-feed">']
    for p in posts:
        when = f'<time datetime="{p["date"]:%Y-%m-%d}">{p["date"].day} {p["date"]:%B %Y}</time>'
        meta = f'{html.escape(p["author"])} · {when}' if p["author"] else when
        lines.append(f'  <li><a href="{html.escape(p["link"])}">{html.escape(p["title"])}</a><span>{meta}</span></li>')
    lines.append("</ol>")
    return ("\n" + pad).join(lines)


def main():
    try:
        posts = latest()
    except Exception as e:  # leave the last good list in place
        sys.exit(f"Could not read the Growing the Commons feed: {e}")
    if not posts:
        sys.exit("The Growing the Commons feed had no posts; leaving the pages as they were.")
    pattern = re.compile(r"([ \t]*)" + re.escape(START) + r".*?" + re.escape(END), re.S)
    changed = 0
    for page in sorted(ROOT.rglob("*.html")):
        if ".git" in page.parts:
            continue
        text = page.read_text(encoding="utf-8")
        if START not in text:
            continue
        new = pattern.sub(lambda m: m.group(1) + START + "\n" + m.group(1) + render(posts, m.group(1)) + "\n" + m.group(1) + END, text)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
            print(f"Updated {page.relative_to(ROOT)}")
    print(f"Latest post: {posts[0]['title']} ({posts[0]['date']:%d %b %Y}). {changed} page(s) changed.")


if __name__ == "__main__":
    main()
