#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the downloadable PDFs straight from the reading pages.

Each chapter page on the site is one page of the book: the same papyrus sheet,
the same type, the same margins. The chapters are stacked into one document and
Chrome prints it with assets/css/print.css, so the PDF and the site are one book.

Run:  python3 build_print_books.py [atum-ar ...]
"""
import glob, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = "google-chrome"
BOOKS = os.path.join(HERE, "assets", "books")
BUILD = os.path.join(HERE, ".printbuild")
PAPER = {"nun-ar": "assets/print/nun-paper.webp"}


def chapter_dir(slug, lang):
    return os.path.join(HERE, slug if lang == "ar" else slug + "-en")


def sheet_of(path):
    s = open(path, encoding="utf-8").read()
    i = s.index('<div class="sheet">')
    j = s.index('<nav class="pager"', i)
    block = s[i:j].rstrip()
    block = re.sub(r'<div class="progress".*?</div>', "", block, flags=re.S)
    block = block.replace('src="../', 'src="').replace('href="../', 'href="')
    return block


def build(slug, lang):
    files = sorted(glob.glob(os.path.join(chapter_dir(slug, lang), "*.html")),
                   key=lambda p: int(re.sub(r"\D", "", os.path.basename(p)) or 0))
    sheets = [sheet_of(f) for f in files]
    if slug == "nun" and lang == "ar":
        # the plates print as whole pages: the sheet's own papyrus fills the page edge to edge
        def swap(sh):
            sh = re.sub(r'(<img[^>]+src=")assets/plates/(plate-\d+)-sheet\.webp(\?[^"]*)?"',
                        r'\1assets/print/\2-soft.webp"', sh)
            return re.sub(r'(<img[^>]+src="assets/print/plate-\d+-soft\.webp")[^>]*>', r'\1>', sh)
        sheets = [swap(sh) for sh in sheets]
    os.makedirs(BUILD, exist_ok=True)
    html = """<!doctype html>
<html lang="%s" dir="%s" data-theme="paper">
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="assets/fonts.css">
<link rel="stylesheet" href="assets/css/site.css">
<link rel="stylesheet" href="assets/css/print.css">
</head>
<body class="warm" data-lang="%s" data-book="%s">
<div aria-hidden="true" style="position:fixed;inset:0;z-index:0;background:url(%s) left top/7.2in 12.8in repeat-y"></div>
<div class="wrap"><main class="reading">
%s
</main></div>
</body>
</html>
""" % (lang, "rtl" if lang == "ar" else "ltr", lang, slug, PAPER.get("%s-%s" % (slug, lang), "assets/print-paper.webp"), "\n".join(sheets))
    src = os.path.join(HERE, "_print-%s-%s.html" % (slug, lang))
    open(src, "w", encoding="utf-8").write(html)
    out = os.path.join(BOOKS, "%s-%s.pdf" % (slug, lang))
    import print_cdp
    raw = os.path.join(BUILD, "%s-%s.raw.pdf" % (slug, lang))
    print_cdp.pdf_of(src, raw)
    subprocess.run(["gs", "-q", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.7",
                    "-dPDFSETTINGS=/ebook", "-dDetectDuplicateImages=true",
                    "-dJPEGQ=92", "-dColorImageResolution=300", "-dColorImageDownsampleType=/Bicubic",
                    "-dNOPAUSE", "-dBATCH", "-sOutputFile=" + out, raw], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    size = os.path.getsize(out)
    pages = subprocess.run(["pdfinfo", out], capture_output=True, text=True).stdout
    m = re.search(r"Pages:\s+(\d+)", pages)
    os.remove(src)
    print("%s: %s pages, %.1f MB (%d chapters)" % (os.path.basename(out),
          m.group(1) if m else "?", size / 1048576.0, len(sheets)))


if __name__ == "__main__":
    want = sys.argv[1:] or ["atum-ar", "atum-en", "nun-ar", "nun-en"]
    for w in want:
        slug, lang = w.rsplit("-", 1)
        build(slug, lang)
