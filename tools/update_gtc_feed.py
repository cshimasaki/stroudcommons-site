#!/usr/bin/env python3
"""Refresh the 'Latest from the Growing the Commons blog' lists on the site.

Reads the Growing the Commons Substack feed and rewrites the block between
<!-- gtc-feed:start --> and <!-- gtc-feed:end --> in every page that has one.
If the feed can't be read, the pages are left as they were. Standard library only.

    python tools/update_gtc_feed.py             update the pages only
    python tools/update_gtc_feed.py --publish   also get the latest copy from GitHub first,
                                                then commit and push if anything changed

The --publish form runs every day at 1pm from Windows Task Scheduler on Chik's computer
(task "Stroud Commons - refresh Growing the Commons posts"). It can't run on GitHub:
Substack refuses requests from GitHub's servers. Its log is
%LOCALAPPDATA%\\StroudCommons\\gtc-feed.log.
"""
import datetime
import html
import os
import pathlib
import re
import shutil
import subprocess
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
LOG = pathlib.Path(os.environ.get("LOCALAPPDATA", str(ROOT))) / "StroudCommons" / "gtc-feed.log"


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


def refresh():
    """Rewrite the lists. Returns (pages changed, posts). Raises if the feed can't be read."""
    posts = latest()
    if not posts:
        raise RuntimeError("the feed had no posts")
    pattern = re.compile(r"([ \t]*)" + re.escape(START) + r".*?" + re.escape(END), re.S)
    changed = []
    for page in sorted(ROOT.rglob("*.html")):
        if ".git" in page.parts:
            continue
        text = page.read_text(encoding="utf-8")
        if START not in text:
            continue
        new = pattern.sub(lambda m: m.group(1) + START + "\n" + m.group(1) + render(posts, m.group(1)) + "\n" + m.group(1) + END, text)
        if new != text:
            page.write_text(new, encoding="utf-8", newline="\n")
            changed.append(str(page.relative_to(ROOT)))
    return changed, posts


# ---------- --publish ----------

def log(message):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    lines = LOG.read_text(encoding="utf-8").splitlines()[-300:] if LOG.exists() else []
    lines.append(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  {message}")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(message)


def git(*args):
    exe = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    quiet = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # no console window flashing up on Windows
    return subprocess.run([exe, *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", creationflags=quiet)


def publish():
    if git("status", "--porcelain").stdout.strip():
        log("Skipped: the site folder has changes that aren't saved to GitHub yet. Will try again tomorrow.")
        return 0
    pulled = git("pull", "--ff-only", "--quiet")
    if pulled.returncode:
        log("Could not get the latest copy from GitHub: " + (pulled.stderr or pulled.stdout).strip())
        return 1
    try:
        changed, posts = refresh()
    except Exception as e:
        log(f"Could not read the Growing the Commons feed: {e}")
        return 1
    if not changed:
        log(f"No new posts. Latest is still: {posts[0]['title']}")
        return 0
    committed = git("commit", "--quiet", "-m", "Refresh latest Growing the Commons posts", "--", *changed)
    pushed = git("push", "--quiet") if not committed.returncode else committed
    if pushed.returncode:
        log("Updated the pages but could not publish them: " + (pushed.stderr or pushed.stdout).strip())
        return 1
    log(f"Published. Newest post: {posts[0]['title']}")
    return 0


def main():
    if "--publish" in sys.argv[1:]:
        sys.exit(publish())
    try:
        changed, posts = refresh()
    except Exception as e:  # leave the last good list in place
        sys.exit(f"Could not read the Growing the Commons feed: {e}")
    for page in changed:
        print(f"Updated {page}")
    print(f"Latest post: {posts[0]['title']} ({posts[0]['date']:%d %b %Y}). {len(changed)} page(s) changed.")


if __name__ == "__main__":
    main()
