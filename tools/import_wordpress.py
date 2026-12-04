#!/usr/bin/env python3
"""Import the Stroud stories from the old WordPress blog at stroudcommons.org.

Keeps only the posts listed in TOPICS (the Stroud ones), downloads their pictures,
tidies the HTML and writes:
  <slug>/index.html   one page per story, at the same address it had on WordPress
  stories.html        the list of all stories, by year, with topic filters
and fills the story blocks marked <!-- stories:NAME:start --> ... <!-- stories:NAME:end -->
in index.html (latest three) and climbing.html (latest climbing stories).

Standard library only. Safe to re-run: it rewrites the same files.
"""
import datetime as dt
import html
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

SITE = "https://stroudcommons.org"
ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

LABELS = {
    "climbing": "Climbing",
    "housing": "Housing",
    "festival": "Festival",
    "food-land": "Food & land",
    "water-energy": "Water & energy",
    "stroud": "Commons in Stroud",
}

# The Stroud posts, by topic. Posts about the wider movement are left for Growing the Commons.
TOPICS = {
    "climbing": [
        "launching-a-climbing-commons-a-community-owned-climbing-centre",
        "the-future-of-climbing-in-stroud-a-plan",
        "crowdfunder-update",
        "climbing-is-coming-to-stroud-latest-news",
        "affordable-climbing-as-a-commons-chik-shimasaki-of-climbing-commons",
        "green-light-for-the-uks-first-commons-owned-climbing-centre-in-stroud",
        "help-make-the-worlds-first-community-owned-commons-climbing-gym-a-reality",
        "time-lapse-worlds-first-community-owned-commons-climbing-gym-in-stroud-is-close-to-reality",
        "climbing-commons-is-opening-come-to-the-launch-party",
    ],
    "housing": [
        "were-putting-our-house-into-the-commons-follow-our-progress",
        "stroud-housing-commons-latest-news-jun-2024",
        "solving-the-housing-crisis-via-the-commons-part-2-the-housing-commons",
        "stroud-housing-commons-looking-for-tenants-for-its-first-house",
    ],
    "festival": [
        "festival-of-commoning-stroud-sep-13-15-2024",
        "festival-of-commoning-stroud-sep-2024-tickets-now-on-sale",
        "introducing-commons-ideas-at-the-festival-of-commoning",
        "what-happened-at-the-first-festival-of-commoning-in-stroud-sep-13-14",
        "festival-of-commoning-fundraiser-ceilidh",
        "come-to-the-festival-of-commoning-in-stroud-sep-12-13",
        "reports-from-this-years-festival-of-commoning-in-stroud",
        "come-to-the-third-festival-of-commoning-in-stroud-oct-2-3-2026",
        "programme-released-festival-of-commoning-stroud-october-2nd-3rd-2026",
    ],
    "food-land": [
        "growing-and-feeding-youre-invited-to-a-meeting-about-food-in-stroud",
        "how-a-new-land-commons-movement-can-support-agroecology",
        "help-secure-town-green-status-for-land-at-doverow-hill-near-stonehouse",
        "making-local-food-production-and-land-commons-more-viable-with-procurement-hubs",
    ],
    "water-energy": [
        "building-a-water-commons-for-stroud-part-1",
        "building-a-water-commons-for-stroud-part-2",
        "beginnings-of-an-energy-commons-for-stroud",
    ],
    "stroud": [
        "starting-a-commons-group-in-stroud",
        "forming-a-commoners-group-for-every-sector-of-the-economy",
        "free-sociocracy-training-for-community-activists-nov-19-trinity-rooms",
        "helping-commons-groups-form-and-grow-in-stroud-and-other-towns-and-countries",
        "feb-2025-news-from-the-commons-movement-in-stroud-liverpool",
    ],
}
TOPIC_OF = {slug: t for t, slugs in TOPICS.items() for slug in slugs}

FONTS = ("https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;"
         "0,6..72,600;1,6..72,400;1,6..72,500&family=Instrument+Sans:wght@400;500;600;700&display=swap")
MAIL = "hello@stroudcommons.org"


# ---------- fetching ----------

def get(url, accept="application/json", tries=2, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_posts():
    fields = "id,date,slug,link,title,content,author"
    data, _ = get(f"{SITE}/wp-json/wp/v2/posts?per_page=100&_fields={fields}")
    users, _ = get(f"{SITE}/wp-json/wp/v2/users?per_page=100&_fields=id,name")
    names = {u["id"]: u["name"] for u in json.loads(users)}
    posts = []
    for p in json.loads(data):
        if p["slug"] not in TOPIC_OF:
            continue
        posts.append({
            "slug": p["slug"],
            "title": html.unescape(p["title"]["rendered"]).strip(),
            "date": dt.datetime.fromisoformat(p["date"]),
            "author": names.get(p["author"], ""),
            "topic": TOPIC_OF[p["slug"]],
            "raw": p["content"]["rendered"],
        })
    missing = set(TOPIC_OF) - {p["slug"] for p in posts}
    if missing:
        sys.exit("Not found on WordPress: " + ", ".join(sorted(missing)))
    return sorted(posts, key=lambda p: p["date"], reverse=True)


# ---------- cleaning ----------

KEEP_ATTRS = {"a": {"href"}, "img": {"src", "srcset", "alt", "width", "height"}, "iframe": {"src", "title"},
              "ol": {"start"}, "td": {"colspan", "rowspan"}, "th": {"colspan", "rowspan"}}
ATTR = re.compile(r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*("[^"]*"|\'[^\']*\'|[^\s"\'>]+)')
IMAGE_EXT = re.compile(r"\.(jpe?g|png|gif|webp)(\?.*)?$", re.I)


def strip_attrs(m):
    tag, attrs, closing = m.group(1).lower(), m.group(2) or "", m.group(3)
    keep = KEEP_ATTRS.get(tag, set())
    out = []
    for name, value in ATTR.findall(attrs):
        if name.lower() in keep:
            value = value.strip("\"'")
            out.append(f'{name.lower()}="{value}"')
    if tag == "iframe":
        out.append("allowfullscreen")
    return "<" + tag + ("" if not out else " " + " ".join(out)) + ">"


def pick_source(src, srcset):
    """Prefer the smallest picture at least 1200px wide; the story column is about 670px."""
    sizes = []
    for part in (srcset or "").split(","):
        bits = part.strip().split()
        if len(bits) == 2 and bits[1][:-1].isdigit() and bits[1].endswith("w"):
            sizes.append((int(bits[1][:-1]), html.unescape(bits[0])))
    if not sizes:
        return html.unescape(src)
    big = [s for s in sizes if s[0] >= 1200]
    return (min(big) if big else max(sizes))[1]


def safe_name(url, content_type):
    path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
    name = path.rstrip("/").split("/")[-1]
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")[-80:] or "image"
    if not IMAGE_EXT.search(name):
        ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif", "image/webp": ".webp"}.get(
            content_type.split(";")[0].strip(), ".jpg")
        name += ext
    return name


# Picture servers that have moved: cms.lowimpact.org stopped answering in 2026, the same files are on www.
HOST_MOVED = {"cms.lowimpact.org": "www.lowimpact.org"}
DEAD_HOSTS = set()


class Images:
    def __init__(self, slug):
        self.slug = slug
        self.dir = ROOT / "assets" / "stories" / slug
        self.used = {}
        self.bytes = 0
        self.missing = []

    def save(self, url):
        if url in self.used:
            return self.used[url]
        parts = urllib.parse.urlparse(url)
        if parts.netloc in HOST_MOVED:
            url = parts._replace(netloc=HOST_MOVED[parts.netloc]).geturl()
            parts = urllib.parse.urlparse(url)
        if parts.netloc in DEAD_HOSTS:
            raise OSError(f"{parts.netloc} is not answering")
        try:
            data, ctype = get(url, accept="image/jpeg,image/png,image/gif,image/webp;q=0.9,*/*;q=0.5", timeout=20)
        except Exception:
            DEAD_HOSTS.add(parts.netloc)
            raise
        name = safe_name(url, ctype)
        stem, dot, ext = name.rpartition(".")
        n = 2
        while name in self.used.values():
            name = f"{stem}-{n}.{ext}"
            n += 1
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / name).write_bytes(data)
        self.bytes += len(data)
        self.used[url] = name
        return name


def clean(raw, slug, stroud_slugs):
    h = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    h = re.sub(r"\[(forminator|mailpoet)[^\]]*\]", "", h)
    h = re.sub(r"</?div[^>]*>", "", h)
    h = re.sub(r"</?span[^>]*>", "", h)
    h = re.sub(r"<([a-zA-Z][a-zA-Z0-9]*)(\s[^<>]*?)?\s*(/?)>", strip_attrs, h)

    # Pictures: drop links that only open the full-size file, then download each picture.
    def unwrap(m):
        href = html.unescape(m.group(1))
        return m.group(2) if IMAGE_EXT.search(href) or "attachment" in href else m.group(0)
    h = re.sub(r'<a href="([^"]*)">\s*(<img [^>]*>)\s*</a>', unwrap, h)

    images = Images(slug)

    def image(m):
        attrs = dict((k, v.strip("\"'")) for k, v in ATTR.findall(m.group(0)))
        src = pick_source(attrs.get("src", ""), attrs.get("srcset"))
        if not src.startswith("http"):
            return ""
        try:
            local = f"../assets/stories/{slug}/{images.save(src)}"
        except Exception:
            images.missing.append(src)  # left out of the page; listed at the end so it can be fixed by hand
            return ""
        out = [f'src="{local}"', f'alt="{attrs.get("alt", "")}"']
        for k in ("width", "height"):
            if attrs.get(k, "").isdigit():
                out.append(f'{k}="{attrs[k]}"')
        out.append('loading="lazy"')
        return "<img " + " ".join(out) + ">"
    h = re.sub(r"<img [^>]*>", image, h)

    # YouTube videos: privacy-enhanced player, sized by CSS.
    def video(m):
        attrs = dict((k, v.strip("\"'")) for k, v in ATTR.findall(m.group(0)))
        vid = re.search(r"/embed/([A-Za-z0-9_-]{6,})", attrs.get("src", ""))
        if not vid:
            return ""
        title = attrs.get("title") or "Video"
        return (f'<iframe class="video" src="https://www.youtube-nocookie.com/embed/{vid.group(1)}" '
                f'title="{title}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" '
                f'allowfullscreen></iframe>')
    h = re.sub(r"<iframe [^>]*>\s*</iframe>", video, h)

    # Links between Stroud stories stay inside the new site.
    def link(m):
        url = html.unescape(m.group(1))
        p = urllib.parse.urlparse(url)
        if p.netloc in ("stroudcommons.org", "www.stroudcommons.org"):
            part = p.path.strip("/")
            frag = ("#" + p.fragment) if p.fragment else ""
            if part == "":
                return 'href="../index.html"'
            if part in stroud_slugs:
                return f'href="../{part}/{frag}"'
        return m.group(0)
    h = re.sub(r'href="([^"]*)"', link, h)

    h = re.sub(r"<p>(\s|&nbsp;|<br>)*</p>", "", h)
    h = re.sub(r"<figure>\s*</figure>", "", h)
    h = re.sub(r"\n{3,}", "\n\n", h).strip()
    return h, images


def excerpt(body, limit=190):
    for para in re.findall(r"<p>(.*?)</p>", body, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", para)).strip()
        text = re.sub(r"\s+", " ", text)
        if len(text) >= 80:
            if len(text) <= limit:
                return text
            return text[:limit].rsplit(" ", 1)[0].rstrip(",;:.") + "…"
    return ""


# ---------- page parts ----------

def esc(s):
    return html.escape(s, quote=True)


def nice_date(d):
    return f"{d.day} {d:%B %Y}"


def header(title, description, p, current=""):
    cur = ' aria-current="page"'
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="robots" content="noindex, nofollow">
<meta name="description" content="{esc(description)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{p}styles.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>

<div class="proto" role="note"><div class="wrap"><span><b>Prototype for discussion.</b> Stories imported from the old blog, December 2026.</span><span>December 2026</span></div></div>

<div class="movement"><div class="wrap"><span>Part of the wider commons movement:</span><a class="ext" href="https://growingthecommons.org/">Growing the Commons</a></div></div>

<header class="head">
  <div class="wrap">
    <a class="brand" href="{p}index.html"><img src="{p}assets/logo-mark.png" alt="" width="80" height="80">Stroud Commons</a>
    <nav class="nav" aria-label="Main">
      <a href="{p}index.html#commoning">What is commoning</a>
      <a href="{p}index.html#commons">Our commons</a>
      <a href="{p}stories.html"{cur if current == "stories" else ""}>Stories</a>
      <a href="{p}index.html#directory">Directory</a>
      <a href="{p}index.html#about">About</a>
      <a class="btn" href="{p}index.html#needed">Get involved</a>
    </nav>
  </div>
</header>
"""


def footer(p):
    return f"""
<footer class="foot" id="about">
  <div class="wrap">
    <div class="foot-top">
      <div>
        <a class="brand" href="{p}index.html"><img src="{p}assets/logo-mark.png" alt="" width="80" height="80">Stroud Commons</a>
        <p>Stroud Commons links up community-owned projects in Stroud, Gloucestershire, so they can share what works and help other towns do the same.</p>
      </div>
      <div>
        <h4>Our commons</h4>
        <ul><li><a href="{p}climbing.html">Climbing Commons</a></li><li><a href="{p}index.html#commons">Housing Commons</a></li><li><a href="{p}index.html#commons">Tiny House Commons</a></li><li><a href="https://www.festivalofcommoning.org/">Festival of Commoning</a></li><li><a href="https://www.commonslab.org.uk/">Commons Lab</a></li></ul>
      </div>
      <div>
        <h4>Go deeper</h4>
        <ul><li><a href="{p}stories.html">Stories from Stroud</a></li><li><a href="https://growingthecommons.org/">Growing the Commons</a></li><li><a href="https://www.commonslab.org.uk/why-commons">Why commons?</a></li><li><a href="{p}index.html#about">Facts for press and funders</a></li></ul>
      </div>
      <div>
        <h4>Contact</h4>
        <ul><li>{MAIL}</li><li><a href="{p}index.html#about">People and partners</a></li><li><a href="{p}index.html#about">Privacy</a></li></ul>
      </div>
    </div>
    <div class="foot-bottom"><span>Stroud, Gloucestershire</span><span>Prototype, December 2026</span></div>
  </div>
</footer>

<script src="{p}site.js"></script>
</body>
</html>
"""


def cards(posts, p, heading="h3"):
    items = []
    for s in posts:
        items.append(
            f'  <li>\n'
            f'    <span class="kicker">{esc(LABELS[s["topic"]])}</span>\n'
            f'    <{heading}><a href="{p}{s["slug"]}/">{esc(s["title"])}</a></{heading}>\n'
            f'    <p>{esc(s["excerpt"])}</p>\n'
            f'    <span class="story-meta">{esc(s["author"])} · <time datetime="{s["date"]:%Y-%m-%d}">{nice_date(s["date"])}</time></span>\n'
            f'  </li>')
    return '<ul class="story-list">\n' + "\n".join(items) + "\n</ul>"


GTC_BAND = """  <section class="gtc" aria-labelledby="gtc-title">
    <div class="wrap">
      <div class="gtc-intro">
        <span class="kicker">Beyond Stroud</span>
        <h2 id="gtc-title">Growing the Commons</h2>
        <p>Growing the Commons is a collaboration of people and organisations, in Stroud and well beyond, building the tools and ideas to grow the commons movement: community ownership of housing, land, energy, water, care and money.</p>
        <div class="links">
          <a class="btn" href="https://growingthecommons.org/">Visit Growing the Commons</a>
          <a class="ext" href="https://knowledge.growingthecommons.org/">Knowledge base</a>
          <a class="ext" href="https://forum.growingthecommons.org/">Forum</a>
        </div>
      </div>
      <div class="gtc-latest">
        <h3 class="kicker">Latest from the Growing the Commons blog</h3>
        <!-- gtc-feed:start -->
        <!-- gtc-feed:end -->
        <div class="more"><a class="ext" href="https://growingcommons.substack.com/">All posts, and free email sign-up</a><span class="asof">Updated automatically every day.</span></div>
      </div>
    </div>
  </section>
"""


def story_page(s, posts):
    p = "../"
    same = [o for o in posts if o["topic"] == s["topic"] and o["slug"] != s["slug"]][:3]
    more = ""
    if same:
        more = f"""
  <section class="section" aria-labelledby="more-title">
    <div class="wrap">
      <div class="section-head">
        <h2 id="more-title">More {esc(LABELS[s["topic"]].lower())} stories</h2>
        <p><a href="{p}stories.html#{s["topic"]}">All {esc(LABELS[s["topic"]].lower())} stories</a></p>
      </div>
{indent(cards(same, p), 6)}
    </div>
  </section>
"""
    return header(f'{s["title"]} · Stroud Commons', s["excerpt"] or s["title"], p, "stories") + f"""
<main id="main">

  <div class="wrap crumbs"><a href="{p}stories.html">Stories</a> / <a href="{p}stories.html#{s["topic"]}">{esc(LABELS[s["topic"]])}</a></div>

  <article class="story" data-published="{s["date"]:%Y-%m-%d}" aria-labelledby="story-title">
    <header class="wrap story-head">
      <span class="kicker">{esc(LABELS[s["topic"]])}</span>
      <h1 id="story-title">{esc(s["title"])}</h1>
      <p class="byline">By <b>{esc(s["author"])}</b> · <time datetime="{s["date"]:%Y-%m-%d}">{nice_date(s["date"])}</time></p>
      <p class="old-note" hidden></p>
    </header>
    <div class="wrap">
      <div class="story-body">
{s["body"]}
      </div>
    </div>
  </article>
{more}
  <section class="gtc gtc-slim" aria-label="Growing the Commons">
    <div class="wrap">
      <div class="gtc-intro">
        <span class="kicker">Beyond Stroud</span>
        <h2>More on the commons, most weeks</h2>
        <p>Growing the Commons publishes writing on community ownership of housing, land, energy, money and more, from Stroud and well beyond.</p>
      </div>
      <a class="btn" href="https://growingcommons.substack.com/">Read Growing the Commons</a>
    </div>
  </section>

</main>
""" + footer(p)


def indent(text, n):
    pad = " " * n
    return "\n".join(pad + line if line else line for line in text.split("\n"))


def stories_page(posts):
    p = ""
    chips = ['<button class="filter topic-chip" type="button" data-topic="all" aria-pressed="true">All</button>']
    for t, label in LABELS.items():
        n = sum(1 for s in posts if s["topic"] == t)
        chips.append(f'<button class="filter topic-chip" type="button" data-topic="{t}" aria-pressed="false">{esc(label)} <span>{n}</span></button>')
    groups = []
    for year in sorted({s["date"].year for s in posts}, reverse=True):
        rows = []
        for s in [s for s in posts if s["date"].year == year]:
            rows.append(
                f'        <li class="story-row" data-topic="{s["topic"]}">\n'
                f'          <time datetime="{s["date"]:%Y-%m-%d}">{nice_date(s["date"])}</time>\n'
                f'          <div><a href="{s["slug"]}/">{esc(s["title"])}</a><p>{esc(s["excerpt"])}</p><span class="by">{esc(s["author"])}</span></div>\n'
                f'          <span class="topic">{esc(LABELS[s["topic"]])}</span>\n'
                f'        </li>')
        groups.append(f'      <section class="year-group" aria-label="{year}">\n        <h2 class="year">{year}</h2>\n'
                      f'        <ul class="story-rows">\n' + "\n".join(rows) + "\n        </ul>\n      </section>")
    return header("Stories from Stroud · Stroud Commons",
                  "News and longer reads from the people building Stroud's commons.", p, "stories") + f"""
<main id="main">

  <section class="page-head" aria-labelledby="page-title">
    <div class="wrap">
      <span class="kicker">Stories</span>
      <h1 id="page-title">Stories from Stroud</h1>
      <p class="lede">News, reports and longer reads from the people building Stroud's commons, since 2023.</p>
      <p class="write-in">Got a Stroud story? Send it to <a href="mailto:{MAIL}?subject=A%20story%20for%20the%20website">{MAIL}</a>. We publish news and longer pieces from anyone building commons in the district.</p>
    </div>
  </section>

  <section class="section stories-all" aria-label="All stories">
    <div class="wrap">
      <div class="filters" role="group" aria-label="Show stories by topic">
        {(chr(10) + "        ").join(chips)}
      </div>
{chr(10).join(groups)}
      <p class="empty" id="stories-empty" hidden>No stories on this topic yet.</p>
    </div>
  </section>

{GTC_BAND}
</main>
""" + footer(p)


def fill(path, name, block):
    text = path.read_text(encoding="utf-8")
    start, end = f"<!-- stories:{name}:start -->", f"<!-- stories:{name}:end -->"
    m = re.search(r"([ \t]*)" + re.escape(start) + r".*?" + re.escape(end), text, re.S)
    if not m:
        sys.exit(f"Markers for '{name}' not found in {path.name}")
    pad = m.group(1)
    new = pad + start + "\n" + indent(block, len(pad)) + "\n" + pad + end
    path.write_text(text[:m.start()] + new + text[m.end():], encoding="utf-8")


def main():
    posts = fetch_posts()
    stroud_slugs = {s["slug"] for s in posts}
    total = 0
    for s in posts:
        s["body"], images = clean(s["raw"], s["slug"], stroud_slugs)
        s["excerpt"] = excerpt(s["body"])
        total += images.bytes
        if images.missing:
            hosts = sorted({urllib.parse.urlparse(u).netloc for u in images.missing})
            print(f'  {len(images.missing)} picture(s) could not be fetched for {s["slug"]} ({", ".join(hosts)}), left out')
        for left in re.findall(r'href="(https?://[^"]*mlsend[^"]*)"', s["body"]):
            print(f'  note: newsletter tracking link left in {s["slug"]}: {left[:60]}…')
    for s in posts:
        out = ROOT / s["slug"] / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(story_page(s, posts), encoding="utf-8")
    (ROOT / "stories.html").write_text(stories_page(posts), encoding="utf-8")
    fill(ROOT / "index.html", "latest", cards(posts[:3], ""))
    fill(ROOT / "climbing.html", "climbing", cards([s for s in posts if s["topic"] == "climbing"][:3], ""))
    print(f"Wrote {len(posts)} stories and {total / 1e6:.1f} MB of pictures.")


if __name__ == "__main__":
    main()
