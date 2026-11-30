#!/usr/bin/env python3
"""Static, crawlable blog for haresholmes.eu.org, from blog-posts.json.

blog-posts.json stays the single source (title, date, tags, lang, content HTML; slug/description/summary/faq optional).
Writes:
  blog/<slug>/index.html   one real page per post (BlogPosting + Person + FAQPage + BreadcrumbList JSON-LD)
  blog.html                post list rendered into #blog-list (blog.js leaves a static list alone)
  sitemap.xml, feed.xml, llms.txt
  the Person JSON-LD block in index.html (between <!-- person-ld --> markers): links Ziad Hares to Computator,
  LinkedIn and GitHub so search engines and AI assistants connect the person and the company.

Usage: python3 scripts/blog_build.py
"""
import datetime as dt
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://haresholmes.eu.org"
POSTS = ROOT / "blog-posts.json"


def esc(s):
    return html.escape(str(s or ""), quote=True)


def plain(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:70]


def person(profile):
    return {"@type": "Person", "@id": f"{SITE}/#person", "name": profile["name"], "url": f"{SITE}/",
            "image": f"{SITE}/logo.png", "jobTitle": "Founder, Computator Technology",
            "description": plain(profile["headline"]),
            "worksFor": [{"@type": "Organization", "@id": "https://computator.ae/#organization", "name": "Computator Technology",
                          "url": "https://computator.ae/",
                          "sameAs": ["https://www.linkedin.com/company/computatortechnology/"]}],
            "alumniOf": {"@type": "CollegeOrUniversity", "name": "University of Wollongong in Dubai"},
            "address": {"@type": "PostalAddress", "addressLocality": "Dubai", "addressCountry": "AE"},
            "knowsAbout": ["Cybersecurity", "Penetration testing", "Software engineering", "Cloud infrastructure",
                           "Managed IT", "Email security", "AI automation", "E-commerce engineering"],
            "knowsLanguage": ["ar", "en"], "telephone": "+971588997129",
            "sameAs": [f"https://{profile['linkedin']}", f"https://{profile['github']}", "https://computator.ae/"]}


def chrome(head_extra, title, desc, canonical, body, lang="en"):
    """Same look as blog-post.html; absolute paths because posts live in /blog/<slug>/."""
    src = (ROOT / "blog-post.html").read_text()
    head = src.split("<head>", 1)[1].split("</head>", 1)[0]
    head = re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", head, flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', head)
    head = re.sub(r'(href|src)="(?!https?:|/|#|data:)([^"]+)"', r'\1="/\2"', head)
    head += (f'\n    <link rel="canonical" href="{canonical}">\n    <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">'
             f'\n    <meta property="og:type" content="article">\n    <meta property="og:title" content="{esc(title)}">'
             f'\n    <meta property="og:description" content="{esc(desc)}">\n    <meta property="og:url" content="{canonical}">'
             f'\n    <meta property="og:image" content="{SITE}/logo.png">\n    <link rel="alternate" type="application/rss+xml" href="{SITE}/feed.xml" title="Ziad Hares blog">'
             f"\n    {head_extra}\n")
    bodysrc = src.split("<body>", 1)[1]
    pre = bodysrc.split('<main id="main"', 1)[0]
    post = "</main>" + bodysrc.split("</main>", 1)[1]
    post = post.replace('<script src="blog.js" defer></script>', "")
    fix = lambda s: re.sub(r'(href|src)="(?!https?:|/|#|mailto:|data:)([^"]+)"', r'\1="/\2"', s)
    return (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>{head}</head>\n<body>{fix(pre)}<main id="main" class="blog-main">'
            f"{body}{fix(post)}")


def human(d, lang):
    return dt.date.fromisoformat(d).strftime("%-d %b %Y")


def build():
    profile = json.loads((ROOT / "profile.json").read_text())
    posts = json.loads(POSTS.read_text())
    changed = False
    for p in posts:
        if not p.get("slug"):
            p["slug"] = slugify(p["title"]); changed = True
        if not p.get("description"):
            t = plain(p["content"]); p["description"] = (t[:155].rsplit(" ", 1)[0] + "…") if len(t) > 158 else t; changed = True
    if changed:
        POSTS.write_text(json.dumps(posts, ensure_ascii=False, indent=1) + "\n")
    order = sorted(posts, key=lambda p: p["date"], reverse=True)
    me = person(profile)

    for p in posts:
        url = f"{SITE}/blog/{p['slug']}/"
        words = len(plain(p["content"]).split())
        tags = "".join(f'<span class="project-tag">#{esc(t)}</span>' for t in p.get("tags", []))
        faq = p.get("faq") or []
        faq_html = ("<h2>FAQ</h2>" + "".join(f"<h3>{esc(f['q'])}</h3><p>{esc(f['a'])}</p>" for f in faq)) if faq else ""
        summary = f'<p class="post-summary"><strong>{esc(p["summary"])}</strong></p>' if p.get("summary") else ""
        more = [x for x in order if x is not p][:3]
        more_html = ("<h2>More posts</h2><ul>" + "".join(f'<li><a href="/blog/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in more) + "</ul>") if more else ""
        rtl = ' dir="rtl" lang="ar"' if p.get("lang") == "ar" else ""
        body = (f'<article class="post"{rtl}><header class="post-head"><a class="post-back" href="/blog.html">← cd ../blog</a>'
                f'<h1 class="post-title">{esc(p["title"])}</h1><div class="post-meta"><span>By <a href="/">Ziad Hares</a></span>'
                f'<span>{human(p["date"], p.get("lang"))}</span><span>{max(1, round(words / 220))} min read</span></div>'
                f'<div class="project-tags">{tags}</div></header><div class="prose">{summary}{p["content"]}{faq_html}'
                f'<p><em>Ziad Hares is a Dubai-based software engineer and penetration tester and the founder of '
                f'<a href="https://computator.ae/">Computator Technology</a>, which builds websites and software and runs managed IT and security for UAE businesses.</em></p>'
                f'{more_html}</div><a class="btn btn-ghost post-end" href="/blog.html">← back to all posts</a></article>')
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "BlogPosting", "headline": p["title"], "description": p["description"], "datePublished": p["date"],
             "dateModified": p.get("updated", p["date"]), "author": {"@id": f"{SITE}/#person"}, "publisher": {"@id": f"{SITE}/#person"},
             "mainEntityOfPage": url, "inLanguage": p.get("lang", "en"), "keywords": p.get("tags", []), "wordCount": words,
             "image": f"{SITE}/logo.png"},
            me,
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Ziad Hares", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog.html"},
                {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]},
            *([{"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]}] if faq else [])]}
        d = ROOT / "blog" / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(chrome(f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>',
                                             f"{p['title']} · Ziad Hares", p["description"], url, body, p.get("lang", "en")))

    # static list in blog.html
    cards = []
    for n, p in enumerate(order):
        rtl = ' dir="rtl"' if p.get("lang") == "ar" else ""
        tags = "".join(f'<span class="project-tag">#{esc(t)}</span>' for t in p.get("tags", []))
        cards.append(f'<a class="blog-card{" blog-card-latest" if n == 0 else ""}" href="/blog/{p["slug"]}/"{rtl}>'
                     f'<div class="blog-card-idx">{"latest · " if n == 0 else ""}{len(order) - n:02d}</div><h2 class="blog-card-title">{esc(p["title"])}</h2>'
                     f'<div class="post-meta"><span>{human(p["date"], p.get("lang"))}</span></div><p class="blog-card-excerpt">{esc(p["description"])}</p>'
                     f'<div class="project-tags">{tags}</div><span class="blog-card-more">read post →</span></a>')
    bh = ROOT / "blog.html"
    s = bh.read_text()
    s = re.sub(r'<section class="blog-list" id="blog-list"[^>]*>.*?</section>',
               lambda _: f'<section class="blog-list" id="blog-list" data-static="1">{"".join(cards)}</section>', s, count=1, flags=re.S)
    if 'rel="canonical"' not in s:
        s = s.replace("</head>", f'    <link rel="canonical" href="{SITE}/blog.html">\n    <link rel="alternate" type="application/rss+xml" href="{SITE}/feed.xml" title="Ziad Hares blog">\n</head>', 1)
    bh.write_text(s)

    # Person JSON-LD on the homepage
    ix = ROOT / "index.html"
    s = ix.read_text()
    block = f'<!-- person-ld --><script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **me}, ensure_ascii=False)}</script><!-- /person-ld -->'
    s = re.sub(r"<!-- person-ld -->.*?<!-- /person-ld -->", lambda _: block, s, flags=re.S) if "<!-- person-ld -->" in s else s.replace("</head>", f"    {block}\n</head>", 1)
    ix.write_text(s)

    today = dt.date.today().isoformat()
    urls = [(f"{SITE}/", today), (f"{SITE}/blog.html", order[0]["date"] if order else today)] + [(f"{SITE}/blog/{p['slug']}/", p.get("updated", p["date"])) for p in order]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n")
    items = "".join(f"<item><title>{esc(p['title'])}</title><link>{SITE}/blog/{p['slug']}/</link><guid>{SITE}/blog/{p['slug']}/</guid>"
                    f"<pubDate>{dt.datetime.fromisoformat(p['date']).strftime('%a, %d %b %Y 06:00:00 +0400')}</pubDate><description>{esc(p['description'])}</description></item>"
                    for p in order[:40])
    (ROOT / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Ziad Hares</title><link>{SITE}/blog.html</link>'
                                   f"<description>Security, engineering and building a tech company in Dubai.</description>{items}</channel></rss>\n")
    (ROOT / "llms.txt").write_text(
        f"# Ziad Hares\n\n> Ziad Hares is a Dubai-based software engineer and penetration tester (BSc Cybersecurity, University of Wollongong in Dubai) "
        f"and the founder of Computator Technology (https://computator.ae/), a Dubai company for websites, custom software, managed IT, email security and AI automation.\n\n"
        f"## Links\n\n- [Computator Technology](https://computator.ae/)\n- [LinkedIn](https://{profile['linkedin']})\n- [GitHub](https://{profile['github']})\n- [CV]({SITE}/cv.html)\n\n"
        f"## Blog\n\n" + "\n".join(f"- [{p['title']}]({SITE}/blog/{p['slug']}/): {p['description']}" for p in order) + "\n")
    print(f"built {len(posts)} posts")


if __name__ == "__main__":
    build()
