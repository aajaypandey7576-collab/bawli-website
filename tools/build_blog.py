#!/usr/bin/env python3
"""Build the Bawli journal (blog) for bawli.in.

Source:  content/posts/<slug>.html  -> first line is an HTML comment holding JSON front-matter,
         the rest is the article body (plain HTML: <p>, <h2 id="...">, <ul>, <table> ...).
Output:  blog/<slug>/index.html, blog/index.html, sitemap.xml, robots.txt

Run from the repo root:  python3 tools/build_blog.py
No third-party packages needed.
"""
import hashlib, html, json, os, re, sys
from datetime import date

SITE = "https://www.bawli.in"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, "content", "posts")
WA = "https://wa.me/918527626040?text=" + "Hi%20Bawli%2C%20I%20read%20your%20blog%20and%20want%20to%20check%20dates"
AUTHOR = "Aajay Pandey"
STATIC_PAGES = [("/", "1.0", "weekly"), ("/partners", "0.6", "monthly"), ("/treehouse/", "0.7", "monthly"), ("/blog/", "0.8", "weekly")]

FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">')


def esc(s):
    return html.escape(s, quote=True)


def load_posts():
    posts = []
    for fn in sorted(os.listdir(POSTS_DIR)):
        if not fn.endswith(".html"):
            continue
        raw = open(os.path.join(POSTS_DIR, fn), encoding="utf-8").read()
        m = re.match(r"\s*<!--(.*?)-->", raw, re.S)
        if not m:
            sys.exit(f"{fn}: missing JSON front-matter comment")
        meta = json.loads(m.group(1))
        meta["slug"] = fn[:-5]
        meta["body"] = raw[m.end():].strip()
        meta.setdefault("updated", meta["date"])
        if meta.get("draft"):
            continue
        for k in ("title", "description", "date", "category", "image", "imageAlt"):
            if not meta.get(k):
                sys.exit(f"{fn}: front-matter needs '{k}'")
        if len(meta["description"]) > 155:
            print(f"WARN {fn}: description is {len(meta['description'])} chars (aim <= 155)")
        if len(meta.get("seoTitle", meta["title"])) > 60:
            print(f"WARN {fn}: seoTitle over 60 chars")
        posts.append(meta)
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def head(title, desc, url, image, extra=""):
    CSSV = hashlib.md5(open(os.path.join(ROOT, "blog", "blog.css"), "rb").read()).hexdigest()[:8]
    return f"""<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Bawli Treehouse">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/images/logo.png">
{FONT}
<link rel="stylesheet" href="/blog/blog.css?v={CSSV}">
{extra}
</head>
<body>
<header class="top">
  <a class="brand" href="/"><img src="/images/logo.png" alt="Bawli logo" width="34" height="34">BAWLI</a>
  <nav><a href="/#stays">Stays</a><a href="/#gallery">Gallery</a><a href="/blog/">Journal</a><a href="/partners">Travel Agents</a></nav>
  <a class="btn" href="/#book">Book your dates</a>
</header>
"""


FOOT = f"""<footer>
  <p><a href="/">Bawli Treehouse &amp; Riverside Cottage</a> · Riverside, Central Jibhi, Kullu, Himachal Pradesh 175123</p>
  <p><a href="tel:+918527626040">+91 85276 26040</a> · <a href="mailto:stay@bawli.in">stay@bawli.in</a> · <a href="https://www.instagram.com/bawli.treehouse/">@bawli.treehouse</a></p>
</footer>
<a class="wa" href="{WA}" rel="nofollow">WhatsApp us</a>
</body></html>
"""


def nice(d):
    y, m, dd = map(int, d.split("-"))
    return date(y, m, dd).strftime("%-d %B %Y")


def toc_from(body):
    items = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)
    if len(items) < 3:
        return ""
    lis = "".join(f'<li><a href="#{i}">{re.sub("<.*?>", "", t)}</a></li>' for i, t in items)
    return f'<nav class="toc" aria-label="Contents"><strong>In this guide</strong><ol>{lis}</ol></nav>'


def card(p):
    return (f'<a class="card" href="/blog/{p["slug"]}/"><img src="{p["image"]}" alt="{esc(p["imageAlt"])}" loading="lazy">'
            f'<div><span>{esc(p["category"])}</span><h3>{esc(p["title"])}</h3><p>{esc(p["description"])}</p></div></a>')


def render_post(p, all_posts):
    url = f"{SITE}/blog/{p['slug']}/"
    title = p.get("seoTitle", p["title"])
    words = len(re.sub("<.*?>", " ", p["body"]).split())
    mins = max(3, round(words / 220))
    graph = [
        {"@type": "BlogPosting", "@id": url + "#article", "headline": p["title"], "description": p["description"],
         "image": SITE + p["image"], "datePublished": p["date"], "dateModified": p["updated"],
         "author": {"@type": "Person", "name": AUTHOR, "jobTitle": "Founder & Host, Bawli Treehouse", "url": SITE + "/", "worksFor": {"@id": SITE + "/#lodging"}},
         "publisher": {"@type": "Organization", "name": "Bawli Treehouse", "url": SITE + "/", "logo": {"@type": "ImageObject", "url": SITE + "/images/logo.png"}, "sameAs": ["https://www.instagram.com/bawli.treehouse/", "https://youtu.be/MgBOdW1Kgss"]},
         "mainEntityOfPage": url, "keywords": ", ".join(p.get("keywords", [])), "wordCount": words, "inLanguage": "en-IN"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Journal", "item": SITE + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]},
    ]
    faq_html = ""
    if p.get("faq"):
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in p["faq"]]})
        faq_html = '<h2 id="faq">Frequently asked questions</h2><div class="faq">' + "".join(
            f'<details><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>' for f in p["faq"]) + "</div>"
    ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False) + "</script>"
    rel = [q for q in all_posts if q["slug"] in p.get("related", [])] or [q for q in all_posts if q["slug"] != p["slug"]][:3]
    rel_html = f'<section class="related"><h2>Keep reading</h2><div class="cards">{"".join(card(q) for q in rel[:3])}</div></section>' if rel else ""
    upd = f' · Updated {nice(p["updated"])}' if p["updated"] != p["date"] else ""
    # Brand suffix only when the full <title> still fits in 60 characters.
    full_title = title + " | Bawli" if len(title) + 8 <= 60 else title
    return head(full_title, p["description"], url, p["image"], ld) + f"""
<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> / <a href="/blog/">Journal</a> / {esc(p["category"])}</div>
  <article>
    <div class="eyebrow">{esc(p["category"])}</div>
    <h1>{esc(p["title"])}</h1>
    <p class="dek">{esc(p.get("dek", p["description"]))}</p>
    <div class="meta"><span>By {AUTHOR}, Founder &amp; Host</span><span>{nice(p["date"])}{upd}</span><span>{mins} min read</span></div>
    <img class="hero" src="{p["image"]}" alt="{esc(p["imageAlt"])}" width="1600" height="900" fetchpriority="high">
    <div class="cap">{esc(p["imageAlt"])}</div>
    {toc_from(p["body"])}
    {p["body"]}
    {faq_html}
    <section class="cta">
      <h2>Stay above the river at Bawli</h2>
      <p>Private duplex treehouse with its own jacuzzi, plus a riverside cottage, in central Jibhi. Breakfast included. Book direct for the best rate.</p>
      <div class="row"><a class="btn" href="/#book">Check your dates</a><a class="btn ghost" href="{WA}" rel="nofollow">WhatsApp +91 85276 26040</a></div>
      <p class="follow">Follow Bawli: <a href="https://www.instagram.com/bawli.treehouse/" rel="noopener">Instagram</a> · <a href="https://youtu.be/MgBOdW1Kgss" rel="noopener">YouTube treehouse walkthrough</a></p>
    </section>
    <div class="author"><img src="/images/logo.png" alt="Bawli"><div><strong style="color:var(--ivory)">{AUTHOR}</strong> runs Bawli Treehouse in Jibhi and hosts guests year-round. Questions about your trip? <a href="{WA}" rel="nofollow">Message us on WhatsApp</a>.</div></div>
  </article>
  {rel_html}
</main>
""" + FOOT


def render_index(posts):
    url = SITE + "/blog/"
    desc = "Local guides to Jibhi and Tirthan Valley from the hosts at Bawli Treehouse: where to stay, how to reach, snow, treks, cafes and romantic getaways."
    ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "Blog", "name": "The Bawli Journal", "url": url,
        "description": desc, "publisher": {"@type": "Organization", "name": "Bawli Treehouse"},
        "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{SITE}/blog/{p['slug']}/", "datePublished": p["date"]} for p in posts]},
        ensure_ascii=False) + "</script>"
    return head("Jibhi Travel Guides & Stories | The Bawli Journal", desc, url, posts[0]["image"] if posts else "/images/hero.jpg", ld) + f"""
<main class="wrap" style="max-width:1100px">
  <section class="bloghead">
    <div class="eyebrow">The Bawli Journal</div>
    <h1>Jibhi, from the people who live by the river.</h1>
    <p class="dek">Honest, local guides to Jibhi and Tirthan Valley — where to stay, how to get here, when the snow comes, and how to make the most of a few slow days in the mountains.</p>
  </section>
  <div class="cards">{"".join(card(p) for p in posts)}</div>
  <div style="height:60px"></div>
</main>
""" + FOOT


def main():
    posts = load_posts()
    for p in posts:
        out = os.path.join(ROOT, "blog", p["slug"])
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(render_post(p, posts))
    open(os.path.join(ROOT, "blog", "index.html"), "w", encoding="utf-8").write(render_index(posts))
    today = date.today().isoformat()
    urls = [(SITE + path, today if path == "/blog/" else None, pr, fq) for path, pr, fq in STATIC_PAGES]
    urls += [(f"{SITE}/blog/{p['slug']}/", p["updated"], "0.7", "monthly") for p in posts]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lm, pr, fq in urls:
        sm.append(f"  <url><loc>{loc}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") + f"<changefreq>{fq}</changefreq><priority>{pr}</priority></url>")
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Built {len(posts)} posts, blog index, sitemap.xml, robots.txt")


if __name__ == "__main__":
    main()
