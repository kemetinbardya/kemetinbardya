#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuilds the <head> of the hand-written pages from one definition.

Keeps each page's own <title> and description exactly as written; adds the
share card, structured data, canonical/hreflang, icons and the theme plumbing.
Run after editing head_common.py:  python3 refresh_static.py
"""
import os, re, sys

from head_common import (page_head, breadcrumbs, THEME_JS, theme_row, SITE, AUTHOR, SOCIALS)

HERE = os.path.dirname(os.path.abspath(__file__))

PAGES = {
    "index.html": dict(lang="ar", canon=SITE, alt=None, alt_lang=None,
                       share="assets/share/og-site-ar.jpg", og_type="website",
                       switch=True, theme="brown", kind="site"),
    "about.html": dict(lang="ar", canon=SITE + "about.html", alt="about-en.html", alt_lang="en",
                       share="assets/share/og-site-ar.jpg", og_type="website",
                       switch=False, theme="paper", kind="about"),
    "about-en.html": dict(lang="en", canon=SITE + "about-en.html", alt="about.html", alt_lang="ar",
                          share="assets/share/og-site-en.jpg", og_type="website",
                          switch=False, theme="paper", kind="about"),
    "firsts.html": dict(lang="ar", canon=SITE + "firsts.html", alt="firsts-en.html", alt_lang="en",
                        share="assets/share/og-site-ar.jpg", og_type="website",
                        switch=False, theme="paper", kind="collection"),
    "firsts-en.html": dict(lang="en", canon=SITE + "firsts-en.html", alt="firsts.html", alt_lang="ar",
                           share="assets/share/og-site-en.jpg", og_type="website",
                           switch=False, theme="paper", kind="collection"),
    "downloads.html": dict(lang="ar", canon=SITE + "downloads.html", alt="downloads-en.html", alt_lang="en",
                          share="assets/share/og-site-ar.jpg", og_type="website",
                          switch=False, theme="brown", kind="collection"),
    "downloads-en.html": dict(lang="en", canon=SITE + "downloads-en.html", alt="downloads.html", alt_lang="ar",
                              share="assets/share/og-site-en.jpg", og_type="website",
                              switch=False, theme="brown", kind="collection"),
    "hymns.html": dict(lang="ar", canon=SITE + "hymns.html", alt="hymns-en.html", alt_lang="en",
                       share="assets/share/og-site-ar.jpg", og_type="website",
                       switch=False, theme="brown", kind="collection"),
    "hymns-en.html": dict(lang="en", canon=SITE + "hymns-en.html", alt="hymns.html", alt_lang="ar",
                          share="assets/share/og-site-en.jpg", og_type="website",
                          switch=False, theme="brown", kind="collection"),
    "scene.html": dict(lang="ar", canon=SITE + "scene.html", alt="scene-en.html", alt_lang="en",
                       share="assets/share/og-site-ar.jpg", og_type="website",
                       switch=False, theme="brown", kind="collection"),
    "scene-en.html": dict(lang="en", canon=SITE + "scene-en.html", alt="scene.html", alt_lang="ar",
                          share="assets/share/og-site-en.jpg", og_type="website",
                          switch=False, theme="brown", kind="collection"),
    "scene-courtroom.html": dict(lang="ar", canon=SITE + "scene-courtroom.html", alt=None, alt_lang=None,
                                 share="assets/share/og-site-ar.jpg", og_type="website",
                                 switch=False, theme="brown", kind="collection",
                                 image_alt="مشهد المحاكمة على ورق بردي",
                                 extra_ld=[{"@context": "https://schema.org", "@type": "ImageObject",
                                            "contentUrl": SITE + "assets/img/papyrus-scene-courtroom-ar-2400.webp",
                                            "url": SITE + "assets/img/papyrus-scene-courtroom-ar-2400.webp",
                                            "name": "كارت مشهد المحاكمة",
                                            "caption": "مشهد المحاكمة — نص المشهد على ورق بردي",
                                            "description": "كارت مشهد المحاكمة على ورق بردي: نص المشهد كامل، وسطران مظللان بقلم أصفر، وتحت الصورة ترنيمة إيزيس ونفتيس ومعناها بالعربي.",
                                            "inLanguage": "ar", "width": 2400, "height": 2400,
                                            "encodingFormat": "image/webp"}]),
}


def ld_for(kind, title, lang, canon):
    if kind == "site":
        return [
            {"@context": "https://schema.org", "@type": "WebSite",
             "name": "KEMET IN BARDYA", "url": SITE,
             "inLanguage": ["ar", "en"],
             "author": {"@type": "Person", "name": AUTHOR, "url": SITE + "about-en.html",
                        "sameAs": SOCIALS},
             "publisher": {"@type": "Organization", "name": "KEMET IN BARDYA", "url": SITE,
                           "sameAs": SOCIALS}},
            {"@context": "https://schema.org", "@type": "BookSeries",
             "name": "KEMET IN BARDYA", "url": SITE,
             "inLanguage": ["ar", "en"],
             "author": {"@type": "Person", "name": AUTHOR},
             "hasPart": [
                 {"@type": "Book", "name": "نون في الماء", "alternateName": "Nun in the Water",
                  "bookFormat": "https://schema.org/EBook", "inLanguage": "ar",
                  "author": {"@type": "Person", "name": "Merut Nakht"},
                  "url": SITE + "nun.html", "image": SITE + "assets/share/og-nun-ar.jpg"},
                 {"@type": "Book", "name": "Nun in the Water", "alternateName": "نون في الماء",
                  "bookFormat": "https://schema.org/EBook", "inLanguage": "en",
                  "author": {"@type": "Person", "name": "Merut Nakht"},
                  "url": SITE + "nun-en.html", "image": SITE + "assets/share/og-nun-en.jpg"},
                 {"@type": "Book", "name": "أتوم الذي خلق نفسه", "alternateName": "Atum, Who Created Himself",
                  "bookFormat": "https://schema.org/EBook", "inLanguage": "ar",
                  "author": {"@type": "Person", "name": "Merut Nakht"},
                  "url": SITE + "atum.html", "image": SITE + "assets/share/og-atum-ar.jpg"},
                 {"@type": "Book", "name": "Atum, Who Created Himself", "alternateName": "أتوم الذي خلق نفسه",
                  "bookFormat": "https://schema.org/EBook", "inLanguage": "en",
                  "author": {"@type": "Person", "name": "Merut Nakht"},
                  "url": SITE + "atum-en.html", "image": SITE + "assets/share/og-atum-en.jpg"}]},
        ]
    if kind == "about":
        return [{"@context": "https://schema.org", "@type": "AboutPage", "name": title,
                 "url": canon, "inLanguage": lang,
                 "isPartOf": {"@type": "WebSite", "name": "KEMET IN BARDYA", "url": SITE},
                 "about": {"@type": "Person", "name": AUTHOR, "url": SITE + "about-en.html",
                           "sameAs": SOCIALS}}]
    return [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
             "url": canon, "inLanguage": lang,
             "isPartOf": {"@type": "WebSite", "name": "KEMET IN BARDYA", "url": SITE},
             "publisher": {"@type": "Organization", "name": "KEMET IN BARDYA", "url": SITE,
                           "sameAs": SOCIALS}}]


def rebuild(name, cfg):
    path = os.path.join(HERE, name)
    s = open(path, encoding="utf-8").read()
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    d = re.search(r'<meta name="description" content="(.*?)">', s, re.S)
    if not m or not d:
        print("  %-16s no title/description, skipped" % name)
        return False
    title, desc = m.group(1), d.group(1)
    head = page_head(cfg["lang"], title, desc, cfg["canon"], alt_href=cfg["alt"],
                     alt_lang=cfg["alt_lang"], og_type=cfg["og_type"], up="",
                     share=cfg["share"], jsonld=ld_for(cfg["kind"], title, cfg["lang"], cfg["canon"]),
                     theme=cfg["theme"], switch=cfg["switch"], preload_ar=(cfg["lang"] == "ar"),
                     extra_ld=cfg.get("extra_ld"), image_alt=cfg.get("image_alt"))
    end = s.index("</head>") + len("</head>")
    new = head + s[end:]
    # the switch: present exactly when the page has one
    has_row = 'class="theme-row"' in new
    if cfg["switch"] and not has_row:
        new = new.replace('<div class="wrap">', '<div class="wrap">\n' + theme_row(cfg["lang"]), 1)
    if not cfg["switch"] and has_row:
        new = re.sub(r'<div class="theme-row">.*?</div></div>\s*', "", new, count=1, flags=re.S)
    has_js = '.theme-switch");if(!s)return;function paint' in new
    if cfg["switch"] and not has_js:
        new = new.replace("</body>", THEME_JS + "\n</body>", 1)
    if not cfg["switch"] and has_js:
        new = re.sub(r'<script>\(function\(\)\{var s=document\.querySelector\("\.theme-switch"\).*?</script>\n?', "", new, count=1, flags=re.S)
    if new != s:
        open(path, "w", encoding="utf-8").write(new)
        return True
    return False


def main():
    changed = []
    for name, cfg in PAGES.items():
        if rebuild(name, cfg):
            changed.append(name)
    # the editor page is hers alone: keep it out of search
    p = os.path.join(HERE, "admin.html")
    if os.path.exists(p):
        s = open(p, encoding="utf-8").read()
        if 'name="robots"' not in s:
            s = s.replace("<head>", '<head>\n<meta name="robots" content="noindex,nofollow">', 1)
            open(p, "w", encoding="utf-8").write(s)
            changed.append("admin.html (noindex)")
    print("updated:", ", ".join(changed) or "nothing")


if __name__ == "__main__":
    main()
