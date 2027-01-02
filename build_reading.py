#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the papyrus reading pages: one sheet per chapter.

Input   content/tales/<slug>.json      book record (titles, cover, sources)
        content/reading/<slug>-ar.json chapters, Arabic
        content/reading/<slug>-en.json chapters, English

A chapter is either a plain list of paragraphs (the old shape) or an object:

        {"title": "الماء", "paragraphs": [...], "verse": false}

Output  <slug>.html                    the book's opening page (cover, blurb,
                                       contents, front plate, sources)
        <slug>/NN.html                 one papyrus sheet per chapter
        <slug>-en.html, <slug>-en/NN.html

Run:    python3 build_reading.py [slug ...]     (default: nun)
"""
import json, os, sys, html

from head_common import (page_head, book_jsonld, chapter_jsonld, breadcrumbs,
                         THEME_JS, theme_row, SITE, esc as hesc, CSSV,
                         BOOK_AUTHOR)

HERE = os.path.dirname(os.path.abspath(__file__))

ORD_AR = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن",
          "التاسع", "العاشر", "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر",
          "الخامس عشر", "السادس عشر", "السابع عشر", "الثامن عشر", "التاسع عشر", "العشرون",
          "الحادي والعشرون", "الثاني والعشرون", "الثالث والعشرون", "الرابع والعشرون",
          "الخامس والعشرون", "السادس والعشرون", "السابع والعشرون", "الثامن والعشرون",
          "التاسع والعشرون", "الثلاثون",
          "الحادي والثلاثون", "الثاني والثلاثون", "الثالث والثلاثون", "الرابع والثلاثون",
          "الخامس والثلاثون", "السادس والثلاثون", "السابع والثلاثون", "الثامن والثلاثون",
          "التاسع والثلاثون", "الأربعون"]
ORD_EN = ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
          "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen",
          "Eighteen", "Nineteen", "Twenty", "Twenty-one", "Twenty-two", "Twenty-three",
          "Twenty-four", "Twenty-five", "Twenty-six", "Twenty-seven", "Twenty-eight",
          "Twenty-nine", "Thirty", "Thirty-one", "Thirty-two", "Thirty-three", "Thirty-four",
        "Thirty-five", "Thirty-six", "Thirty-seven", "Thirty-eight", "Thirty-nine", "Forty"]
AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def arnum(n):
    return "".join(AR_DIGITS[int(c)] for c in str(n))


def first_sentence(text, cap=118):
    s = (text or "").strip()
    head = s.split(". ")[0]
    cand = head + "." if head != s else s
    if len(cand) <= cap:
        return cand
    return s[:cap].rsplit(" ", 1)[0] + "…"


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _chapter(v):
    """One chapter, whichever shape the content file uses.

    A chapter is a plain list of paragraphs, an object with paragraphs, or an
    object with blocks: a block is {"t": "p", "x": text}, a section head
    {"t": "h", "x": title}, or the chapter's glossary {"t": "g", "x": [lines]}.
    "items" is what the page walks, so a plate can be pinned to any block."""
    if isinstance(v, list):
        return {"title": None, "items": [("p", p) for p in v],
                "paragraphs": list(v), "verse": False}
    raw = v.get("blocks")
    if raw:
        items = []
        for it in raw:
            if isinstance(it, str):
                items.append(("p", it))
                continue
            t = it.get("t") or "p"
            x = it.get("x")
            if t == "g":
                lines = [s for s in (x or []) if s]
                if lines:
                    items.append(("g", lines))
            elif t == "h":
                if x:
                    items.append(("h", x))
            else:
                items.append(("p", x or ""))
    else:
        items = [("p", p) for p in (v.get("paragraphs") or [])]
    glossary = [s for s in (v.get("glossary") or []) if s]
    if glossary:
        items.append(("g", glossary))
    return {"title": v.get("title") or None,
            "items": items,
            "paragraphs": [x for t, x in items if t == "p"],
            "verse": bool(v.get("verse")),
            "hymn": v.get("hymn") or None}


def load(slug):
    rec = json.load(open(os.path.join(HERE, "content", "tales", slug + ".json"), encoding="utf-8"))
    ar = json.load(open(os.path.join(HERE, "content", "reading", slug + "-ar.json"), encoding="utf-8"))
    en_path = os.path.join(HERE, "content", "reading", slug + "-en.json")
    en = json.load(open(en_path, encoding="utf-8")) if os.path.exists(en_path) else None
    akeys = sorted(ar, key=int)
    if en is None:      # a book published in Arabic only
        return rec, [_chapter(ar[k]) for k in akeys], None
    ekeys = sorted(en, key=int)
    assert len(akeys) == len(ekeys), "chapter counts differ"
    return rec, [_chapter(ar[k]) for k in akeys], [_chapter(en[k]) for k in ekeys]


def head(lang, title, desc, canon, alt_href, og_type="article", up="",
         share="assets/share/og-site-ar.jpg", jsonld=None, extra_ld=None,
         prefetch=None, theme="brown", switch=True, xdefault=None, author=None,
         image_alt=None):
    return page_head(lang, title, desc, canon, alt_href=alt_href,
                     alt_lang=("en" if lang == "ar" else "ar"), og_type=og_type, up=up,
                     share=share, jsonld=jsonld, extra_ld=extra_ld, prefetch=prefetch,
                     theme=theme, switch=switch, preload_ar=(lang == "ar"), xdefault=xdefault,
                     author=author or BOOK_AUTHOR, image_alt=image_alt)


def remember_js(slug, lang, n):
    """Remembers where the reader stopped, so the book page can offer to resume."""
    return ('<script>(function(){try{localStorage.setItem("kemet-last-%s-%s",'
            'JSON.stringify({n:%d}));}catch(e){}})();</script>' % (slug, lang, n))


def _blended(src):
    """The plate as it sits on the paper: the blended sheet if it was made,
    otherwise the plate itself. A book whose plates have no sheet still works."""
    sheet = src.rsplit(".", 1)[0] + "-sheet.webp"
    return sheet if os.path.exists(os.path.join(HERE, sheet)) else src


def _asset_v(path):
    """Short content hash for cache-busting generated image URLs."""
    import hashlib
    try:
        with open(path, "rb") as fh:
            return hashlib.md5(fh.read(65536)).hexdigest()[:8]
    except Exception:
        return "1"


def sheet_open(cls="sheet", style=""):
    attr = f' style="{style}"' if style else ""
    return (f'<div class="{cls}"{attr}>'
            '<i class="tear tear-t" aria-hidden="true"></i>'
            '<i class="tear tear-b" aria-hidden="true"></i>'
            '<i class="tear tear-l" aria-hidden="true"></i>'
            '<i class="tear tear-r" aria-hidden="true"></i>')


def progress_bar(n, total, lang):
    pct = round(100 * n / total)
    lab = "موضعك في الكتاب" if lang == "ar" else "Your place in the book"
    return ('<div class="progress" role="progressbar" aria-label="%s" aria-valuemin="1" '
            'aria-valuemax="%d" aria-valuenow="%d"><span style="width:%d%%"></span></div>'
            % (lab, total, n, pct))


def chapter_page(slug, rec, chapters, lang, n, total, other_href):
    up = "../"
    ch = chapters[n - 1]
    paras = ch["paragraphs"]
    also = rec.get("also_known_en" if lang == "en" else "also_known_ar") or ""
    word_ar = rec.get("chapter_word_ar", "الفصل")
    word_en = rec.get("chapter_word_en", "Chapter")
    if lang == "ar":
        label = word_ar + " " + ORD_AR[n - 1]
        title = f"{label} — {rec['title_ar']}" + (f" — {also}" if also else "") + " — KEMET IN BARDYA"
        desc = f"{label} من {rec['title_ar']}" + (f" — {also}" if also else "") + f": {first_sentence(paras[0])}"
        bar_back = rec["title_ar"]
        prev_lbl, next_lbl, back_lbl = "السابق", "التالي", "الفهرس"
        alt_lbl = "English"
        count = f"{arnum(n)} / {arnum(total)}"
    else:
        label = word_en + " " + ORD_EN[n - 1]
        title = f"{label} — {rec['title_en']}" + (f" — {also}" if also else "") + " — KEMET IN BARDYA"
        desc = f"{label} of {rec['title_en']}" + (f" — {also}" if also else "") + f": {first_sentence(paras[0])}"
        bar_back = rec["title_en"]
        prev_lbl, next_lbl, back_lbl = "Previous", "Next", "Contents"
        alt_lbl = "Arabic"
        count = f"{n} / {total}"

    ch_name = ch["title"] or ""
    if ch_name:
        if lang == "ar":
            title = f"{label} · {ch_name} — {rec['title_ar']}" + (f" — {also}" if also else "") + " — KEMET IN BARDYA"
            desc = f"{label} · {ch_name} من {rec['title_ar']}" + (f" — {also}" if also else "") + f": {first_sentence(paras[0])}"
        else:
            title = f"{label} · {ch_name} — {rec['title_en']}" + (f" — {also}" if also else "") + " — KEMET IN BARDYA"
            desc = f"{label} · {ch_name} of {rec['title_en']}" + (f" — {also}" if also else "") + f": {first_sentence(paras[0])}"

    canon = f"{SITE}{slug}{'-en' if lang == 'en' else ''}/{n:02d}.html"
    other_abs = f"{SITE}{slug}-en/{n:02d}.html" if lang == "ar" else f"{SITE}{slug}/{n:02d}.html"
    share = rec.get("share_" + lang) or f"assets/share/og-{slug}-{lang}.jpg"
    book_name = rec["title_en"] if lang == "en" else rec["title_ar"]
    book_url = f"{slug}-en.html" if lang == "en" else f"{slug}.html"
    chapter_label = label + (" · " + ch_name if ch_name else "")
    lang_link = (('<a data-lang-link class="lang-switch-link" href="%s" hreflang="%s">%s</a>'
                  % (other_href, 'en' if lang == 'ar' else 'ar', alt_lbl))
                 if other_href else '')
    out = [head(lang, title, desc, canon, (other_abs if other_href else None), up=up, share=share,
                jsonld=chapter_jsonld(chapter_label, n, canon, lang, book_name, book_url, share,
                                      author=BOOK_AUTHOR),
                extra_ld=breadcrumbs([("KEMET IN BARDYA", SITE),
                                      (book_name, book_url),
                                      (chapter_label, canon)]),
                prefetch=(f"{n+1:02d}.html" if n < total else None),
                xdefault=(canon if lang == "ar" else f"{SITE}{slug}/{n:02d}.html"))]
    out.append(f'<body class="warm read" data-lang="{lang}" data-book="{slug}">')
    out.append('<div class="wrap">')
    out.append(theme_row(lang))
    out.append(f'''  <nav class="bar">
    <a class="wordmark" href="{up}index.html">KEMET IN BARDYA</a>
    <a href="{up}{slug}{'-en' if lang == 'en' else ''}.html">{esc(bar_back)}</a>
    <a href="{up}{'hymns-en.html' if lang == 'en' else 'hymns.html'}">{'Hymns' if lang == 'en' else 'الترانيم'}</a>
    <a href="{up}{'downloads-en.html' if lang == 'en' else 'downloads.html'}">{'Downloads' if lang == 'en' else 'تحميل'}</a>
    {lang_link}
  </nav>''')
    out.append('  <main class="reading">')
    out.append(sheet_open())
    head_inner = esc(label)
    if ch_name:
        head_inner += '<span class="ch-rule" aria-hidden="true"></span>'
        head_inner += f'<span class="ch-title">{esc(ch_name)}</span>'
    out.append(f'    <h1 class="chapter-title">{head_inner}<span class="chapter-count">{count}</span></h1>')
    out.append(progress_bar(n, total, lang))
    raw_plates = (rec.get("chapter_plates") or {}).get(str(n))
    if isinstance(raw_plates, str):
        raw_plates = [raw_plates]
    raw_plates = raw_plates or []
    raw_alts = (rec.get("chapter_plate_alts") or {}).get(str(n))
    if isinstance(raw_alts, dict):
        raw_alts = [raw_alts]
    raw_alts = raw_alts or []
    plates = []
    items = ch.get("items") or [("p", p) for p in paras]
    last = max(0, len(items) - 1)
    for k, item in enumerate(raw_plates):
        pw, ph = 1000, 1500
        if isinstance(item, str):
            src, after = item, last
        else:
            src = item.get("src") or ""
            after = item.get("after")
            after = last if after is None else max(0, min(int(after), last))
            pw = int(item.get("w") or pw)
            ph = int(item.get("h") or ph)
        pp = item.get("paper") if not isinstance(item, str) else None
        a = raw_alts[k] if k < len(raw_alts) else {}
        a = (a.get("en") if lang == "en" else a.get("ar")) or (
            "Plate for this chapter" if lang == "en" else "لوحة الفصل")
        plates.append((after, src, a, pw, ph, pp))
    verse = ch.get("verse")
    pcls = ' class="v"' if verse else ''
    for i, (kind, x) in enumerate(items):
        if kind == "h":
            out.append('    <h2 class="sec-h">%s</h2>' % esc(x))
        elif kind == "g":
            out.append('    <div class="gloss">')
            out.append('      <p class="gloss-h">%s</p>' % ("Glossary" if lang == "en" else "شرح"))
            for line in x:
                out.append('      <p>%s</p>' % esc(line))
            out.append('    </div>')
        else:
            out.append('    <p%s>%s</p>' % (pcls, esc(x)))
        for after, src, alt, pw, ph, pp in plates:
            if after == i and src:
                blended = _blended(src)
                style = ' style="--pp:%s"' % esc(pp) if pp else ""
                out.append('    <figure class="plate"%s><img src="../%s?v=%s" width="%d" height="%d" alt="%s" loading="lazy" decoding="async"></figure>'
                           % (style, esc(blended), _asset_v(blended), pw, ph, esc(alt)))
    hymn = ch.get("hymn") or ((rec.get("chapter_hymns") or {}).get(str(n)) or {}).get(lang) or {}
    if hymn.get("href"):
        out.append('    <p class="hymn-dl"><a href="%s">%s</a></p>'
                   % (esc(hymn["href"]), esc(hymn.get("label") or hymn["href"])))
    out.append("  </div>")
    if n == total:
        out.extend(endnote(rec, lang))
    out.append('  <nav class="pager" aria-label="' + ("تنقّل بين الفصول" if lang == "ar" else "Chapter navigation") + '">')
    if n > 1:
        out.append(f'    <a class="pager-prev" href="{n-1:02d}.html">{prev_lbl}{"" if lang == "ar" else " ←"}</a>')
    else:
        out.append('    <span></span>')
    out.append(f'    <a class="pager-list" href="../{slug}{"-en" if lang == "en" else ""}.html">{back_lbl}</a>')
    if n < total:
        out.append(f'    <a class="pager-next" href="{n+1:02d}.html">{"" if lang == "ar" else "→ "}{next_lbl}</a>')
    else:
        out.append('    <span></span>')
    out.append("  </nav>")
    if n == total:
        out.append(share_block(lang, canon))
    out.append("  </main>")
    out.append(footer(lang, up))
    out.append("</div>")
    out.append(THEME_JS)
    out.append(remember_js(slug, lang, n))
    out.append(f'<script src="{up}assets/nav-mobile.js?v=3" defer></script>')
    out.append("</body>\n</html>")
    return "\n".join(out)


def endnote(rec, lang):
    """The book's last page, in small text: what is the author's imagination
    and what the sources are. The note itself lives in the tale record, and a
    book gets the page only once that note is written."""
    notes = rec.get("imagination_en" if lang == "en" else "imagination_ar") or []
    if isinstance(notes, str):
        notes = [notes]
    items = rec.get("sources_en" if lang == "en" else "sources_ar") or []
    if not notes:
        return []
    small = "font-size:clamp(13px,3.5vw,14.5px);line-height:1.95"
    head = "font-size:clamp(13.5px,3.6vw,15px);letter-spacing:.04em"
    out = [sheet_open("sheet endnote")]
    if notes:
        label = "The Author's Imagination" if lang == "en" else "خيال المؤلفة"
        out.append(f'    <h2 class="sheet-head" style="{head}">{esc(label)}</h2>')
        for p in notes:
            out.append(f'    <p style="{small}">{esc(p)}</p>')
    if items:
        label = rec.get("source_head_en" if lang == "en" else "source_head_ar") or ("Sources" if lang == "en" else "المصادر")
        out.append(f'    <h2 class="source-head" style="{head};margin-top:1.4em">{esc(label)}</h2>')
        out.append('    <ul class="source-list" style="text-align:start">')
        for it in items:
            out.append(f'      <li style="{small}">{esc(it)}</li>')
        out.append("    </ul>")
    out.append("  </div>")
    return out


def share_block(lang, canon):
    """At the end of the book: one quiet line that lets a reader pass it on."""
    label = "ابعتها لحد يحب الحكايات" if lang == "ar" else "Send this to someone who loves a tale"
    js = ('<script>(function(){var a=document.querySelector(".share a");if(!a)return;'
          'a.addEventListener("click",function(e){var u="%s";'
          'if(navigator.share){e.preventDefault();'
          'navigator.share({title:document.title,url:u}).catch(function(){});return;}'
          'if(!/Android|iPhone|iPad/i.test(navigator.userAgent))return;'
          'e.preventDefault();'
          'window.location.href="https://wa.me/?text="+encodeURIComponent(document.title+" "+u);'
          '});})();</script>' % canon)
    return ('  <p class="share"><a href="%s" rel="bookmark">%s</a></p>\n  %s' % (canon, label, js))


def footer(lang, up="", rec=None):
    """The book is signed by its author, not by the site's keeper."""
    who = "كتب بواسطة مروت نخت" if lang == "ar" else "Written by Merut Nakht"
    return f'''  <footer class="foot">
    <a href="{up}index.html" class="wordmark">KEMET IN BARDYA</a> · {who}
    <a class="foot-social" href="https://www.tiktok.com/@kemet.in.bardya" rel="me noopener" target="_blank">TikTok — @kemet.in.bardya</a>
  </footer>'''


def signature(lang):
    """The signature on the two books: the name, then the line."""
    if lang == "ar":
        name, line = "كتب بواسطة مروت نخت", "Come in. The tales here are older than memory."
    else:
        name, line = "Written by Merut Nakht", "Come in. The tales here are older than memory."
    attr = ' lang="en" dir="ltr"' if line.startswith("Come in") else ""
    return (f'    <p class="signature"><span class="sig-name">{esc(name)}</span>'
            f'<span class="sig-line"{attr}>{esc(line)}</span></p>')


def cover_figure(rec, lang):
    base = rec.get("cover_en_img" if lang == "en" else "cover_ar_img") or "cover-ar"
    title = rec.get("title_en" if lang == "en" else "title_ar")
    also = rec.get("also_known_en" if lang == "en" else "also_known_ar") or ""
    sub = rec.get("subtitle_en" if lang == "en" else "subtitle_ar") or ""
    tail = also or sub
    if lang == "en":
        alt = (title + " — " + tail + " (cover)") if tail else title
    else:
        alt = ("غلاف " + title + " — " + tail) if tail else ("غلاف " + title)
    w, h = rec.get("cover_w", 720), rec.get("cover_h", 1080)
    return f'''  <figure class="cover"><picture>
    <source type="image/webp" srcset="assets/img/{base}-360.webp 360w, assets/img/{base}-540.webp 540w, assets/img/{base}-720.webp 720w" sizes="(max-width:760px) 94vw, 660px">
    <img src="assets/img/{base}-720.jpg" srcset="assets/img/{base}-360.jpg 360w, assets/img/{base}-540.jpg 540w, assets/img/{base}-720.jpg 720w" sizes="(max-width:760px) 94vw, 660px" width="{w}" height="{h}" alt="{esc(alt)}" fetchpriority="high" decoding="async">
  </picture></figure>'''


def about_tale(lang):
    """The closing note the reader sees after the sources: it is a retelling,
    and the paintings are new drawings, not antiquities."""
    if lang == "en":
        return ['    <h2 class="sheet-head" id="about-the-tale">About the Tale</h2>',
                '    <p>The tale is built on the ancient Egyptian myth and on the texts of it that reached us, and we changed no event in it. We were careful with names, titles and rituals, and we kept to what the sources say. What the sources did not say — a line of dialogue, a detail, a gap, a scene from the author\'s imagination — we wrote with care, without distorting the myth, and we credit it to the author, not to the sources.</p>',
                '    <p>The paintings on these pages are not antiquities, and not copies of antiquities. They are new drawings made for the tales, inspired by the dress and colours of the Egyptian wall paintings, and not copied from any single piece.</p>',
                '    <p>The sources are named at the end of the book.</p>']
    return ['    <h2 class="sheet-head" id="hekaya">عن الحكاية</h2>',
            '    <p>الحكاية مبنية على الأسطورة المصرية القديمة وعلى نصوصها التي وصلتنا، ولم نغيّر فيها حدثًا. تحرّينا الدقة في الأسماء والألقاب والطقوس، والتزمنا بما تقوله المصادر. وما لم تقله المصادر — حوارٌ أو تفصيلٌ أو فراغٍ أو مشهدٍ من خيال الكاتبة — كتبناه بروية، بلا تحريف للأسطورة، ونسبناه إلى الكاتب لا إلى النصوص.</p>',
            '    <p>اللوحات في هذه الصفحات ليست آثارًا، ولا نسخًا لآثار. هي رسوم جديدة صُنعت للحكايات، مستوحاة من اللبس والألوان في الجداريات المصرية، وليست منقولة عن قطعة بعينها.</p>',
            '    <p>المصادر مذكورة في آخر الكتاب.</p>']


def opening_page(slug, rec, chapters_ar, chapters_en, lang):
    """The book's own page: cover, title, blurb, contents, front plate, sources."""
    up = ""
    en = lang == "en"
    slugpage = slug + ("-en" if en else "")
    n = len(chapters_ar)
    word_ar = rec.get("chapter_word_ar", "الفصل")
    word_en = rec.get("chapter_word_en", "Chapter")
    word = word_en if en else word_ar
    title = rec["title_en"] if en else rec["title_ar"]
    sub = rec.get("subtitle_en" if en else "subtitle_ar") or ""
    kicker = rec.get("kicker_en" if en else "kicker_ar") or ""
    also = rec.get("also_known_en" if en else "also_known_ar") or ""
    also_other = rec.get("also_known_ar" if en else "also_known_en") or ""
    seo_title = rec.get("seo_title_en" if en else "seo_title_ar")
    if seo_title:
        page_title = f"{seo_title} | KEMET IN BARDYA"
    elif also:
        page_title = f"{title} — {also} | KEMET IN BARDYA"
    else:
        page_title = f"{title} — {sub} | KEMET IN BARDYA"
    if en:
        desc = rec.get("summary_en") or f"{title}: {sub}"
    else:
        desc = rec.get("summary_ar") or f"{title}: {sub}"
    cover = "assets/img/%s-720.jpg" % (rec.get("cover_en_img" if en else "cover_ar_img") or "cover-ar")
    keywords = [k for k in (title, also, also_other, sub,
                            "Ancient Egypt" if en else "مصر القديمة",
                            "mythology" if en else "أساطير") if k]
    about = None
    about_name = rec.get("about_en" if en else "about_ar") or ""
    if about_name:
        about = [{"@type": "Thing", "name": about_name,
                  "alternateName": rec.get("about_ar" if en else "about_en") or ""}]
        same = rec.get("about_same_as")
        if same:
            about[0]["sameAs"] = same
    canon = f"{SITE}{slugpage}.html"
    single = not chapters_en
    alt = None if single else f"{slugpage.replace('-en', '')}{'' if en else '-en'}.html"
    alt_url = SITE + alt if alt else None
    share = rec.get("share_" + lang) or f"assets/share/og-{slug}-{lang}.jpg"
    chaps = []
    for i in range(1, n + 1):
        nm = (chapters_en if en else chapters_ar)[i - 1]["title"]
        lab = (word_en + " " + ORD_EN[i - 1]) if en else (word_ar + " " + ORD_AR[i - 1])
        chaps.append(((lab + " · " + nm) if nm else lab, f"{slugpage}/{i:02d}.html"))
    out = [head(lang, page_title, desc, canon, alt_url, og_type="book", share=share,
                xdefault=(canon if not en else SITE + slug + ".html"),
                image_alt=(title + " — " + also) if also else title,
                jsonld=book_jsonld(title, rec["title_ar"] if en else rec["title_en"],
                                   canon, alt_url or canon, lang, share, chaps, desc,
                                   author=BOOK_AUTHOR, image=cover, keywords=keywords,
                                   about=about, date_published=rec.get("date_published"),
                                   translation_of=(None if single else
                                                   (SITE + slug + "-en.html" if not en
                                                    else SITE + slug + ".html"))))]
    out.append(f'<body class="warm read" data-lang="{lang}" data-book="{slug}">')
    out.append('<div class="wrap">')
    out.append(theme_row(lang))
    lang_link = '' if single else ('<a data-lang-link class="lang-switch-link" href="%s" hreflang="%s">%s</a>'
                                   % (alt, 'en' if not en else 'ar', 'English' if not en else 'Arabic'))
    out.append(f'''  <nav class="bar">
    <a class="wordmark" href="index.html">KEMET IN BARDYA</a>
    <a href="{'firsts-en.html' if en else 'firsts.html'}">{'The First Time in History' if en else 'أوائل مصر'}</a>
    <a href="{'hymns-en.html' if en else 'hymns.html'}">{'Hymns' if en else 'الترانيم'}</a>
    <a href="{'downloads-en.html' if en else 'downloads.html'}">{'Downloads' if en else 'تحميل'}</a>
    {lang_link}
  </nav>''')
    out.append(cover_figure(rec, lang))
    # title leaf, signed
    out.append(sheet_open())
    out.append('    <img class="logo logo--sm" src="assets/logo.svg" width="200" height="200" alt="" aria-hidden="true">')
    out.append(f'    <p class="title-line">{"Egyptian tales" if en else "حكايات مصرية"}</p>')
    out.append(f'    <h1 class="tale-name">{esc(title)}</h1>')
    if sub:
        out.append(f'    <p class="tale-sub">{esc(sub)}</p>')
    meta = " · ".join(x for x in (kicker, rec.get("date_en" if en else "date_ar")) if x)
    out.append(f'    <p class="tale-meta">{esc(meta)}</p>')
    out.append(signature(lang))
    out.append("  </div>")
    # blurb
    out.append(sheet_open())
    if en:
        short_en = rec.get("card_blurb_en") or ""
        if short_en:
            out.append(f'    <p class="blurb-open">{esc(short_en)}</p>')
    out.append(f'    <p class="blurb">{esc(rec.get("blurb_en" if en else "blurb_ar") or rec.get("summary_en" if en else "summary_ar") or "")}</p>')
    note_html = rec.get("pair_note_html_en" if en else "pair_note_html_ar")
    if note_html:
        out.append(f'    <p class="pair-note">{note_html}</p>')
    elif rec.get("pair_note_en" if en else "pair_note_ar"):
        out.append(f'    <p class="pair-note">{esc(rec["pair_note_en" if en else "pair_note_ar"])}</p>')
    out.append("  </div>")
    # the plate that belongs to the cover
    front = rec.get("front_plate")
    if front:
        blended = _blended(front)
        out.append('  <figure class="cover cover--plate"><img src="%s" width="1000" height="1500" alt="%s" loading="lazy" decoding="async"></figure>'
                   % (esc(blended), esc(rec.get("front_plate_alt_en" if en else "front_plate_alt_ar") or "")))
    # contents
    out.append(sheet_open())
    out.append(f'    <h2 class="sheet-head">{"Contents" if en else "الفهرس"}</h2>')
    resume_prefix = "Continue from " if en else "أكمل من "
    out.append(f'    <p class="resume" hidden><a class="resume-link" href="#"><span class="resume-word">{resume_prefix}</span><span class="resume-ch"></span></a></p>')
    out.append('    <ol class="chapter-list">')
    for i in range(1, n + 1):
        c = (chapters_en if en else chapters_ar)[i - 1]
        nm = c["title"]
        lab = (word_en + " " + ORD_EN[i - 1]) if en else (word_ar + " " + ORD_AR[i - 1])
        num = str(i) if en else arnum(i)
        first = c["paragraphs"][0]
        teaser = first.split(". ")[0]
        if len(teaser) > 96 or teaser == first:
            teaser = first[:92].rsplit(" ", 1)[0] + "…"
        else:
            teaser = teaser + "."
        name = esc(lab) + (f' · {esc(nm)}' if nm else "")
        out.append(f'      <li><a href="{slugpage}/{i:02d}.html"><span class="ch-no">{num}</span><span class="ch-body"><span class="ch-name">{name}</span><span class="ch-first">{esc(teaser)}</span></span></a></li>')
    out.append("    </ol>")
    out.append("  </div>")
    # sources
    items = rec.get("sources_en" if en else "sources_ar") or []
    if items:
        out.append(sheet_open())
        src_head = rec.get("source_head_en" if en else "source_head_ar") or ("Sources" if en else "المصدر")
        out.append(f'    <h2 class="sheet-head">{esc(src_head)}</h2>')
        out.append(f'    <p>{esc(rec.get("source_intro_en" if en else "source_intro_ar") or ("The myth as it reached us in the texts of ancient Egypt; this telling is drawn from them:" if en else "الأسطورة كما وصلت إلينا من نصوص مصر القديمة، ومنها أُعيد سرد هذه الحكاية:"))}</p>')
        out.append('    <ul class="source-list">')
        for it in items:
            out.append(f"      <li>{esc(it)}</li>")
        out.append("    </ul>")
        note = rec.get("source_note_en" if en else "source_note_ar")
        if note:
            out.append(f'    <p>{esc(note)}</p>')
        out.append("  </div>")
    if rec.get("about_tale"):
        out.append(sheet_open())
        out.extend(about_tale(lang))
        out.append("  </div>")
    out.extend(downloads_sheet(rec, en))
    out.append(footer(lang, up, rec))
    out.append("</div>")
    out.append(THEME_JS)
    out.append(resume_js(slug, lang))
    out.append(f'<script src="{up}assets/nav-mobile.js?v=3" defer></script>')
    out.append("</body>\n</html>")
    return "\n".join(out)



def _pdf_pages(path):
    """How many pages a PDF has, read from the file itself."""
    import re
    try:
        data = open(path, 'rb').read()
        n = len(re.findall(rb'/Type\s*/Page[^s]', data))
        if n:
            return n
    except OSError:
        pass
    return None


def downloads_sheet(rec, en):
    """The book as a file: both editions, with pages and weight."""
    rows = []
    for code in ('ar', 'en'):
        rel = rec.get('pdf_' + code) or ''
        if not rel or not os.path.exists(os.path.join(HERE, rel)):
            continue
        pages = _pdf_pages(os.path.join(HERE, rel))
        mb = os.path.getsize(os.path.join(HERE, rel)) / 1000000.0
        raw = '%.1f' % mb
        weight = (raw + ' MB') if en else (''.join(AR_DIGITS[int(c)] if c.isdigit() else ('\u066b' if c == '.' else c) for c in raw) + ' ميجا')
        count = (('%d pages' % pages) if pages else '') if en else (('%s صفحة' % arnum(pages)) if pages else '')
        edition = ('English' if code == 'en' else 'Arabic') if en else ('الإنجليزية' if code == 'en' else 'العربية')
        meta = ' · '.join(x for x in (count, weight) if x)
        rows.append('      <li><a href="%s" download><span class="dl-title">%s — %s</span>'
                    '<span class="dl-size">%s</span></a></li>'
                    % (esc(rel), esc(rec.get('title_en' if en else 'title_ar') or ''), esc(edition), esc(meta)))
    if not rows:
        return []
    out = [sheet_open()]
    both = len(rows) > 1
    out.append('    <h2 class="sheet-head" id="download">%s</h2>' % ('Download' if en else 'نزّل'))
    out.append('    <p class="dl-note">%s</p>' % (
        ('The whole book as a PDF, in both editions.' if both else 'The whole book as a PDF.')
        if en else ('الكتاب كامل PDF، بالنسختين.' if both else 'الكتاب كامل PDF، بنسخة واحدة.')))
    out.append('    <ul class="dl-list">')
    out.extend(rows)
    out.append('    </ul>')
    out.append('  </div>')
    return out


def resume_js(slug, lang):
    """Fills in the 'continue from chapter N' line from what the reader last opened."""
    return ('<script>(function(){try{var v=JSON.parse(localStorage.getItem("kemet-last-%s-%s")||"null");'
            'if(!v||!v.n)return;var lis=document.querySelectorAll(".chapter-list li");'
            'var li=lis[v.n-1];if(!li)return;var a=li.querySelector("a");'
            'var name=li.querySelector(".ch-name");'
            'li.classList.add("is-last");var p=document.querySelector(".resume");'
            'if(!p)return;p.hidden=false;p.querySelector("a").setAttribute("href",a.getAttribute("href"));'
            'p.querySelector(".resume-ch").textContent=name?name.textContent:"";}catch(e){}})();</script>'
            % (slug, lang))


def main(slugs):
    if slugs == ["--all"]:
        slugs = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(HERE, "content", "reading"))
                       if f.endswith("-ar.json"))
        slugs = sorted({s[:-3] for s in slugs})
    for slug in slugs:
        if not os.path.exists(os.path.join(HERE, "content", "reading", slug + "-ar.json")):
            print(f"{slug}: no reading source, skipped")
            continue
        rec, ar, en = load(slug)
        single = en is None
        n = len(ar)
        os.makedirs(os.path.join(HERE, slug), exist_ok=True)
        if not single:
            os.makedirs(os.path.join(HERE, slug + "-en"), exist_ok=True)
        for i in range(1, n + 1):
            open(os.path.join(HERE, slug, f"{i:02d}.html"), "w", encoding="utf-8").write(
                chapter_page(slug, rec, ar, "ar", i, n,
                             None if single else f"../{slug}-en/{i:02d}.html"))
            if single:
                continue
            open(os.path.join(HERE, slug + "-en", f"{i:02d}.html"), "w", encoding="utf-8").write(
                chapter_page(slug, rec, en, "en", i, n, f"../{slug}/{i:02d}.html"))
        open(os.path.join(HERE, slug + ".html"), "w", encoding="utf-8").write(
            opening_page(slug, rec, ar, en, "ar"))
        if not single:
            open(os.path.join(HERE, slug + "-en.html"), "w", encoding="utf-8").write(
                opening_page(slug, rec, ar, en, "en"))
        print(f"{slug}: {n} chapters -> {n if single else n*2 + 2} pages")


if __name__ == "__main__":
    main(sys.argv[1:] or ["nun"])
    try:
        import inject_lang
        inject_lang.main()
    except Exception as exc:  # never fail a build over the language router
        print("lang injection skipped:", exc)

# build trigger
