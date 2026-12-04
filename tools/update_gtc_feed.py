#!/usr/bin/env python3
"""Refresh the 'Latest from the Growing the Commons blog' lists on the site.

Reads the Growing the Commons Substack feed and saves the newest posts to
src/_data/gtc_feed.json, which the site's pages read when GitHub rebuilds them.
If the feed can't be read, the file is left as it was. Standard library only.

    python tools/update_gtc_feed.py             update the file only
    python tools/update_gtc_feed.py --publish   also get the latest copy from GitHub first,
                                                then commit and push if anything changed
                                                (GitHub then rebuilds the site)

The --publish form runs every day at 1pm from Windows Task Scheduler on Chik's computer
(task "Stroud Commons - refresh Growing the Commons posts"). It can't run on GitHub:
Substack refuses requests from GitHub's servers. Its log is
%LOCALAPPDATA%\\StroudCommons\\gtc-feed.log.
"""
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://growingcommons.substack.com/feed"
COUNT = 4
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "_data" / "gtc_feed.json"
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


def refresh():
    """Save the newest posts. Returns (files changed, posts). Raises if the feed can't be read."""
    posts = latest()
    if not posts:
        raise RuntimeError("the feed had no posts")
    saved = [{**p, "date": p["date"].date().isoformat()} for p in posts]
    text = json.dumps(saved, ensure_ascii=False, indent=2) + "\n"
    if DATA.exists() and DATA.read_text(encoding="utf-8").replace("\r\n", "\n") == text:
        return [], posts
    DATA.write_text(text, encoding="utf-8", newline="\n")
    return [DATA.relative_to(ROOT).as_posix()], posts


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
    if changed and not git("status", "--porcelain", "--", *changed).stdout.strip():
        changed = []  # only line endings differed
    if not changed:
        log(f"No new posts. Latest is still: {posts[0]['title']}")
        return 0
    committed = git("commit", "--quiet", "-m", "Refresh latest Growing the Commons posts", "--", *changed)
    pushed = git("push", "--quiet") if not committed.returncode else committed
    if pushed.returncode:
        log("Updated the post list but could not publish it: " + (pushed.stderr or pushed.stdout).strip())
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
    print(("Updated " + changed[0]) if changed else "No change.")
    print(f"Latest post: {posts[0]['title']} ({posts[0]['date']:%d %b %Y}).")


if __name__ == "__main__":
    main()
