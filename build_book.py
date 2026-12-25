#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the printed book of a tale as a PDF: cover, title leaf, contents,
then every chapter with its plates set inside the text, and page numbers.

Input   content/tales/<slug>.json           book record (titles, plates, cover)
        content/reading/<slug>-ar.json      chapters, Arabic
        content/reading/<slug>-en.json      chapters, English
        assets/plates/<name>-sheet.webp     the plates, blended for the paper
        assets/book-page.jpg                one page of paper
Output  assets/books/<slug>-ar.pdf
        assets/books/<slug>-en.pdf

The page is the same shape as a reading page on the site (7.2 x 12.8 in), so the
PDF and the site are the same book. The text is real text, not a picture of it:
the PDF can be searched and read aloud, and its chapters are bookmarks.

Run:  python3 build_book.py [slug ...]     (default: atum)
"""
import html
import json
import os
import re
import subprocess
import sys

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, ".build")
BOOKS = os.path.join(HERE, "assets", "books")
CHROME = "google-chrome"

PAGE_W_IN, PAGE_H_IN = 7.2, 12.8
PAGE_W_PT, PAGE_H_PT = PAGE_W_IN * 72, PAGE_H_IN * 72

ORD_AR = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع",
          "الثامن", "التاسع", "العاشر", "الحادي عشر", "الثاني عشر", "الثالث عشر",
          "الرابع عشر", "الخامس عشر", "السادس عشر", "السابع عشر", "الثامن عشر",
          "التاسع عشر", "العشرون", "الحادي والعشرون", "الثاني والعشرون",
          "الثالث والعشرون", "الرابع والعشرون", "الخامس والعشرون",
          "السادس والعشرون", "السابع والعشرون", "الثامن والعشرون",
          "التاسع والعشرون", "الثلاثون"]
ORD_EN = ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
          "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
          "Seventeen", "Eighteen", "Nineteen", "Twenty", "Twenty-one",
          "Twenty-two", "Twenty-three", "Twenty-four", "Twenty-five",
          "Twenty-six", "Twenty-seven", "Twenty-eight", "Twenty-nine", "Thirty"]
AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def arnum(n):
    return "".join(AR_DIGITS[int(c)] for c in str(n))


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def fileurl(path):
    return "file://" + os.path.join(HERE, path)


PLATE_DIR = os.path.join(BUILD, "plates")
PAPER_RGB = (230, 218, 196)


def plate_jpg(src_rel):
    """A plate flattened onto the paper colour as JPEG.

    The plates ship as webp with a transparent ground; Chrome would carry each
    of them into the PDF as a lossless image of two or three megabytes. The
    printed book wants the plate on paper anyway, so it is flattened here, at
    the plate's own resolution, and kept small.
    """
    from PIL import Image
    src = os.path.join(HERE, src_rel)
    stem = re.sub(r"\.[A-Za-z0-9]+$", "", os.path.basename(src_rel))
    out = os.path.join(PLATE_DIR, stem + ".jpg")
    os.makedirs(PLATE_DIR, exist_ok=True)
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return os.path.join(".build", "plates", stem + ".jpg")
    sheet = src.rsplit(".", 1)[0] + "-sheet.webp"
    use = sheet if os.path.exists(sheet) else src
    im = Image.open(use).convert("RGBA")
    paper_path = os.path.join(HERE, "assets", "book-page.jpg")
    if os.path.exists(paper_path):
        paper = Image.open(paper_path).convert("RGB")
        ph = round(paper.width * im.height / im.width)
        if ph <= paper.height:
            ground = paper.crop((0, (paper.height - ph) // 2, paper.width, (paper.height - ph) // 2 + ph))
            ground = ground.resize(im.size, Image.LANCZOS)
        else:
            ground = Image.new("RGB", im.size, PAPER_RGB)
    else:
        ground = Image.new("RGB", im.size, PAPER_RGB)
    flat = ground.copy()
    flat.paste(im, (0, 0), im)
    if flat.width > 1500:
        flat = flat.resize((1500, round(flat.height * 1500 / flat.width)), Image.LANCZOS)
    flat.save(out, "JPEG", quality=86, optimize=True)
    return os.path.join(".build", "plates", stem + ".jpg")


def _chapter(v):
    if isinstance(v, list):
        return {"title": None, "paragraphs": v, "verse": False}
    return {"title": v.get("title") or None,
            "paragraphs": v.get("paragraphs") or [],
            "verse": bool(v.get("verse"))}


def load(slug):
    rec = json.load(open(os.path.join(HERE, "content", "tales", slug + ".json"), encoding="utf-8"))
    ar = json.load(open(os.path.join(HERE, "content", "reading", slug + "-ar.json"), encoding="utf-8"))
    en = json.load(open(os.path.join(HERE, "content", "reading", slug + "-en.json"), encoding="utf-8"))
    ak = sorted(ar, key=int)
    ek = sorted(en, key=int)
    return rec, [_chapter(ar[k]) for k in ak], [_chapter(en[k]) for k in ek]


def fontfaces():
    f = os.path.join(HERE, "assets", "fonts")
    ar = "U+0600-06FF, U+0750-077F, U+0870-0891, U+0897-08E1, U+08E3-08FF, U+200C-200E, U+2010-2011, U+204F, U+2E41, U+FB50-FDFF, U+FE70-FE74, U+FE76-FEFC"
    lat = "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"
    latx = "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C4, U+2113, U+2C60-2C7F, U+A720-A7FF"
    faces = [
        ("Mirza", 400, "mirza-Mirza-400-normal-0.woff2", ar),
        ("Mirza", 400, "mirza-Mirza-400-normal-1.woff2", latx),
        ("Mirza", 700, "mirza-Mirza-700-normal-2.woff2", ar),
        ("Mirza", 700, "mirza-Mirza-700-normal-3.woff2", latx),
        ("Amiri", 400, "amiri-Amiri-400-normal-0.woff2", ar),
        ("Amiri", 700, "amiri-Amiri-700-normal-3.woff2", ar),
        ("Playfair", "400 700", "playfair-latin.woff2", lat),
        ("Playfair", "400 700", "playfair-latin-ext.woff2", latx),
    ]
    out = []
    for fam, wght, name, rng in faces:
        out.append(
            "@font-face{font-family:'%s';font-style:normal;font-weight:%s;font-display:block;"
            "src:url('%s') format('woff2');unicode-range:%s;}"
            % (fam, wght, fileurl(os.path.join("assets", "fonts", name)), rng))
    return "\n".join(out)


def css(lang):
    ar = lang == "ar"
    body_family = "'Mirza','Amiri',serif" if ar else "'Playfair',Georgia,serif"
    ink = "#2B1A0D"
    return """
%s
@page { size: %.2fpt %.2fpt; margin: 0; }
html, body { margin:0; padding:0; }
html {
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
  background-color:#EFE3CB;
  background-image:url('%s');
  background-size:100%% 100%%;
  background-repeat:no-repeat;
}
body { font-family:%s; color:%s; direction:%s; text-align:%s; }
.page { padding: 1.05in 1.0in 1.05in; page-break-after: always; position:relative; }
.cover, .title-leaf, .toc, .chapter-open, .colophon { height:%.2fpt; box-sizing:border-box; }
.page:last-child { page-break-after: auto; }

/* ---- the cover: the drawing fills the leaf ---- */
.cover { padding:0; }
.cover img { display:block; width:%.2fpt; height:%.2fpt; }

/* ---- the title leaf ---- */
.title-leaf { text-align:center; padding-top:2.1in; }
.title-leaf .kicker { font-size:13pt; letter-spacing:.22em; color:rgba(43,26,13,.72); margin:0 0 1.5em; }
.title-leaf h1 { font-family:%s; font-weight:700; font-size:44pt; line-height:1.35; margin:0; color:%s; }
.title-leaf .rule { width:2.2in; height:1px; background:rgba(43,26,13,.35); margin:1.1em auto 1.0em; position:relative; }
.title-leaf .rule:after { content:""; position:absolute; left:50%%; top:50%%; width:6px; height:6px; margin:-4px 0 0 -4px; background:rgba(43,26,13,.45); transform:rotate(45deg); }
.title-leaf .subtitle { font-size:19pt; line-height:1.7; color:rgba(43,26,13,.85); margin:0 0 2.6em; }
.title-leaf .byline { font-size:14pt; line-height:2; color:rgba(43,26,13,.8); margin:0; }
.title-leaf .byline .name { font-weight:700; display:block; font-size:16pt; }
.title-leaf .date { margin-top:2.4em; font-size:12.5pt; color:rgba(43,26,13,.6); letter-spacing:.06em; }
.title-leaf .series { position:absolute; left:0; right:0; bottom:1.0in; font-family:'Playfair',serif; font-size:10.5pt; letter-spacing:.34em; color:rgba(43,26,13,.55); }

/* ---- the contents ---- */
.toc h2 { font-size:14pt; font-weight:400; letter-spacing:.2em; text-align:center; margin:0 0 1.35em; color:rgba(43,26,13,.7); }
.toc ol { list-style:none; margin:0; padding:0; }
.toc li { font-size:13pt; line-height:1.95; display:flex; align-items:baseline; color:%s; }
.toc li .t { flex:0 0 auto; }
.toc li .n { flex:0 0 auto; font-size:11.5pt; color:rgba(43,26,13,.55); margin-inline-start:.7em; }
.toc li .p { flex:0 0 auto; color:rgba(43,26,13,.6); font-size:12pt; }
.toc li .dots { flex:1 1 auto; border-bottom:1px dotted rgba(43,26,13,.26); margin:0 .5em; transform:translateY(-.3em); }

/* ---- a chapter's title leaf ---- */
.chapter-open { text-align:center; padding-top:3.1in; }
.chapter-open .no { font-size:13pt; letter-spacing:.16em; color:rgba(43,26,13,.75); margin:0 0 .9em; }
.chapter-open .orn { width:1.9in; height:1px; background:rgba(43,26,13,.32); margin:.9em auto 1.0em; position:relative; }
.chapter-open .orn:after { content:""; position:absolute; left:50%%; top:50%%; width:6px; height:6px; margin:-4px 0 0 -4px; background:rgba(43,26,13,.42); transform:rotate(45deg); }
.chapter-open h2 { font-family:%s; font-weight:700; font-size:47pt; line-height:1.42; margin:0; color:%s; }

/* ---- the text ---- */
.text p { font-size:%.1fpt; line-height:%.2f; margin:0 0 1.15em; text-align:%s; }
.text p.v { text-align:center; font-size:%.1fpt; }
.text p:last-child { margin-bottom:0; }
.plate { margin:1.6em 0 1.5em; page-break-inside:avoid; text-align:center; }
.plate img { max-width:100%%; max-height:8.1in; width:auto; height:auto; display:block; margin:0 auto; }

/* ---- the last leaf ---- */
.colophon { text-align:center; padding-top:4.2in; }
.colophon .name { font-family:%s; font-weight:700; font-size:16pt; color:%s; }
.colophon .line { margin-top:.9em; font-size:12.5pt; color:rgba(43,26,13,.7); }
""" % (fontfaces(), PAGE_W_PT, PAGE_H_PT, fileurl(os.path.join("assets", "book-page.jpg")),
       body_family, ink, "rtl" if ar else "ltr", "center" if ar else "left",
       PAGE_H_PT,
       PAGE_W_PT, PAGE_H_PT,
       body_family, ink, ink,
       body_family, ink,
       17.0 if ar else 14.6, 2.05 if ar else 1.9, "center" if ar else "justify",
       15.5 if ar else 13.8,
       body_family, ink)


def build_html(slug, rec, chapters, lang, toc_pages=None):
    ar = lang == "ar"
    word = (rec.get("chapter_word_ar") if ar else rec.get("chapter_word_en")) or ("الباب" if ar else "Chapter")
    ords = ORD_AR if ar else ORD_EN
    title = rec["title_ar"] if ar else rec["title_en"]
    sub = rec.get("subtitle_ar" if ar else "subtitle_en") or ""
    kicker = rec.get("kicker_ar" if ar else "kicker_en") or ""
    date = rec.get("date_ar" if ar else "date_en") or ""
    author = "كتب بواسطة مروت نخت" if ar else "Written by Merut Nakht"
    out = ['<!doctype html><html lang="%s" dir="%s"><head><meta charset="utf-8">'
           '<title>%s</title><style>%s</style></head><body>'
           % (lang, "rtl" if ar else "ltr", esc(title), css(lang))]

    # the cover
    cover = rec.get("cover_ar_img" if ar else "cover_en_img") or "atum-cover"
    out.append('<div class="page cover"><img src="%s" alt="%s"></div>'
               % (fileurl("assets/img/%s-720.jpg" % cover), esc(title)))

    # the title leaf
    out.append('<div class="page title-leaf">')
    out.append('<p class="kicker">%s</p>' % esc(kicker))
    out.append('<h1>%s</h1>' % esc(title))
    out.append('<div class="rule"></div>')
    out.append('<p class="subtitle">%s</p>' % esc(sub))
    out.append('<p class="byline"><span class="name">%s</span></p>' % esc(author))
    out.append('<p class="date">%s</p>' % esc(date))
    out.append('<p class="series">KEMET IN BARDYA</p>')
    out.append('</div>')

    # the contents
    out.append('<div class="page toc"><h2>%s</h2><ol>' % ("المحتويات" if ar else "Contents"))
    for i, ch in enumerate(chapters, 1):
        name = ch["title"] or ""
        no = "%s %s" % (word, ords[i - 1])
        page = ""
        if toc_pages and i <= len(toc_pages) and toc_pages[i - 1]:
            page = str(toc_pages[i - 1]) if not ar else arnum(toc_pages[i - 1])
        out.append('<li><span class="t">%s</span><span class="n">%s</span>'
                   '<span class="dots"></span><span class="p">%s</span></li>'
                   % (esc(name), esc(no), page))
    out.append('</ol></div>')

    # the chapters
    plates_by_ch = rec.get("chapter_plates") or {}
    alts_by_ch = rec.get("chapter_plate_alts") or {}
    for i, ch in enumerate(chapters, 1):
        out.append('<div class="page chapter-open">')
        out.append('<p class="no">%s %s</p>' % (esc(word), esc(ords[i - 1])))
        out.append('<div class="orn"></div>')
        out.append('<h2>%s</h2>' % esc(ch["title"] or ""))
        out.append('</div>')

        raw = plates_by_ch.get(str(i)) or []
        if isinstance(raw, str):
            raw = [raw]
        alts = alts_by_ch.get(str(i)) or []
        if isinstance(alts, dict):
            alts = [alts]
        plates = []
        n = len(ch["paragraphs"])
        for k, item in enumerate(raw):
            if isinstance(item, str):
                src, after = item, n - 1
            else:
                src = item.get("src") or ""
                after = item.get("after")
                after = n - 1 if after is None else max(0, min(int(after), n - 1))
            a = alts[k] if k < len(alts) else {}
            alt = (a.get("en") if not ar else a.get("ar")) or ""
            plates.append((after, src, alt))

        out.append('<div class="page text">')
        for j, p in enumerate(ch["paragraphs"]):
            cls = ' class="v"' if ch.get("verse") else ""
            out.append('<p%s>%s</p>' % (cls, esc(p)))
            for after, src, alt in plates:
                if after == j and src:
                    out.append('<figure class="plate"><img src="%s" alt="%s"></figure>'
                               % (fileurl(plate_jpg(src)), esc(alt)))
        out.append('</div>')

    # the last leaf
    out.append('<div class="page colophon"><p class="name">%s</p>'
               '<p class="line">Come in. The tales here are older than memory.</p></div>'
               % esc(author))
    out.append('</body></html>')
    return "\n".join(out)


def run_chrome(src_html, out_pdf):
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--no-pdf-header-footer", "--virtual-time-budget=60000",
           "--allow-file-access-from-files",
           "--print-to-pdf=" + out_pdf, "file://" + src_html]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(out_pdf):
        raise SystemExit("chrome failed: %s\n%s" % (p.stdout[-2000:], p.stderr[-2000:]))
    return out_pdf


def chapter_pages(pdf_path, chapters):
    """The PDF page each chapter opens on.

    A chapter's opening leaf carries its number and its name and nothing else,
    so it is the page with almost no text and no plate on it. Reading the
    structure is steadier than searching for the words: the text of an Arabic
    PDF comes back in presentation order, which a search would miss.
    """
    doc = fitz.open(pdf_path)
    opens = []
    for pno in range(3, doc.page_count):
        page = doc[pno]
        txt = page.get_text().strip()
        plates = [im for im in page.get_images(full=True) if im[3] >= 300]
        if 4 < len(txt) < 90 and not plates:
            opens.append(pno + 1)
    doc.close()
    if len(opens) < len(chapters):
        return [None] * len(chapters)
    return opens[:len(chapters)]


def stamp(pdf_path, first_text_page, lang, chapters=None, toc=None):
    """Page numbers on every leaf after the front matter, and bookmarks."""
    doc = fitz.open(pdf_path)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ar = lang == "ar"
    for pno in range(doc.page_count):
        label = pno + 1 - first_text_page + 1
        if pno < first_text_page - 1:
            continue
        txt = arnum(label) if ar else str(label)
        page = doc[pno]
        w, h = page.rect.width, page.rect.height
        page.insert_text((w / 2 - 6, h - 40), txt, fontsize=9.5,
                         fontfile=font, color=(0.32, 0.22, 0.13), render_mode=0)
    if chapters:
        toc_items = []
        for i, p in enumerate(toc or []):
            if p:
                toc_items.append([1, chapters[i], p])
        if toc_items:
            doc.set_toc(toc_items)
    doc.set_metadata({"title": doc.metadata.get("title") or "", "author": "Merut Nakht",
                      "subject": "KEMET IN BARDYA", "creator": "KEMET IN BARDYA"})
    doc.save(pdf_path + ".tmp", garbage=3, deflate=True)
    doc.close()
    os.replace(pdf_path + ".tmp", pdf_path)


def build(slug):
    rec, ar_ch, en_ch = load(slug)
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(BOOKS, exist_ok=True)
    for lang, chapters in (("ar", ar_ch), ("en", en_ch)):
        title = rec["title_ar"] if lang == "ar" else rec["title_en"]
        src = os.path.join(BUILD, "%s-%s.html" % (slug, lang))
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(build_html(slug, rec, chapters, lang))
        out = os.path.join(BOOKS, "%s-%s.pdf" % (slug, lang))
        run_chrome(src, out)
        # pass two: read back where each chapter opens, then set the contents
        starts = chapter_pages(out, chapters)
        if all(starts):
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(build_html(slug, rec, chapters, lang, toc_pages=starts))
            run_chrome(src, out)
            again = chapter_pages(out, chapters)
            if again != starts:
                print("  ! pagination moved after the contents pass:", again[:4], starts[:4])
                with open(src, "w", encoding="utf-8") as fh:
                    fh.write(build_html(slug, rec, chapters, lang))
                run_chrome(src, out)
                starts = chapter_pages(out, chapters)
        else:
            print("  ! chapter openings not found; contents left without page numbers")
        front = 3
        stamp(out, front + 1, lang,
              chapters=[("%s %s" % (rec.get("chapter_word_ar" if lang == "ar" else "chapter_word_en"), (ORD_AR if lang == "ar" else ORD_EN)[i]))
                        for i in range(len(chapters))],
              toc=[s for s in starts])
        doc = fitz.open(out)
        print("  %s-%s: %d pages, %d KB" % (slug, lang, doc.page_count,
                                            os.path.getsize(out) // 1024))
        doc.close()


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["atum"]):
        build(s)
