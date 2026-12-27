# -*- coding: utf-8 -*-
"""One definition of the <head> for every page of the site.

Used by build_reading.py for the tale and chapter pages, and by refresh_static.py
for the hand-written pages, so a page built by the GitHub Action carries exactly
the same metadata as one written by hand.
"""
import hashlib, html, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://kemetinbardya.github.io/kemetinbardya/"
AUTHOR = "Omnia Hassan"
BOOK_AUTHOR = "Merut Nakht"
TIKTOK = "https://www.tiktok.com/@kemet.in.bardya"
SOCIALS = [TIKTOK]
VERIFY = "P0jHH57S64cgmowU4u0wP2FPr7b0w88oAkpFJqj-gDs"


def css_version():
    with open(os.path.join(HERE, "assets", "css", "site.css"), "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()[:10]


CSSV = "assets/css/site.css?v=" + css_version()


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def absu(path):
    return path if path.startswith("http") else SITE + path.lstrip("/")


def ld(obj):
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            + "</script>")


def breadcrumbs(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": absu(u)}
            for i, (n, u) in enumerate(items)
        ],
    }


def book_jsonld(name, alt, canon, other, lang, share, chapters, kicker, author=None,
                image=None, keywords=None, about=None, date_published=None,
                translation_of=None):
    """chapters: list of (label, url) in reading order.
    image is the book's own cover; share stays the social card (thumbnailUrl)."""
    author = author or AUTHOR
    out = {
        "@context": "https://schema.org",
        "@type": "Book",
        "name": name,
        "alternateName": alt,
        "url": canon,
        "image": absu(share),
        "inLanguage": lang,
        "bookFormat": "https://schema.org/EBook",
        "genre": "Mythology",
        "author": {"@type": "Person", "name": author,
                   **({"url": SITE + "about-en.html", "sameAs": SOCIALS} if author == AUTHOR else {})},
        "publisher": {"@type": "Organization", "name": "KEMET IN BARDYA", "url": SITE,
                      "sameAs": SOCIALS},
        "isPartOf": {"@type": "BookSeries", "name": "KEMET IN BARDYA", "url": SITE},
        "description": kicker,
        "hasPart": [
            {"@type": "Chapter", "name": n, "url": absu(u), "position": i + 1}
            for i, (n, u) in enumerate(chapters)
        ],
        "isAccessibleForFree": True,
    }
    if image:
        out["image"] = absu(image)
        if absu(image) != absu(share):
            out["thumbnailUrl"] = absu(share)
    if keywords:
        out["keywords"] = keywords
    if about:
        out["about"] = about
    if date_published:
        out["datePublished"] = date_published
    if translation_of:
        out["workTranslation"] = {"@type": "Book", "url": absu(translation_of),
                                  "inLanguage": "en" if lang == "ar" else "ar"}
    return out


def chapter_jsonld(label, pos, canon, lang, book_name, book_url, share, author=None):
    author = author or AUTHOR
    return {
        "@context": "https://schema.org",
        "@type": "Chapter",
        "name": label,
        "position": pos,
        "url": canon,
        "inLanguage": lang,
        "image": absu(share),
        "isPartOf": {
            "@type": "Book",
            "name": book_name,
            "url": absu(book_url),
            "author": {"@type": "Person", "name": author,
                       **({"sameAs": SOCIALS} if author == AUTHOR else {})},
        },
    }


HEAD_THEME_JS = ('<script>(function(){var t="brown";try{t=localStorage.getItem("kemet-theme")==="paper"?'
                '"paper":"brown"}catch(e){}document.documentElement.setAttribute("data-theme",t);'
                'var m=document.querySelector(\'meta[name="theme-color"]\');'
                'if(m)m.setAttribute("content",t==="paper"?"#DCCFB6":"#2b1d13");})();</script>')

THEME_JS = ('<script>(function(){var s=document.querySelector(".theme-switch");if(!s)return;'
            'function paint(t){document.documentElement.setAttribute("data-theme",t);'
            'var m=document.querySelector(\'meta[name="theme-color"]\');'
            'if(m)m.setAttribute("content",t==="paper"?"#DCCFB6":"#2b1d13");}'
            's.addEventListener("click",function(e){var b=e.target.closest("button[data-set]");'
            'if(!b)return;var t=b.getAttribute("data-set");paint(t);'
            'try{localStorage.setItem("kemet-theme",t)}catch(err){}'
            'var bs=s.querySelectorAll("button");for(var i=0;i<bs.length;i++){'
            'bs[i].setAttribute("aria-pressed",bs[i]===b?"true":"false");}});})();</script>')


def theme_row(lang="ar"):
    """The paper colour switch, labelled in the language of the page."""
    a, b = ("Brown", "Beige") if lang == "en" else ("بني", "بيج")
    lab = "Paper colour" if lang == "en" else "لون الورق"
    return ('<div class="theme-row"><div class="theme-switch" role="group" '
            'aria-label="%s"><button type="button" data-set="brown" '
            'aria-pressed="true">%s</button><button type="button" data-set="paper" '
            'aria-pressed="false">%s</button></div></div>' % (lab, a, b))


def page_head(lang, title, desc, canon, alt_href=None, alt_lang=None,
              og_type="website", up="", share="assets/share/og-site-ar.jpg",
              jsonld=None, prefetch=None, theme="brown", switch=True,
              preload_ar=False, extra_ld=None, xdefault=None, author=None,
              image_alt=None):
    d = "rtl" if lang == "ar" else "ltr"
    ground = "#DCCFB6" if theme == "paper" else "#2b1d13"
    parts = [
        "<!doctype html>",
        f'<html lang="{lang}" dir="{d}"' + ('' if switch else f' data-theme="{theme}"') + ">",
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="color-scheme" content="dark">',
        f'<meta name="theme-color" content="{ground}">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">',
        f'<meta name="google-site-verification" content="{VERIFY}">',
        f'<meta name="author" content="{author or AUTHOR}">',
        f'<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">',
        f'<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">',
    ]
    if preload_ar:
        parts.append(f'<link rel="preload" as="font" type="font/woff2" crossorigin '
                     f'href="{up}assets/fonts/amiri-Amiri-400-normal-0.woff2">')
    parts += [
        f'<link rel="stylesheet" href="{up}assets/fonts.css">',
        f'<link rel="stylesheet" href="{up}{CSSV}">',
        f'<link rel="stylesheet" href="{up}assets/css/nav-mobile.css?v=3">',
        f'<link rel="canonical" href="{canon}">',
    ]
    if alt_href:
        parts.append(f'<link rel="alternate" hreflang="{alt_lang}" href="{absu(alt_href)}">')
    parts.append(f'<link rel="alternate" hreflang="x-default" href="{xdefault or canon}">')
    if prefetch:
        parts.append(f'<link rel="prefetch" href="{prefetch}">')
    og_img = absu(share)
    parts += [
        '<meta property="og:site_name" content="KEMET IN BARDYA">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:url" content="{canon}">',
        f'<meta property="og:image" content="{og_img}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:type" content="image/jpeg">',
        f'<meta property="og:image:alt" content="{esc(image_alt or "KEMET IN BARDYA")}">',
        f'<meta property="og:locale" content="{"ar_EG" if lang == "ar" else "en_US"}">',
        f'<meta property="og:locale:alternate" content="{"en_US" if lang == "ar" else "ar_EG"}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(desc)}">',
        f'<meta name="twitter:image" content="{og_img}">',
        f'<meta name="twitter:image:alt" content="{esc(image_alt or "KEMET IN BARDYA")}">',
    ]
    for obj in (jsonld, extra_ld):
        if obj:
            parts.append(ld(obj))
    if switch:
        parts.append(HEAD_THEME_JS)
    parts += ["</head>"]
    return "\n".join(parts)
