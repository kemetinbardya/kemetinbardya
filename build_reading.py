#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the papyrus reading pages: one sheet per chapter.

Input   content/tales/<slug>.json      tale record (titles, cover, sources)
        content/reading/<slug>-ar.json chapters, Arabic, {"1": [para, ...]}
        content/reading/<slug>-en.json chapters, English
Output  <slug>.html                    the tale's opening page (cover, blurb,
                                       chapter list, plates, sources)
        <slug>/NN.html                 one papyrus sheet per chapter
        <slug>-en.html, <slug>-en/NN.html

Run:    python3 build_reading.py [slug ...]     (default: nun)
"""
import json, os, sys, html

from head_common import (page_head, book_jsonld, chapter_jsonld, breadcrumbs,
                         THEME_JS, theme_row, SITE, esc as hesc, CSSV)

HERE = os.path.dirname(os.path.abspath(__file__))

ORD_AR = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن",
          "التاسع", "العاشر", "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر",
          "الخامس عشر", "السادس عشر", "السابع عشر", "الثامن عشر", "التاسع عشر", "العشرون",
          "الحادي والعشرون", "الثاني والعشرون"]
ORD_EN = ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
          "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen",
          "Eighteen", "Nineteen", "Twenty", "Twenty-one", "Twenty-two"]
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


def load(slug):
    rec = json.load(open(os.path.join(HERE, "content", "tales", slug + ".json"), encoding="utf-8"))
    ar = json.load(open(os.path.join(HERE, "content", "reading", slug + "-ar.json"), encoding="utf-8"))
    en = json.load(open(os.path.join(HERE, "content", "reading", slug + "-en.json"), encoding="utf-8"))
    akeys = sorted(ar, key=int)
    ekeys = sorted(en, key=int)
    assert len(akeys) == len(ekeys), "chapter counts differ"
    return rec, [ar[k] for k in akeys], [en[k] for k in ekeys]


def head(lang, title, desc, canon, alt_href, og_type="article", up="",
         share="assets/share/og-site-ar.jpg", jsonld=None, extra_ld=None,
         prefetch=None, theme="brown", switch=True, xdefault=None):
    return page_head(lang, title, desc, canon, alt_href=alt_href,
                     alt_lang=("en" if lang == "ar" else "ar"), og_type=og_type, up=up,
                     share=share, jsonld=jsonld, extra_ld=extra_ld, prefetch=prefetch,
                     theme=theme, switch=switch, preload_ar=(lang == "ar"), xdefault=xdefault)


def remember_js(slug, lang, n):
    """Remembers where the reader stopped, so the tale page can offer to resume."""
    return ('<script>(function(){try{localStorage.setItem("kemet-last-%s-%s",'
            'JSON.stringify({n:%d}));}catch(e){}})();</script>' % (slug, lang, n))


def sheet_open(cls="sheet"):
    return (f'<div class="{cls}">'
            '<i class="tear tear-t" aria-hidden="true"></i>'
            '<i class="tear tear-b" aria-hidden="true"></i>'
            '<i class="tear tear-l" aria-hidden="true"></i>'
            '<i class="tear tear-r" aria-hidden="true"></i>')


def chapter_page(slug, rec, chapters, lang, n, total, other_href):
    up = "../"
    paras = chapters[n - 1]
    if lang == "ar":
        label = "الفصل " + ORD_AR[n - 1]
        title = f"{label} — {rec['title_ar']} — KEMET IN BARDYA"
        desc = f"{label} من {rec['title_ar']}: {first_sentence(paras[0])}"
        bar_back = rec["title_ar"]
        prev_lbl, next_lbl, back_lbl = "السابق", "التالي", "الفصول"
        alt_lbl = "English"
        count = f"{arnum(n)} / {arnum(total)}"
    else:
        label = "Chapter " + ORD_EN[n - 1]
        title = f"{label} — {rec['title_en']} — KEMET IN BARDYA"
        desc = f"{label} of {rec['title_en']}: {first_sentence(paras[0])}"
        bar_back = rec["title_en"]
        prev_lbl, next_lbl, back_lbl = "Previous", "Next", "Chapters"
        alt_lbl = "العربية"
        count = f"{n} / {total}"

    canon = f"{SITE}{slug}{'-en' if lang == 'en' else ''}/{n:02d}.html"
    other_abs = f"{SITE}{slug}-en/{n:02d}.html" if lang == "ar" else f"{SITE}{slug}/{n:02d}.html"
    share = f"assets/share/og-{slug}-{n:02d}-{lang}.jpg"
    book_name = rec["title_en"] if lang == "en" else rec["title_ar"]
    book_url = f"{slug}-en.html" if lang == "en" else f"{slug}.html"
    out = [head(lang, title, desc, canon, other_abs, up=up, share=share,
                jsonld=chapter_jsonld(label, n, canon, lang, book_name, book_url, share),
                extra_ld=breadcrumbs([("KEMET IN BARDYA", SITE),
                                      (book_name, book_url),
                                      (label, canon)]),
                prefetch=(f"{n+1:02d}.html" if n < total else None),
                xdefault=(canon if lang == "ar" else f"{SITE}{slug}/{n:02d}.html"))]
    out.append(f'<body class="warm read" data-lang="{lang}">')
    out.append('<div class="wrap">')
    out.append(theme_row(lang))
    out.append(f'''  <nav class="bar">
    <a class="wordmark" href="{up}index.html">KEMET IN BARDYA</a>
    <a href="{up}{slug}{'-en' if lang == 'en' else ''}.html">{esc(bar_back)}</a>
    <a class="lang-switch-link" href="{other_href}" hreflang="{'en' if lang == 'ar' else 'ar'}">{alt_lbl}</a>
  </nav>''')
    out.append('  <main class="reading">')
    out.append(sheet_open())
    out.append(f'    <h1 class="chapter-title">{esc(label)}<span class="chapter-count">{count}</span></h1>')
    plate = (rec.get("chapter_plates") or {}).get(str(n))
    for i, p in enumerate(paras):
        out.append(f"    <p>{esc(p)}</p>")
        if plate and i == len(paras) - 1:
            blended = plate.rsplit(".", 1)[0] + "-sheet.webp"
            out.append('    <figure class="plate"><img src="../%s" width="900" height="1350" alt="%s" loading="lazy" decoding="async"></figure>'
                       % (esc(blended), "لوحة الفصل" if lang == "ar" else "Plate for this chapter"))
    out.append("  </div>")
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
    out.append("</body>\n</html>")
    return "\n".join(out)


def share_block(lang, canon):
    """At the end of the tale: one quiet line that lets a reader pass it on."""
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


def footer(lang, up=""):
    who = "بقلم أمنية" if lang == "ar" else "by Omnia"
    return f'''  <footer class="foot">
    <a href="{up}index.html" class="wordmark">KEMET IN BARDYA</a> · {who}
  </footer>'''


def opening_page(slug, rec, chapters_ar, chapters_en, lang):
    """The tale's own page: cover, title, blurb, chapter list, plates, sources."""
    up = ""
    en = lang == "en"
    slugpage = slug + ("-en" if en else "")
    if en:
        title = f"The Egyptian creation myth of Atum — {rec['title_en']} | KEMET IN BARDYA"
        desc = (f"The story of Atum as it reached us from the texts of ancient Egypt: the first water, "
                f"the stone, and the first standing in the world. {len(chapters_en)} short chapters on "
                f"papyrus, with the plates and the sources of the tale.")
    else:
        title = f"قصة أتوم وأسطورة الخلق المصرية — {rec['title_ar']} | KEMET IN BARDYA"
        desc = (f"قصة أتوم كما وصلت من نصوص مصر القديمة: الماء الأول، والحجر، وأول وقفة في العالم. "
                f"{arnum(len(chapters_ar))} فصول قصيرة على ورق بردي، ومعها اللوحات ومصادر الحكاية.")
    canon = f"{SITE}{slugpage}.html"
    alt = f"{slugpage.replace('-en','')}{'' if en else '-en'}.html"
    n = len(chapters_ar)
    share = f"assets/share/og-{slug}-{lang}.jpg"
    chaps = []
    for i in range(1, n + 1):
        lab = ("Chapter " + ORD_EN[i - 1]) if en else ("الفصل " + ORD_AR[i - 1])
        chaps.append((lab, f"{slugpage}/{i:02d}.html"))
    out = [head(lang, title, desc, canon, SITE + alt, og_type="book", share=share,
                xdefault=(canon if not en else SITE + slug + ".html"),
                jsonld=book_jsonld(rec["title_en"] if en else rec["title_ar"],
                                   rec["title_ar"] if en else rec["title_en"],
                                   canon, SITE + alt, lang, share, chaps,
                                   rec["kicker_en"] if en else rec["kicker_ar"]))]
    out.append(f'<body class="warm read" data-lang="{lang}">')
    out.append('<div class="wrap">')
    out.append(theme_row(lang))
    out.append(f'''  <nav class="bar">
    <a class="wordmark" href="index.html">KEMET IN BARDYA</a>
    <a href="{'firsts-en.html' if en else 'firsts.html'}">The First Time in History</a>
    <a class="lang-switch-link" href="{alt}" hreflang="{'en' if not en else 'ar'}">{'English' if not en else 'العربية'}</a>
  </nav>''')
    cimg = "cover-en" if en else "cover-ar"
    out.append(f'''  <figure class="cover"><picture>
    <source type="image/webp" srcset="assets/img/{cimg}-360.webp 360w, assets/img/{cimg}-540.webp 540w, assets/img/{cimg}-720.webp 720w" sizes="(max-width:760px) 94vw, 660px">
    <img src="assets/img/{cimg}-720.jpg" srcset="assets/img/{cimg}-360.jpg 360w, assets/img/{cimg}-540.jpg 540w, assets/img/{cimg}-720.jpg 720w" sizes="(max-width:760px) 94vw, 660px" width="720" height="1080" alt="{esc(rec.get("title_en" if en else "title_ar"))}" fetchpriority="high" decoding="async">
  </picture></figure>''')
    # title leaf
    out.append(sheet_open())
    out.append('    <img class="logo logo--sm" src="assets/logo.svg" width="200" height="200" alt="" aria-hidden="true">')
    out.append(f'    <p class="title-line">{"Egyptian tales" if en else "حكايات مصرية"}</p>')
    out.append(f'    <h1 class="tale-name">{esc(rec["title_en"] if en else rec["title_ar"])}</h1>')
    out.append(f'    <p class="tale-sub">{esc(rec["subtitle_en"] if en else rec["subtitle_ar"])}</p>')
    out.append(f'    <p class="tale-meta">{esc(rec["kicker_en"] if en else rec["kicker_ar"])} · {esc(rec["date_en"] if en else rec["date_ar"])}</p>')
    out.append("  </div>")
    # blurb + pdf pair
    out.append(sheet_open())
    out.append(f'    <p class="blurb">{esc(rec["summary_en"] if en else rec["summary_ar"])}</p>')
    if en:
        out.append('    <p class="pair-note">Every papyrus is published in two editions: Arabic and English.</p>')
        out.append('    <p class="pair"><a href="assets/downloads/nun-in-the-water-en.pdf" download><span class="pair-label">English edition</span><span class="pair-size">PDF · 6.5 MB</span></a><a href="assets/downloads/nun-in-the-water-ar.pdf" download lang="ar" dir="rtl"><span class="pair-label">النسخة العربية</span><span class="pair-size">PDF · ٦٫٥ م.ب</span></a></p>')
    else:
        out.append('    <p class="pair-note">كل بردية تُنشر بنسختين: بالعربية والإنجليزية.</p>')
        out.append('    <p class="pair"><a href="assets/downloads/nun-in-the-water-ar.pdf" download><span class="pair-label">النسخة العربية</span><span class="pair-size">PDF · ٦٫٥ م.ب</span></a><a href="assets/downloads/nun-in-the-water-en.pdf" download lang="en" dir="ltr"><span class="pair-label">English edition</span><span class="pair-size">PDF · 6.5 MB</span></a></p>')
    out.append("  </div>")
    # chapter list
    out.append(sheet_open())
    out.append(f'    <h2 class="sheet-head">{"Chapters" if en else "الفصول"}</h2>')
    resume_prefix = "Continue from " if en else "أكمل من "
    out.append(f'    <p class="resume" hidden><a class="resume-link" href="#"><span class="resume-word">{resume_prefix}</span><span class="resume-ch"></span></a></p>')
    out.append('    <ol class="chapter-list">')
    for i in range(1, n + 1):
        lab = ("Chapter " + ORD_EN[i - 1]) if en else ("الفصل " + ORD_AR[i - 1])
        num = str(i) if en else arnum(i)
        first = (chapters_en if en else chapters_ar)[i - 1][0]
        teaser = first.split(". ")[0]
        if len(teaser) > 96 or teaser == first:
            teaser = first[:92].rsplit(" ", 1)[0] + "…"
        else:
            teaser = teaser + "."
        out.append(f'      <li><a href="{slugpage}/{i:02d}.html"><span class="ch-no">{num}</span><span class="ch-body"><span class="ch-name">{esc(lab)}</span><span class="ch-first">{esc(teaser)}</span></span></a></li>')
    out.append("    </ol>")
    out.append("  </div>")
    # sources
    items = rec.get("sources_en" if en else "sources_ar") or []
    if items:
        out.append(sheet_open())
        out.append(f'    <h2 class="sheet-head">{"Sources" if en else "المصدر"}</h2>')
        out.append(f'    <p>{"The myth as it reached us in the texts of ancient Egypt; this telling is drawn from them:" if en else "الأسطورة كما وصلت إلينا من نصوص مصر القديمة، ومنها أُعيد سرد هذه الحكاية:"}</p>')
        out.append('    <ul class="source-list">')
        for it in items:
            out.append(f"      <li>{esc(it)}</li>")
        out.append("    </ul>")
        out.append(f'    <p>{esc(rec.get("source_note_en" if en else "source_note_ar", ""))}</p>')
        out.append("  </div>")
    out.append(f'  <p class="mark">{"by Omnia" if en else "بقلم أمنية"}</p>')
    out.append(footer(lang))
    out.append("</div>")
    out.append(THEME_JS)
    out.append(resume_js(slug, lang))
    out.append("</body>\n</html>")
    return "\n".join(out)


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
        n = len(ar)
        for i in range(1, n + 1):
            open(os.path.join(HERE, slug, f"{i:02d}.html"), "w", encoding="utf-8").write(
                chapter_page(slug, rec, ar, "ar", i, n, f"../{slug}-en/{i:02d}.html"))
            open(os.path.join(HERE, slug + "-en", f"{i:02d}.html"), "w", encoding="utf-8").write(
                chapter_page(slug, rec, en, "en", i, n, f"../{slug}/{i:02d}.html"))
        open(os.path.join(HERE, slug + ".html"), "w", encoding="utf-8").write(
            opening_page(slug, rec, ar, en, "ar"))
        open(os.path.join(HERE, slug + "-en.html"), "w", encoding="utf-8").write(
            opening_page(slug, rec, ar, en, "en"))
        print(f"{slug}: {n} chapters -> {n*2 + 2} pages")


if __name__ == "__main__":
    main(sys.argv[1:] or ["nun"])
