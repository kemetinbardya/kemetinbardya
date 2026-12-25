#!/usr/bin/env python3
"""Adds the language-routing script to every page.

Arabic pages get data-en="<english counterpart>" plus assets/lang.js;
English pages get the script only (it remembers a manual choice).
Safe to run repeatedly: an existing injection is replaced, not doubled.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = re.compile(r'\s*<script src="[^"]*assets/lang\.js"[^>]*></script>')
ROOT_EN = {"index", "about", "firsts", "downloads", "hymns", "atum", "nun"}


def en_target(rel):
    parts = rel.split(os.sep)
    if len(parts) == 2 and parts[0] in ("nun", "atum") and parts[1].endswith(".html"):
        return "../%s-en/%s" % (parts[0], parts[1])
    stem = rel[:-5]
    if stem in ROOT_EN:
        return stem + "-en.html"
    return None


def main():
    changed = 0
    for root, _dirs, files in os.walk(HERE):
        if any(seg in root for seg in (".git", "assets", "content", "node_modules")):
            continue
        for name in files:
            if not name.endswith(".html"):
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, HERE)
            depth = rel.count(os.sep)
            src = ("../" * depth) + "assets/lang.js"
            with open(path, encoding="utf-8") as fh:
                html = fh.read()
            orig = html
            html = TAG.sub("", html)
            is_en = name.endswith("-en.html") or (os.sep in rel and rel.split(os.sep)[0].endswith("-en"))
            tag = '  <script src="%s" defer></script>\n' % src
            if html.count("</body>"):
                html = html.replace("</body>", tag + "</body>", 1)
            else:
                html = html + tag
            if not is_en:
                tgt = en_target(rel)
                if tgt:
                    if re.search(r'<html[^>]*data-en="[^"]*"', html):
                        html = re.sub(r'(<html[^>]*?)data-en="[^"]*"', r'\1data-en="%s"' % tgt, html, count=1)
                    else:
                        html = re.sub(r"<html\b", '<html data-en="%s"' % tgt, html, count=1)
            if html != orig:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(html)
                changed += 1
    print("lang.js injected into %d pages" % changed)


if __name__ == "__main__":
    main()
