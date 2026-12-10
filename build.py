#!/usr/bin/env python3
"""Builds the GitHub Pages site in docs/ from prototype/index.html (the single source of truth).

Outputs
  docs/index.html, docs/<slug>/index.html   one page per lesson, each with its own URL
  docs/v2/...                               redirects from the old comparison URLs
  docs/games/<slug>/index.html              Brandon's Bible games, copied from games/ (see games/README.md)
  docs/sitemap.xml, robots.txt, llms.txt, llms-full.txt   search + AI-search files

Every page gets a title, description, canonical URL, Open Graph tags and JSON-LD structured data.
Flip INDEXABLE to True only when Yv'e has approved the wording and the site launches.
"""
import base64
import datetime
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "prototype" / "index.html"
OUT = ROOT / "docs"

SITE_URL = "https://tpotdoc.com"
CUSTOM_DOMAIN = "tpotdoc.com"  # written to docs/CNAME so GitHub Pages serves the site there
SITE_NAME = "The Principles of the Doctrine of Christ"
INDEXABLE = False  # draft: every page says noindex until launch
CF_ANALYTICS_TOKEN = "68a88602d3054c4ab0100cb75be105e6"  # Cloudflare Web Analytics site token (cookie-free). Empty = no analytics script.

# Loads Cloudflare Web Analytics, except on devices that opened tpotdoc.com/?dontcount (Yv'e's and Brandon's),
# so the admin dashboard shows real visitors. tpotdoc.com/?count turns counting back on for that device.
# Only counts on tpotdoc.com itself, never on the website-samples mirror.
COUNT_JS = """(function () {
  var KEY = 'tpotdoc-dontcount', q = location.search, skip = false, note = '';
  try {
    if (/[?&]dontcount\\b/.test(q)) { localStorage.setItem(KEY, '1'); note = 'This device will not be counted in the tpotdoc.com visitor numbers.'; }
    else if (/[?&]count\\b/.test(q)) { localStorage.removeItem(KEY); note = 'This device will be counted in the visitor numbers again.'; }
    skip = localStorage.getItem(KEY) === '1';
  } catch (e) {}
  if (note) document.addEventListener('DOMContentLoaded', function () {
    var d = document.createElement('div');
    d.setAttribute('role', 'status');
    d.textContent = note;
    d.style.cssText = 'position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:999;background:#1f2a5a;color:#fff;padding:12px 18px;border-radius:6px;font:15px/1.4 system-ui,sans-serif;max-width:90vw;text-align:center';
    document.body.appendChild(d);
    setTimeout(function () { d.remove(); }, 8000);
  });
  if (skip || !/(^|\\.)tpotdoc\\.com$/.test(location.hostname)) return;
  var s = document.createElement('script');
  s.defer = true;
  s.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  s.setAttribute('data-cf-beacon', '{"token": "__TOKEN__"}');
  document.head.appendChild(s);
})();
"""
# Content Security Policy (meta tag; GitHub Pages cannot send real headers). Only our own files, FormSubmit and
# Cloudflare Analytics are allowed to run or receive data. Page scripts live in site.js/go.js so no inline script is needed.
CSP = ("default-src 'self'; script-src 'self' https://static.cloudflareinsights.com; style-src 'self' 'unsafe-inline'; "
       "font-src 'self'; img-src 'self' data:; connect-src 'self' https://formsubmit.co https://cloudflareinsights.com; "
       "form-action 'self'; base-uri 'self'; object-src 'none'; upgrade-insecure-requests")
TODAY = datetime.date.today().isoformat()
SHOW_CARDS = False  # Measure of Faith cards are hidden while Yv'e revises them; True puts the /cards/ page back.

AUTHOR = {
    "@type": "Person",
    "name": "Dianna Bridges",
    "alternateName": "Yv'e Bridges",
    "description": "Bible teacher writing foundational lessons for new believers, based on Hebrews 6:1-2.",
}

# Pages: slug -> which source sections it holds, plus its search metadata.
PAGES = [
    {
        "slug": "", "sections": ["welcome", "foundations", "next"],
        "title": f"{SITE_NAME} | For New Believers",
        "description": "Welcome to the family of God. Simple Bible lessons for new Christians on all six foundations of Hebrews 6:1-2, from repentance to eternal judgment.",
        "type": "home",
    },
    {
        "slug": "start", "sections": ["journey"],
        "title": "Start Here: Climb the Six Foundation Stones",
        "description": "Start your walk with Christ here. Turn from dead works and climb six foundation stones, beginning with an interactive lesson on repentance.",
        "type": "journey", "nav": "Start Here",
    },
    {
        "slug": "mission", "sections": ["mission", "verse-band"],
        "title": "Our Mission: What Does TPOTDOC Mean?",
        "description": "TPOTDOC stands for The Principles Of The Doctrine Of Christ, the six foundations of faith in Hebrews 6:1-2, explained for new believers.",
        "type": "mission", "nav": "Mission",
    },
    {
        "slug": "repentance", "sections": ["repentance"],
        "title": "What Is Repentance? Meaning of Metanoia (Greek G3341)",
        "description": "Repentance means changing your mind about sin and God, and letting it turn your life around. A simple word study of metanoia for new believers.",
        "type": "lesson", "about": "Repentance", "published": "2026-09-23", "nav": "Repentance",
    },
    {
        "slug": "faith", "sections": ["faith"],
        "title": "What Is Faith Toward God? Meaning of Pistis (Greek G4102)",
        "description": "Faith means being persuaded that God is true and leaning your whole weight on Jesus. A simple word study of pistis, with Matthew 8 and 9.",
        "type": "lesson", "about": "Faith", "published": "2026-10-14", "nav": "Faith",
    },
    {
        "slug": "baptisms", "sections": ["baptisms"],
        "title": "Hebrew Roots of Baptism: Mikveh and Tevilah",
        "description": "Baptism was not a Christian invention: Jews immersed in a mikveh to be made clean. John the Baptist's baptism, and what 'baptized for the dead' means.",
        "type": "lesson", "about": "Baptism", "published": "2026-11-06", "nav": "Baptisms",
    },
    {
        "slug": "laying-on-of-hands", "sections": ["laying-on-of-hands"],
        "title": "What Is the Laying On of Hands? (Hebrews 6:2)",
        "description": "Laying on of hands is placing hands on someone in prayer to bless, heal, commission or receive the Holy Ghost. From Genesis 48 to Acts.",
        "type": "lesson", "about": "Laying on of hands", "published": "2026-11-08", "nav": "Laying on of Hands",
    },
    {
        "slug": "resurrection", "sections": ["resurrection"],
        "title": "What Is the Resurrection of the Dead? Bible Verses",
        "description": "God promises the dead will be raised bodily, as Jesus rose. Old Testament hope, people raised to life, and what Jesus and Paul taught.",
        "type": "lesson", "about": "Resurrection of the dead", "published": "2026-11-08", "nav": "Resurrection",
    },
    {
        "slug": "eternal-judgment", "sections": ["eternal-judgment"],
        "title": "What Is Eternal Judgment? What Jesus Taught",
        "description": "Eternal judgment is Jesus' final, forever verdict on every person. What He taught about the sheep and goats, hell, and escaping condemnation.",
        "type": "lesson", "about": "Eternal judgment", "published": "2026-11-08", "nav": "Eternal Judgment",
    },
    {
        "slug": "fruitful", "sections": ["fruitful"],
        "title": "Neither Barren nor Unfruitful: 2 Peter 1:8 Word Study",
        "description": "What 'barren' and 'unfruitful' mean in 2 Peter 1:8, and Peter's plan for growth: add to your faith virtue, knowledge, patience, godliness and love.",
        "type": "lesson", "about": "Spiritual growth", "published": "2026-10-13", "nav": "Fruitful",
    },
    {
        "slug": "questions", "sections": ["faq"],
        "title": "Questions New Believers Ask",
        "description": "Answers from God's Word to questions new Christians ask, like 'How do I know I really repented?'",
        "type": "faq",
    },
    {
        "slug": "ask", "sections": ["ask"],
        "title": "Ask a Question or Request Prayer",
        "description": "Send a question about the Christian faith or a prayer request. Every message is read personally and answered from God's Word.",
        "type": "contact",
    },
    {
        "slug": "churches", "sections": ["churches"],
        "title": "Churches and 24/7 Prayer We Recommend",
        "description": "Find a church that preaches the Word, pray 24/7 with the Billy Graham prayer line and BPN Radio, and play free Bible games for youth.",
        "type": "churches", "nav": "Churches",
    },
    {
        "slug": "prayers", "sections": ["prayers"],
        "title": "Scripture Prayers for Everyday Needs",
        "description": "Prayers from God's Word for everyday needs: before a test, when tested or tempted, when afraid or anxious, and for healing (Isaiah 53:5).",
        "type": "prayers", "nav": "Prayers",
    },
    {
        "slug": "about", "sections": ["about"],
        "title": "About Dianna \"Yv'e\" Bridges",
        "description": "Yv'e Bridges has taught God's Word in children's, youth, women's and singles ministries for decades, and wrote Praying A to Z.",
        "type": "about", "nav": "About",
    },
    {
        "slug": "privacy", "sections": ["privacy"],
        "title": "Privacy",
        "description": "What this site collects (only what you send through the Ask & Pray form), how it is delivered, and that we set no cookies and show no ads.",
        "type": "privacy",
    },
    {
        "slug": "cards", "sections": ["printables"],
        "title": "Measure of Faith Scripture Cards (Free Printable)",
        "description": "Free printable Scripture and prayer cards on the assurance of salvation: John 3:16, Romans 10:13, Acts 4:12 and more. Based on Romans 12:3.",
        "type": "cards",
    },
]
if not SHOW_CARDS:
    PAGES = [p for p in PAGES if p["slug"] != "cards"]

# Brandon's Bible games, copied verbatim from the linkbridges-games repo into games/ so they play on this site too
# (see games/README.md). The build serves each at /games/<slug>/ and makes only the edits listed in "swap".
GAMES = [
    {"slug": "lamp-unto-my-feet", "name": "Lamp Unto My Feet", "genre": "Adventure",
     "title": "Lamp Unto My Feet: A Free Bible Adventure Game",
     "swap": [('<a id="home" href="/">&larr; Home</a>', '<a id="home" href="../../">&larr; Home</a>'),
              ("  drawAcctButton();\n", "")]},  # no account button: sign-in needs linkbridges.org's game server
    {"slug": "armor-of-light", "name": "Armor of Light", "genre": "Card game",
     "title": "Armor of Light: A Free Christian Card Game",
     "swap": [('<a class="homelink center" href="/">Back to all games</a>', '<a class="homelink center" href="../../churches/#youth">Back to all games</a>'),
              ("Made for linkbridges.org.", "Made by Brandon Bridges.")]},
    {"slug": "watchmen-on-the-walls", "name": "Watchmen on the Walls", "genre": "Tower defense",
     "title": "Watchmen on the Walls: A Free Nehemiah Bible Game",
     "swap": [('A game by <a href="/">linkbridges.org</a>', 'A game by Brandon Bridges &middot; <a href="../../churches/#youth">More games</a>'),
              ('Made for <a href="/">linkbridges.org</a>,', "Made by Brandon Bridges,"),
              ("Progress is kept in this browser on this device. Sign in from the title screen with a username and a 4-digit passcode "
               "to keep it in your account too, and pick it up on any device. Erasing here forgets this device’s copy and signs it out; "
               "your account keeps its copy.", "Progress is kept in this browser on this device. Erasing here forgets it.")]},
]
LESSON_ORDER = ["repentance", "faith", "baptisms", "laying-on-of-hands", "resurrection", "eternal-judgment", "fruitful"]

# In-page anchors in the source, and where they live on the built site (relative to the home page).
ANCHORS = {
    "top": "", "foundations": "#foundations", "next": "#next", "journey": "start/",
    "repentance": "repentance/", "three-things": "repentance/#three-things",
    "fruit-of-repentance": "repentance/#fruit-of-repentance",
    "faith": "faith/", "baptisms": "baptisms/", "jewish-immersion": "baptisms/#jewish-immersion", "john-the-baptist": "baptisms/#john-the-baptist", "baptized-for-the-dead": "baptisms/#baptized-for-the-dead",
    "laying-on-of-hands": "laying-on-of-hands/", "resurrection": "resurrection/", "eternal-judgment": "eternal-judgment/", "fruitful": "fruitful/", "faq": "questions/", "ask": "ask/",
    "printables": "cards/", "churches": "churches/", "prayers": "prayers/", "about": "about/",
    "privacy": "privacy/", "mission": "mission/", "prayer-for-a-test": "prayers/#prayer-for-a-test", "prayer-when-tested": "prayers/#prayer-when-tested",
    "prayer-when-afraid": "prayers/#prayer-when-afraid", "prayer-for-healing": "prayers/#prayer-for-healing", "youth": "churches/#youth",
}


# ---------- parsing ----------

def grab(pattern, text, flags=re.S):
    m = re.search(pattern, text, flags)
    if not m:
        raise SystemExit(f"build.py: could not find {pattern!r} in {SRC.name}")
    return m.group(0)


def parse(src):
    parts = {
        "fonts": "\n".join(re.findall(r"<link [^>]*>", src.split("<style>")[0])),
        "style": grab(r"<style>.*?</style>", src),
        "header": grab(r'<header class="site">.*?</header>', src),
        "footer": grab(r"<footer>.*?</footer>", src),
        "script": grab(r"<script>.*?</script>", src),
        "main": grab(r'<main id="top">.*?</main>', src),
    }
    sections = {}
    for m in re.finditer(r'\n  (<section([^>]*)>.*?\n  </section>|<div class="verse-band">.*?\n  </div>)', parts["main"], re.S):
        block = m.group(1)
        if block.startswith('<div class="verse-band">'):
            key = "verse-band"
        else:
            idm = re.search(r'id="([^"]+)"', m.group(2) or "")
            key = idm.group(1) if idm else "welcome"
        sections[key] = block
    return parts, sections


# ---------- helpers ----------

def page_url(slug):
    return f"{SITE_URL}/" + (f"{slug}/" if slug else "")


def text_of(fragment):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", fragment, flags=re.S)
    t = re.sub(r"</(p|li|h[1-6]|dt|dd|summary|figure|blockquote|div)>", "\n", t)
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in t.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def faq_items(sections):
    out = []
    for m in re.finditer(r'<details class="faq-item"[^>]*>\s*<summary>(.*?)</summary>\s*<div class="faq-answer">(.*?)</div>\s*</details>', sections.get("faq", ""), re.S):
        answer = re.sub(r'<p class="draft-note">.*?</p>', "", m.group(2), flags=re.S)  # review notes stay out of structured data
        out.append((text_of(m.group(1)), text_of(answer).replace("\n", " ")))
    return out


def rewrite_links(fragment, root, home):
    """Point source #anchors at the page that now holds them; fix asset paths for the page's depth."""
    def fix(m):
        target = m.group(1)
        if target not in ANCHORS:
            print(f"  warning: unmapped anchor #{target}")
            return m.group(0)
        return f'href="{home}{ANCHORS[target]}"'
    fragment = re.sub(r'href="#([\w-]+)"', fix, fragment)
    fragment = fragment.replace('src="img/', f'src="{root}img/')
    fragment = fragment.replace('src="printables/', f'src="{root}printables/')
    fragment = fragment.replace('href="printables/', f'href="{root}printables/')
    fragment = fragment.replace('href="games/', f'href="{root}games/')
    return fragment


DATE_MODIFIED = re.compile(r'"dateModified": "\d{4}-\d{2}-\d{2}"')
FOOTER_TIME = re.compile(r'<time datetime="[^"]*">[^<]*</time>')
LASTMOD = re.compile(r"<url><loc>([^<]+)</loc><lastmod>(\d{4}-\d{2}-\d{2})</lastmod></url>")


def undated(text):
    """A page with its dates blanked, so two builds of the same content compare equal."""
    return FOOTER_TIME.sub("<time></time>", DATE_MODIFIED.sub('"dateModified": ""', text))


def snapshot():
    """What the last build left in docs/: every page's text, and each address's date from sitemap.xml."""
    pages = {f.relative_to(OUT).as_posix(): f.read_text() for f in OUT.rglob("*.html")} if OUT.exists() else {}
    sitemap = OUT / "sitemap.xml"
    return pages, (dict(LASTMOD.findall(sitemap.read_text())) if sitemap.exists() else {})


def settle_dates(urls, old_pages, old_dates):
    """Give each page the date its content last changed, not the date of this build.

    The build first stamps today's date everywhere. Here a page whose content matches the last build gets its
    old date back, so building twice changes nothing and search engines only see a new date when a page really
    changed. The footer's "Last updated" is the newest of those dates. Returns {address: date}.
    """
    dates = {}
    for url in urls:
        rel = url[len(SITE_URL):].lstrip("/") + "index.html"
        new = (OUT / rel).read_text()
        same = rel in old_pages and undated(old_pages[rel]) == undated(new)
        dates[url] = old_dates[url] if same and url in old_dates else TODAY
    newest = datetime.date.fromisoformat(max(dates.values()))
    footer_time = f'<time datetime="{newest.isoformat()}">{newest.strftime("%B")} {newest.day}, {newest.year}</time>'
    by_rel = {url[len(SITE_URL):].lstrip("/") + "index.html": d for url, d in dates.items()}
    for f in OUT.rglob("*.html"):
        text = f.read_text()
        fixed = FOOTER_TIME.sub(footer_time, text)
        rel = f.relative_to(OUT).as_posix()
        if rel in by_rel:
            fixed = DATE_MODIFIED.sub(f'"dateModified": "{by_rel[rel]}"', fixed)
        if fixed != text:
            f.write_text(fixed)
    return dates, newest.isoformat()


def promote_heading(fragment):
    """A lesson's h2 becomes the page's single h1."""
    return re.sub(r"<h2([^>]*)>(.*?)</h2>", r"<h1\1>\2</h1>", fragment, count=1, flags=re.S)


# ---------- page shell ----------

PAGE_CSS = """
<style>
  .pager { border-top: 1px solid var(--line); padding-block: 24px; }
  .pager .wrap { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
  .pager a { font-weight: 600; text-decoration: none; }
</style>"""


def head(parts, title, description, canonical, og_image, jsonld, extra="", noindex=False):
    robots = "index, follow, max-snippet:-1, max-image-preview:large" if INDEXABLE and not noindex else "noindex, nofollow"
    analytics = '<script defer src="/count.js"></script>' if CF_ANALYTICS_TOKEN else ""
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>' for obj in jsonld)
    t, d = html.escape(title), html.escape(description)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{t}</title>
<meta name="description" content="{d}">
<meta name="robots" content="{robots}">
<meta name="author" content="Dianna (Yv'e) Bridges">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="text/plain" title="LLM summary" href="{SITE_URL}/llms.txt">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{og_image}">
<meta name="theme-color" content="#1f2d5c">
<link rel="icon" type="image/png" href="{SITE_URL}/img/favicon.png">
<link rel="apple-touch-icon" href="{SITE_URL}/img/logo.png">
{ld}
<style>:root{{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
<link rel="preload" href="/fonts/fraunces.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
{parts['style']}
{PAGE_CSS}
{extra}
{analytics}
</head>
<body>"""


def website_ld(url):
    return {
        "@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME,
        "alternateName": "TPOTDOC", "url": url, "inLanguage": "en",
        "description": PAGES[0]["description"], "author": AUTHOR, "publisher": AUTHOR,
        "about": [{"@type": "Thing", "name": n} for n in ["Repentance", "Faith", "Baptism", "Laying on of hands", "Resurrection of the dead", "Eternal judgment"]],
    }


def faq_ld(items):
    return {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items],
    }


def breadcrumb_ld(page):
    crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": page_url("")}]
    if page["slug"]:
        crumbs.append({"@type": "ListItem", "position": 2, "name": page.get("nav") or page["title"].split(" | ")[0], "item": page_url(page["slug"])})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}


def page_ld(page, sections):
    url = page_url(page["slug"])
    out = [breadcrumb_ld(page)]
    if page["type"] == "home":
        out.insert(0, website_ld(url))
    elif page["type"] == "lesson":
        out.insert(0, {
            "@context": "https://schema.org", "@type": ["Article", "LearningResource"],
            "headline": page["title"].split(" | ")[0], "description": page["description"],
            "url": url, "mainEntityOfPage": url, "inLanguage": "en",
            "author": AUTHOR, "publisher": AUTHOR,
            "datePublished": page["published"], "dateModified": TODAY,
            "image": f"{SITE_URL}/img/og.png",
            "about": {"@type": "Thing", "name": page["about"]},
            "educationalLevel": "Beginner", "audience": {"@type": "Audience", "audienceType": "New Christians"},
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": page_url("")},
            "citation": "The New Strong's Exhaustive Concordance of the Bible, Thomas Nelson Publishers, 1990",
        })
    elif page["type"] == "faq":
        out.insert(0, faq_ld(faq_items(sections)))
    elif page["type"] == "churches":
        churches = re.findall(r'<article class="church">\s*<h3>(.*?)</h3>.*?<a href="([^"]+)"', sections.get("churches", ""), re.S)
        out.insert(0, {
            "@context": "https://schema.org", "@type": "ItemList", "name": page["title"],
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {"@type": "Organization", "name": html.unescape(n), "url": u}}
                                for i, (n, u) in enumerate(churches)],
        })
    elif page["type"] == "prayers":
        out.insert(0, {
            "@context": "https://schema.org", "@type": "CollectionPage", "name": page["title"],
            "description": page["description"], "url": url, "inLanguage": "en", "author": AUTHOR,
            "hasPart": [{"@type": "CreativeWork", "name": text_of(h), "url": f"{url}#{i}"}
                        for i, h in re.findall(r'<article class="prayer" id="([^"]+)">.*?<h3>(.*?)</h3>', sections.get("prayers", ""), re.S)],
        })
    elif page["type"] == "about":
        out.insert(0, {
            "@context": "https://schema.org", "@type": "ProfilePage", "url": url,
            "mainEntity": {**AUTHOR, "image": f"{SITE_URL}/img/dianna.jpg"},
        })
    elif page["type"] == "mission":
        out.insert(0, {"@context": "https://schema.org", "@type": "AboutPage", "name": page["title"], "description": page["description"],
                       "url": url, "author": AUTHOR, "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": page_url("")}})
    elif page["type"] == "journey":
        out.insert(0, {"@context": "https://schema.org", "@type": ["WebPage", "LearningResource"], "name": page["title"],
                       "description": page["description"], "url": url, "inLanguage": "en", "author": AUTHOR,
                       "learningResourceType": "Interactive lesson", "educationalLevel": "Beginner",
                       "about": {"@type": "Thing", "name": "Repentance"},
                       "audience": {"@type": "Audience", "audienceType": "New Christians"},
                       "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": page_url("")}})
    elif page["type"] == "privacy":
        out.insert(0, {"@context": "https://schema.org", "@type": "WebPage", "name": "Privacy", "url": url, "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": page_url("")}})
    elif page["type"] == "cards":
        out.insert(0, {
            "@context": "https://schema.org", "@type": "DigitalDocument", "name": "Measure of Faith cards, Set 1: Assurance of Salvation",
            "description": page["description"], "encodingFormat": "application/pdf", "isAccessibleForFree": True,
            "url": f"{SITE_URL}/printables/measure-of-faith/measure-of-faith-set-1.pdf", "author": AUTHOR,
        })
    return out


def game_csp_meta(s, slug):
    """The site's Content-Security-Policy for a game page. Each game is one page with its code in one inline <script>,
    so instead of allowing every inline script, the policy allows exactly that script by its SHA-256 hash.
    Call this last, after every edit to the page: changing the script changes its hash."""
    inline = [m.group(2) for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", s, flags=re.S)
              if "src=" not in m.group(1) and "application/ld+json" not in m.group(1)]
    if not inline:
        raise SystemExit(f"games/{slug}.html: no inline game script found; re-check game_csp_meta()")
    if not re.search(r"<meta charset=", s, flags=re.I) or "Content-Security-Policy" in s:
        raise SystemExit(f"games/{slug}.html: expected a <meta charset> tag and no policy yet; re-check game_csp_meta()")
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode() + "'" for js in inline)
    csp = CSP.replace("script-src 'self'", f"script-src 'self' {hashes}", 1)
    return f'<meta http-equiv="Content-Security-Policy" content="{csp}">'


def build_games(og_image):
    """Copy each game to docs/games/<slug>/ with this site's head tags, local fonts and links back to TPOTDOC."""
    shutil.copytree(ROOT / "games" / "fonts", OUT / "games" / "fonts")
    robots = "index, follow, max-image-preview:large" if INDEXABLE else "noindex, nofollow"
    analytics = '<script defer src="/count.js"></script>' if CF_ANALYTICS_TOKEN else ""
    for g in GAMES:
        s = (ROOT / "games" / f"{g['slug']}.html").read_text()
        for old, new in g["swap"]:
            if old not in s:
                raise SystemExit(f"games/{g['slug']}.html: expected text not found (re-check the swap list in GAMES): {old}")
            s = s.replace(old, new)
        # Sign-in and cloud saves need linkbridges.org's game server (/api), which this site doesn't have, and an account
        # would break the privacy page's promise that only the Ask & Pray form collects anything. So the games stay
        # on-device here: every call to the server answers "no connection" without sending anything, and the
        # Sign In buttons are hidden. Progress still saves in the browser.
        s, n = re.subn(r"fetch\('/api',", "Promise.resolve(null)||fetch('/api',", s)
        if n != 1:
            raise SystemExit(f"games/{g['slug']}.html: expected one call to the game server, found {n}; re-check build_games()")
        s = s.replace("</head>", "<style>.acct-btn,.acct-status{display:none!important}</style>\n</head>", 1)
        # Google Fonts would break the privacy page's promise, so the games use the self-hosted copies in games/fonts/.
        s, n = re.subn(r'<link\b[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\s*', "", s)
        if n:
            s = s.replace("</head>", '<link rel="stylesheet" href="../fonts/fonts.css">\n</head>', 1)
        leftover = re.findall(r'href="/"|fonts\.googleapis|fonts\.gstatic', s)
        if leftover:
            raise SystemExit(f"games/{g['slug']}.html: still has {leftover}; add it to the swap list in GAMES")
        desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', s).group(1))
        url = f"{SITE_URL}/games/{g['slug']}/"
        t, d = html.escape(g["title"]), html.escape(desc)
        s = re.sub(r"<title>.*?</title>", f"<title>{t}</title>", s, count=1, flags=re.S)
        ld = {"@context": "https://schema.org", "@type": "VideoGame", "name": g["name"], "description": desc, "url": url,
              "author": {"@type": "Person", "name": "Brandon Bridges"}, "genre": g["genre"], "gamePlatform": "Web browser",
              "applicationCategory": "Game", "operatingSystem": "Any", "isAccessibleForFree": True, "inLanguage": "en",
              "image": og_image, "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": page_url("")}}
        tags = f"""<meta name="robots" content="{robots}">
<meta name="author" content="Brandon Bridges">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="{SITE_URL}/img/favicon.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{analytics}
"""
        s = s.replace("</head>", tags + "</head>", 1)
        if not re.search(r"<h1[\s>]", re.sub(r"<script\b.*?</script>", "", s, flags=re.S)):  # canvas games: a heading for screen readers and search
            s = s.replace("<body>", '<body>\n<h1 style="position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;'
                          f'clip:rect(0,0,0,0);white-space:nowrap;border:0">{html.escape(g["name"])}</h1>', 1)
        s = re.sub(r"<meta charset=[^>]*>", lambda m: m.group(0) + "\n" + game_csp_meta(s, g["slug"]), s, count=1, flags=re.I)
        dest = OUT / "games" / g["slug"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(s)
        g["description"] = desc


def pager(page, home):
    if page["slug"] not in LESSON_ORDER:
        return ""
    i = LESSON_ORDER.index(page["slug"])
    by_slug = {p["slug"]: p for p in PAGES}
    prev_link = f'<a href="{home}{LESSON_ORDER[i-1]}/">← {by_slug[LESSON_ORDER[i-1]]["nav"]}</a>' if i > 0 else f'<a href="{home}#foundations">← All foundations</a>'
    next_link = f'<a href="{home}{LESSON_ORDER[i+1]}/">Next: {by_slug[LESSON_ORDER[i+1]]["nav"]} →</a>' if i + 1 < len(LESSON_ORDER) else f'<a href="{home}questions/">Questions &amp; answers →</a>'
    return f'<nav class="pager" aria-label="Lessons"><div class="wrap">{prev_link}{next_link}</div></nav>'


# ---------- build ----------

def build():
    src = SRC.read_text()
    parts, sections = parse(src)

    old_pages, old_dates = snapshot()
    if OUT.exists():
        for child in OUT.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "prototype" / "img").iterdir():
        if f.suffix.lower() in (".jpg", ".png"):
            shutil.copy2(f, OUT / "img" / f.name)
    cards = ROOT / "printables" / "measure-of-faith"
    if SHOW_CARDS:
        (OUT / "printables" / "measure-of-faith" / "img").mkdir(parents=True, exist_ok=True)
        shutil.copy2(cards / "measure-of-faith-set-1.pdf", OUT / "printables" / "measure-of-faith")
        for f in (cards / "img").glob("*.png"):
            shutil.copy2(f, OUT / "printables" / "measure-of-faith" / "img" / f.name)
    (OUT / ".nojekyll").touch()
    (OUT / "CNAME").write_text(CUSTOM_DOMAIN + "\n")
    og = f"{SITE_URL}/img/og.png"

    # Old one-page links (e.g. /#ask) forward to the page that now holds that section.
    moved = {k: v for k, v in ANCHORS.items() if v and not v.startswith("#") and (SHOW_CARDS or k != "printables")}
    (OUT / "go.js").write_text("(function(){var m=" + json.dumps(moved) +
                               ";var h=location.hash.slice(1);if(m[h])location.replace(m[h]);})();\n")
    hash_redirect = '<script src="/go.js"></script>'
    if CF_ANALYTICS_TOKEN:
        (OUT / "count.js").write_text(COUNT_JS.replace("__TOKEN__", CF_ANALYTICS_TOKEN))
    (OUT / "site.js").write_text(re.sub(r"^<script>\s*|\s*</script>$", "", parts["script"]).strip() + "\n")
    site_script = '<script src="/site.js"></script>'
    shutil.copytree(ROOT / "prototype" / "fonts", OUT / "fonts")
    build_games(og)

    for page in PAGES:
        root = "../" if page["slug"] else ""
        body = "\n".join(sections[k] for k in page["sections"])
        if page["slug"]:
            body = promote_heading(body)
        body = rewrite_links(body, root, root)
        header = rewrite_links(parts["header"], root, root)
        if page["slug"]:
            target = f'href="{root}{page["slug"]}/"'
            header = header.replace(target, target + ' aria-current="page"', 1)
        doc = head(parts, page["title"], page["description"], page_url(page["slug"]), og, page_ld(page, sections),
                   extra="" if page["slug"] else hash_redirect)
        doc += "\n" + header
        doc += f'\n<main id="top">\n  {body}\n</main>\n' + pager(page, root) + "\n"
        doc += rewrite_links(parts["footer"], root, root) + "\n" + site_script + "\n</body>\n</html>\n"
        dest = OUT / page["slug"] / "index.html" if page["slug"] else OUT / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(doc)

    # 404 page. GitHub Pages serves docs/404.html for any missing path, so every link on it is root-relative.
    lessons = {p["slug"]: p for p in PAGES}
    links = "".join(f'<li><a href="/{sl}/">{html.escape(lessons[sl]["nav"])}</a></li>' for sl in LESSON_ORDER)
    body = f"""  <section class="block lesson" id="not-found">
    <div class="wrap">
      <div class="section-head">
        <p class="eyebrow">Page not found</p>
        <h1>We could not find that page</h1>
        <p class="big-def">The link may be old or mistyped. Everything on the site is still here, one foundation stone at a time.</p>
        <figure class="scripture">
          <p>“I am the way, the truth, and the life: no man cometh unto the Father, but by me.”</p>
          <cite>John 14:6</cite>
        </figure>
      </div>
      <div class="about-body">
        <p><a class="btn primary" href="/">Go to the home page</a></p>
        <h3>Lessons</h3>
        <ul>{links}</ul>
        <p>Or <a href="/ask/">ask a question or request prayer</a>.</p>
      </div>
    </div>
  </section>"""
    doc = head(parts, "Page not found", "That page is not here. Find the lessons, prayers and the Ask & Pray form on " + SITE_NAME + ".",
               f"{SITE_URL}/404.html", og, [{"@context": "https://schema.org", "@type": "WebPage", "name": "Page not found"}], noindex=True)
    doc += "\n" + rewrite_links(parts["header"], "/", "/")
    doc += f'\n<main id="top">\n{body}\n</main>\n' + rewrite_links(parts["footer"], "/", "/") + "\n" + site_script + "\n</body>\n</html>\n"
    (OUT / "404.html").write_text(doc)

    # The comparison period used /v2/ URLs; keep them working by forwarding to the new addresses.
    for page in PAGES:
        target = page_url(page["slug"])
        dest = OUT / "v2" / page["slug"] / "index.html" if page["slug"] else OUT / "v2" / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Moved</title>
<meta name="robots" content="noindex"><link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace({json.dumps(target)} + location.hash);</script>
</head><body><p>This page moved to <a href="{target}">{target}</a>.</p></body></html>
""")

    # sitemap.xml
    urls = [page_url(p["slug"]) for p in PAGES] + [f"{SITE_URL}/games/{g['slug']}/" for g in GAMES]
    dates, newest = settle_dates(urls, old_pages, old_dates)
    sm =['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{u}</loc><lastmod>{dates[u]}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n")

    # robots.txt: welcome search engines and AI assistants (only honored at a domain root)
    bots = ["*", "Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
            "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended"]
    robots = "\n".join(f"User-agent: {b}\nAllow: /\n" for b in bots) + f"\nSitemap: {SITE_URL}/sitemap.xml\n"
    (OUT / "robots.txt").write_text(robots)

    # llms.txt (llmstxt.org) and llms-full.txt: plain summaries AI assistants can read and quote
    by_slug = {p["slug"]: p for p in PAGES}
    lines = [f"# {SITE_NAME}", "",
             "> Simple, Scripture-based Bible lessons for people who are new to faith in Jesus Christ, built on the six foundations named in Hebrews 6:1-2: repentance from dead works, faith toward God, the doctrine of baptisms, laying on of hands, resurrection of the dead, and eternal judgment. Written by Dianna \"Yv'e\" Bridges. Scripture quotations are KJV; Greek word studies use Strong's Concordance.",
             "", "## Lessons"]
    lines += [f"- [{by_slug[s]['title'].split(' | ')[0]}]({page_url(s)}): {by_slug[s]['description']}" for s in LESSON_ORDER]
    lines += ["", "## Help for new believers"]
    lines += [f"- [{by_slug[s]['title'].split(' | ')[0]}]({page_url(s)}): {by_slug[s]['description']}" for s in ["prayers", "questions", "ask", "churches", "cards", "about"] if s in by_slug]
    lines += ["", "## Bible games for youth (by Brandon Bridges; Scripture in the games is ESV)"]
    lines += [f"- [{g['name']}]({SITE_URL}/games/{g['slug']}/): {g['description']}" for g in GAMES]
    lines += ["", "## Optional",f"- [Full text of every lesson]({SITE_URL}/llms-full.txt): all lessons as plain text"]
    (OUT / "llms.txt").write_text("\n".join(lines) + "\n")

    full = [f"# {SITE_NAME}", f"Source: {SITE_URL}/", f"Updated: {newest}", ""]
    for p in PAGES[1:]:
        full += [f"## {p['title'].split(' | ')[0]}", f"URL: {page_url(p['slug'])}", "",
                 "\n\n".join(text_of(sections[k]) for k in p["sections"]), ""]
    (OUT / "llms-full.txt").write_text("\n".join(full) + "\n")

    print(f"Built {len(PAGES)} pages, /v2/ redirects, sitemap, robots.txt, llms.txt. Indexable: {INDEXABLE}")


if __name__ == "__main__":
    build()
