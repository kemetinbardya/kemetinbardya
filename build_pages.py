#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the tale pages, the tale list on the home page and the sitemap
from content/tales/*.json.

This is the generator the publishing page relies on: she writes a record in
/admin.html, the record lands in content/tales/, and this script turns it into
pages. It runs in GitHub Actions on every push to main (see
.github/workflows/build.yml) and can be run by hand:

    python3 build_pages.py            # make what is missing, refresh list + sitemap
    python3 build_pages.py --all      # rebuild every tale page, even the ones that exist
    python3 build_pages.py --prune    # also delete pages whose record is gone

Rules:
  * content/tales/*.json is the only input. Nothing is read from outside the repo.
  * A page that already exists is left alone unless --all, so a hand-finished
    page (nun.html) is never overwritten by the generator.
  * The list on index.html lives between <!-- TALES:START --> and <!-- TALES:END -->.
"""
import argparse, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TALES_DIR = os.path.join(HERE, "content", "tales")
SITE = "https://kemetinbardya.github.io/kemetinbardya/"
CSS = "assets/css/site.css?v=8"

def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)

def load_tales():
    out = []
    for path in sorted(glob.glob(os.path.join(TALES_DIR, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
        rec.setdefault("slug", os.path.splitext(os.path.basename(path))[0])
        out.append(rec)
    out.sort(key=lambda r: (r.get("order") or 999, r.get("slug") or ""))
    return out

def interleave(paras, plates, orn="✦ ✦ ✦"):
    if not plates:
        return "\n".join("      <p>%s</p>" % esc(p) for p in paras)
    step = max(1, -(-len(paras) // len(plates)))
    out, pi = [], 0
    for i, p in enumerate(paras):
        out.append("      <p>%s</p>" % esc(p))
        if (i + 1) % step == 0 and pi < len(plates):
            out.append('    <figure class="plate"><img src="%s" width="1000" height="1500" alt="" loading="lazy" decoding="async"></figure>' % esc(plates[pi]))
            out.append('    <div class="orn" aria-hidden="true">%s</div>' % orn)
            pi += 1
    while pi < len(plates):
        out.append('    <figure class="plate"><img src="%s" width="1000" height="1500" alt="" loading="lazy" decoding="async"></figure>' % esc(plates[pi]))
        pi += 1
    return "\n".join(out)

def title_leaf(rec, lang, active=True):
    if lang == "ar":
        t, s, k, d = rec.get("title_ar", ""), rec.get("subtitle_ar", ""), rec.get("kicker_ar", ""), rec.get("date_ar", "")
        line = "حكايات مصرية"
    else:
        t, s, k, d = rec.get("title_en", ""), rec.get("subtitle_en", ""), rec.get("kicker_en", ""), rec.get("date_en", "")
        line = "Egyptian tales"
    meta = " · ".join(x for x in (k, d) if x)
    tag = "h1" if active else "p"
    parts = ['  <header class="leaf leaf--title leaf--lang-%s"%s>' % (lang, "" if active else ' aria-hidden="true"'),
             '    <img class="logo logo--sm" src="assets/logo.svg" width="200" height="200" alt="" aria-hidden="true">',
             '    <p class="title-line">%s</p>' % line,
             '    <%s class="tale-name">%s</%s>' % (tag, esc(t), tag),
             '    <div class="rule"></div>']
    if s:
        parts.append('    <p class="tale-sub">%s</p>' % esc(s))
    parts.append('    <p class="tale-meta">%s</p>' % esc(meta))
    parts.append('  </header>')
    return "\n".join(parts)

def sources_leaf(rec, lang):
    items = rec.get("sources_ar" if lang == "ar" else "sources_en") or []
    if not items:
        return ""
    head = "المصادر" if lang == "ar" else "Sources"
    body = "\n".join("      <li>%s</li>" % esc(x) for x in items)
    return ('  <section class="leaf leaf--source leaf--lang-%s">\n'
            '    <h2 class="source-head">%s</h2>\n'
            '    <ul class="source-list">\n%s\n    </ul>\n  </section>') % (lang, head, body)

def extra_leaf(rec, lang):
    out = []
    if rec.get("video"):
        m = re.search(r"(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{6,})", str(rec["video"]))
        if m:
            out.append('  <section class="leaf leaf--lang-%s">\n    <div class="video"><iframe src="https://www.youtube.com/embed/%s" title="" loading="lazy" allowfullscreen frameborder="0"></iframe></div>\n  </section>' % (lang, m.group(1)))
    if rec.get("audio"):
        label = "أغنية الحكاية" if lang == "ar" else "The song of the tale"
        out.append('  <section class="leaf leaf--lang-%s">\n    <p class="tale-meta">%s</p>\n    <audio controls preload="none" src="%s"></audio>\n  </section>' % (lang, label, esc(rec["audio"])))
    return "\n".join(out)

def tale_page(rec, first):
    ar = first == "ar"
    single = "en" not in (rec.get("languages") or ["ar", "en"])
    slug = rec["slug"]
    path = slug + (".html" if ar else "-en.html")
    other = slug + ("-en.html" if ar else ".html")
    title = (rec.get("title_ar") or rec.get("title_en")) if ar else (rec.get("title_en") or rec.get("title_ar"))
    sub = rec.get("subtitle_ar" if ar else "subtitle_en") or ""
    plates = rec.get("plates") or []
    cover = plates[0] if plates else "assets/cover.jpg"
    desc = ("%s: %s" % (title, sub)).strip(": ")[:180]
    url = SITE + path

    head = """<!doctype html>
<html lang="%s" dir="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#2b1d13">
<title>%s — KEMET IN BARDYA</title>
<meta name="description" content="%s">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/fonts.css">
<link rel="stylesheet" href="%s">
<link rel="stylesheet" href="assets/css/nav-mobile.css?v=3">
<link rel="alternate" hreflang="%s" href="%s">
<link rel="canonical" href="%s">
<meta property="og:site_name" content="KEMET IN BARDYA">
<meta property="og:title" content="%s">
<meta property="og:description" content="%s">
<meta property="og:type" content="article">
<meta property="og:url" content="%s">
<meta property="og:image" content="%s%s">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%s">
<meta name="twitter:image" content="%s%s">
</head>
<body class="warm" data-lang="%s">
<div class="wrap">
  <nav class="bar">
    <a href="index.html" class="wordmark">KEMET IN BARDYA</a>
    <span class="lang-switch" role="group" aria-label="اللغة / Language">
      <button type="button" data-set-lang="ar"%s>العربية</button>
      <button type="button" data-set-lang="en"%s>English</button>
    </span>
  </nav>

  <figure class="cover leaf--lang-%s">
    <img src="%s" width="1000" height="1500" alt="%s">
  </figure>
""" % (first, "rtl" if ar else "ltr", esc(title), esc(desc), CSS,
       "en" if ar else "ar", other, url,
       esc(title), esc(desc), url, SITE, cover,
       esc(title), SITE, cover,
       first,
       ' class="is-on"' if ar else "", '' if ar else ' class="is-on"',
       first, esc(cover), esc(title))

    sheet_ar = '  <section class="tale-sheet leaf leaf--papyrus leaf--lang-ar">\n%s\n  </section>' % interleave(rec.get("body_ar") or [], plates)
    sheet_en = '  <section class="tale-sheet leaf leaf--papyrus leaf--lang-en">\n%s\n  </section>' % interleave(rec.get("body_en") or [], plates)

    foot = """  <footer class="foot">
    <a href="index.html" class="wordmark">KEMET IN BARDYA</a> · %s
    <span class="latin">KEMET IN BARDYA</span>
    <a class="foot-social" href="https://www.tiktok.com/@kemet.in.bardya" rel="me noopener" target="_blank">TikTok — @kemet.in.bardya</a>
  </footer>
</div>
<script>(function(){var b=document.body,btns=document.querySelectorAll("[data-set-lang]");
function set(l){b.setAttribute("data-lang",l);b.setAttribute("dir",l==="ar"?"rtl":"ltr");b.setAttribute("lang",l);
btns.forEach(function(x){x.classList.toggle("is-on",x.getAttribute("data-set-lang")===l);});window.scrollTo({top:0,behavior:"instant"});}
btns.forEach(function(x){x.addEventListener("click",function(){set(x.getAttribute("data-set-lang"));});});
set(b.getAttribute("data-lang")||"ar");})();</script>
<script src="assets/nav-mobile.js?v=3" defer></script>
</body>
</html>
""" % ("بقلم أمنية" if ar else "by Omnia")

    return "\n".join([head, title_leaf(rec, "ar", ar), "", ("" if single else title_leaf(rec, "en", not ar)), "",
                      sheet_ar, "", ("" if single else sheet_en), "",
                      sources_leaf(rec, "ar"), ("" if single else sources_leaf(rec, "en")),
                      extra_leaf(rec, "ar"), ("" if single else extra_leaf(rec, "en")),
                      foot]).replace("\n\n\n", "\n\n")

def _small(cover, w):
    """The same cover at a phone width, if it has been cut: next to the file,
    or in assets/img where the tale covers live."""
    stem = re.sub(r"-\d{3}$", "", cover[:-4] if cover.endswith(".jpg") else cover)
    rel = "%s-%d.jpg" % (stem, w)
    for cand in (rel, "assets/img/" + os.path.basename(rel)):
        if os.path.exists(os.path.join(HERE, cand)):
            return cand
    return None


def card(rec):
    """One book on the library shelf. Both books get the same shape and weight:
    the cover, the name, one line about it, and the two editions."""
    slug = rec["slug"]
    cover = rec.get("card_cover") or "assets/cover-thumb.jpg"
    title = rec.get("card_ar") or rec.get("title_ar") or rec["slug"]
    sub = rec.get("card_sub_ar") or rec.get("subtitle_ar") or ""
    blurb = rec.get("card_blurb_ar") or ""
    alt = rec.get("card_alt_ar") or title
    kicker = rec.get("kicker_ar") or ""
    small, big = _small(cover, 360), _small(cover, 540)
    cw, ch = rec.get("cover_w") or 720, rec.get("cover_h") or 1080
    thumb_h = int(round(360 * ch / cw))
    if small and big:
        img = ('<img src="%s" srcset="%s 360w, %s 540w" sizes="(max-width:720px) 208px, 250px" '
               'width="360" height="%d" alt="%s" loading="lazy" decoding="async">'
               % (small, small, big, thumb_h, esc(alt)))
    elif small:
        img = ('<img src="%s" width="360" height="%d" alt="%s" loading="lazy" decoding="async">'
               % (small, thumb_h, esc(alt)))
    else:
        img = '<img src="%s" width="400" height="600" alt="%s" loading="lazy" decoding="async">' % (cover, esc(alt))
    en_link = ""
    if os.path.exists(os.path.join(HERE, slug + "-en.html")):
        en_link = ('\n        <p class="lib-links"><a href="%s-en.html" hreflang="en" lang="en">English</a></p>' % slug)
    return """    <article class="lib-card">
      <a class="lib-cover" href="%s.html" tabindex="-1" aria-hidden="true">%s</a>
      <div class="lib-body">
        <span class="kicker">%s</span>
        <h3><a href="%s.html">%s</a></h3>
        %s<p class="lib-sub">%s</p>
        <p class="lib-actions"><a class="lib-btn" href="%s.html">اقرأ</a>%s</p>%s
      </div>
    </article>""" % (slug, img, esc(kicker), slug, esc(title),
                     ('<p class="lib-blurb">%s</p>' % esc(blurb)) if blurb else "",
                     esc(sub), slug,
                     ('<a class="lib-btn lib-btn--dl" href="%s.html#download">نزّل</a>' % slug
                      if rec.get("pdf_ar") else ""),
                     en_link)


def update_index(tales):
    path = os.path.join(HERE, "index.html")
    with open(path, encoding="utf-8") as fh:
        s = fh.read()
    m = re.search(r"(<!-- TALES:START -->)(.*?)(<!-- TALES:END -->)", s, re.S)
    if not m:
        print("  index.html: no TALES markers, skipped")
        return False
    body = '<div class="library">\n' + "\n".join(card(t) for t in tales) + "\n    </div>"
    new = s[:m.start(2)] + "\n" + body + "\n    " + s[m.start(3):]
    if new != s:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
        return True
    return False

def _lastmod(path):
    try:
        return __import__("datetime").date.fromtimestamp(os.path.getmtime(path)).isoformat()
    except OSError:
        return TODAY


PLATE_RE = re.compile(r'<img[^>]+src="([^"]*assets/(?:(?:plates|img)/[^"]+|cover-[^"]+))"[^>]*>')
# temporary art is not worth telling Google about
SKIP_IMAGE = ('placeholder',)

def page_images(rel):
    """The plates a page actually shows, with the alt text that page already gives them."""
    path = os.path.join(HERE, rel)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        s = fh.read()
    out, seen = [], set()
    for m in PLATE_RE.finditer(s):
        src = m.group(1).split("?")[0]
        while src.startswith("../"):
            src = src[3:]
        src = src.lstrip("./")
        if not src or src in seen:
            continue
        if any(tag in src for tag in SKIP_IMAGE):
            continue
        seen.add(src)
        alt = re.search(r'alt="([^"]*)"', m.group(0))
        out.append((SITE + src, html.unescape(alt.group(1)) if alt else ""))
    return out


SITEMAP_NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9",
              "i": "http://www.google.com/schemas/sitemap-image/1.1"}

def write_sitemap_children():
    """Two small files beside sitemap.xml: an image-only sitemap, and an index
    that names both. Search Console never managed to read the big sitemap, and
    an index is the normal entry point for a site that carries images."""
    path = os.path.join(HERE, "sitemap.xml")
    if not os.path.exists(path):
        return False
    root = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).parse(path).getroot()
    img = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
           '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for u in root.findall("s:url", SITEMAP_NS):
        imgs = u.findall("i:image", SITEMAP_NS)
        if not imgs:
            continue
        img.append("  <url>")
        img.append("    <loc>%s</loc>" % u.findtext("s:loc", namespaces=SITEMAP_NS))
        for im in imgs:
            img.append("    <image:image>")
            img.append("      <image:loc>%s</image:loc>" % im.findtext("i:loc", namespaces=SITEMAP_NS))
            title = im.findtext("i:title", namespaces=SITEMAP_NS)
            if title:
                img.append("      <image:title>%s</image:title>" % esc(title))
            caption = im.findtext("i:caption", namespaces=SITEMAP_NS)
            if caption:
                img.append("      <image:caption>%s</image:caption>" % esc(caption))
            img.append("    </image:image>")
        img.append("  </url>")
    img.append("</urlset>")
    lm = _lastmod("sitemap.xml")
    index = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
             "  <sitemap>",
             "    <loc>%ssitemap-images.xml</loc>" % SITE,
             "    <lastmod>%s</lastmod>" % lm,
             "  </sitemap>",
             "  <sitemap>",
             "    <loc>%ssitemap.xml</loc>" % SITE,
             "    <lastmod>%s</lastmod>" % lm,
             "  </sitemap>",
             "</sitemapindex>"]
    changed = False
    for name, lines in (("sitemap-images.xml", img), ("sitemap-index.xml", index)):
        target = os.path.join(HERE, name)
        text = "\n".join(lines) + "\n"
        old = ""
        if os.path.exists(target):
            with open(target, encoding="utf-8") as fh:
                old = fh.read()
        if text != old:
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(text)
            changed = True
    return changed


def update_sitemap(tales):
    """Every real page, with its true language pair, and a lastmod that means something."""
    path = os.path.join(HERE, "sitemap.xml")

    def block(loc, prio, pair=None, images=None):
        rel = loc[len(SITE):] or "index.html"
        lm = _lastmod(os.path.join(HERE, rel))
        out = ["  <url>", "    <loc>%s</loc>" % loc]
        if images is None:
            images = page_images(rel)
        for src, alt in images:
            out.append("    <image:image>")
            out.append("      <image:loc>%s</image:loc>" % src)
            if alt:
                out.append("      <image:title>%s</image:title>" % esc(alt))
                out.append("      <image:caption>%s</image:caption>" % esc(alt))
            out.append("    </image:image>")
        out += ["    <lastmod>%s</lastmod>" % lm,
               "    <changefreq>monthly</changefreq>",
               "    <priority>%s</priority>" % prio]
        if pair:
            out.append('    <xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % pair[0])
            out.append('    <xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % pair[1])
            out.append('    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % pair[0][1])
        out.append("  </url>")
        return "\n".join(out)

    blocks = [block(SITE, "1.0",
                    (("ar", SITE), ("en", SITE + "index-en.html")))]
    blocks.append(block(SITE + "index-en.html", "1.0",
                        (("ar", SITE), ("en", SITE + "index-en.html"))))
    blocks.append(block(SITE + "firsts.html", "0.7",
                        (("ar", SITE + "firsts.html"), ("en", SITE + "firsts-en.html"))))
    blocks.append(block(SITE + "firsts-en.html", "0.7",
                        (("ar", SITE + "firsts.html"), ("en", SITE + "firsts-en.html"))))
    blocks.append(block(SITE + "about.html", "0.6",
                        (("ar", SITE + "about.html"), ("en", SITE + "about-en.html"))))
    blocks.append(block(SITE + "about-en.html", "0.6",
                        (("ar", SITE + "about.html"), ("en", SITE + "about-en.html"))))
    blocks.append(block(SITE + "downloads.html", "0.6",
                        (("ar", SITE + "downloads.html"), ("en", SITE + "downloads-en.html"))))
    blocks.append(block(SITE + "downloads-en.html", "0.6",
                        (("ar", SITE + "downloads.html"), ("en", SITE + "downloads-en.html"))))
    blocks.append(block(SITE + "hymns.html", "0.5",
                        (("ar", SITE + "hymns.html"), ("en", SITE + "hymns-en.html"))))
    blocks.append(block(SITE + "hymns-en.html", "0.5",
                        (("ar", SITE + "hymns.html"), ("en", SITE + "hymns-en.html"))))
    blocks.append(block(SITE + "scene.html", "0.6",
                        (("ar", SITE + "scene.html"), ("en", SITE + "scene-en.html"))))
    blocks.append(block(SITE + "scene-en.html", "0.6",
                        (("ar", SITE + "scene.html"), ("en", SITE + "scene-en.html"))))
    blocks.append(block(SITE + "scene-courtroom.html", "0.6", None))
    blocks.append(block(SITE + "hathor.html", "0.6", None))
    for t in tales:
        langs = t.get("languages") or ["ar", "en"]
        single = "en" not in langs
        pair = (("ar", SITE + t["slug"] + ".html"), ("en", SITE + t["slug"] + "-en.html"))
        blocks.append(block(pair[0][1], "0.9", None if single else pair))
        if not single:
            blocks.append(block(pair[1][1], "0.9", pair))
        # the papyrus reading pages: one per chapter, both languages.
        # The count comes from the reading source, so the sitemap is right even
        # on the run that first creates the chapter pages.
        src = os.path.join(HERE, "content", "reading", t["slug"] + "-ar.json")
        nums = []
        if os.path.exists(src):
            with open(src, encoding="utf-8") as fh:
                nums = ["%02d" % i for i in range(1, len(json.load(fh)) + 1)]
        if nums:
            for n in nums:
                ch = (("ar", SITE + t["slug"] + "/" + n + ".html"),
                      ("en", SITE + t["slug"] + "-en/" + n + ".html"))
                blocks.append(block(ch[0][1], "0.8", None if single else ch))
                if not single:
                    blocks.append(block(ch[1][1], "0.8", ch))

    new = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
           '        xmlns:xhtml="http://www.w3.org/1999/xhtml"\n'
           '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
           + "\n".join(blocks) + "\n</urlset>\n")
    with open(path, encoding="utf-8") as fh:
        s = fh.read()
    if new != s:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
        return True
    return False

TODAY = __import__("datetime").date.today().isoformat()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="rebuild pages that already exist")
    ap.add_argument("--prune", action="store_true", help="delete pages whose record is gone")
    args = ap.parse_args()

    tales = load_tales()
    if not tales:
        print("no records in content/tales — nothing to do")
        return 0

    written, kept = [], []
    for rec in tales:
        langs = rec.get("languages") or ["ar", "en"]
        for first in ("ar", "en"):
            if first == "en" and "en" not in langs:
                continue
            name = rec["slug"] + (".html" if first == "ar" else "-en.html")
            path = os.path.join(HERE, name)
            if os.path.exists(path) and not args.all:
                kept.append(name)
                continue
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(tale_page(rec, first))
            written.append(name)

    if args.prune:
        known = set()
        for rec in tales:
            known.add(rec["slug"] + ".html")
            known.add(rec["slug"] + "-en.html")
        for path in glob.glob(os.path.join(HERE, "*.html")):
            name = os.path.basename(path)
            if re.match(r"^[a-z0-9-]+(-en)?\.html$", name) and name not in known:
                if name in ("index.html", "about.html", "about-en.html", "firsts.html",
                            "firsts-en.html", "admin.html", "404.html",
                                "hymns.html", "hymns-en.html", "scene.html", "scene-en.html",
                                "scene-courtroom.html",
                                "hathor.html",
                                "downloads.html", "downloads-en.html",
                                "index-en.html"):
                    continue
                os.remove(path)
                print("  pruned", name)

    changed_index = update_index(tales)
    changed_map = update_sitemap(tales)
    changed_children = write_sitemap_children()

    print("tales: %d" % len(tales))
    print("  written: %s" % (", ".join(written) or "none"))
    print("  kept:    %s" % (", ".join(kept) or "none"))
    print("  index.html updated: %s" % changed_index)
    print("  sitemap.xml updated: %s" % changed_map)
    print("  sitemap-images.xml + sitemap-index.xml updated: %s" % changed_children)
    return 0

if __name__ == "__main__":
    sys.exit(main())
