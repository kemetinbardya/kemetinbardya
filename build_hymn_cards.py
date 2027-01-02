#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuilds the hymn cards on hymns.html and hymns-en.html from one file.

Every card is built the same way, in this order:
  1. the picture on papyrus (the hymn sheet, or the plate for it);
  2. the audio player itself, directly under the picture — not a button and not
     a link, so the hymn plays from where it is written;
  3. the link to the story the hymn comes from, for reading;
  4. the meaning of the hymn in the page's language, line by line.

Nothing here is transliterated: the meaning is written out in the page's own
language, never the sound of the ancient words.

A card may carry `"langs": ["ar"]` when only one edition has it (for example a
sheet that exists in Arabic only); such a card is built on that page alone and
skipped on the other. Without `langs`, every card goes on both pages.

Edit content/hymns_cards.json, then run:
    python3 build_hymn_cards.py          # both pages
    python3 build_hymn_cards.py ar       # the Arabic page only
    python3 build_hymn_cards.py en       # the English page only
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "content", "hymns_cards.json")

# The card look, kept with the cards it draws. It sits in the page as a small
# style block so a rebuilt page never depends on a separate file's cache.
STYLE = """<style id="hymn-cards">
.hymn-card{margin:1.9em 0;background:#e9dcc2;border-radius:3px;overflow:hidden;box-shadow:0 1px 2px rgba(0,0,0,.18)}
.hymn-card-art{margin:0;background:#e9dcc2}
.hymn-card-art img{display:block;width:100%;height:auto;max-height:68vh;object-fit:contain;margin:0 auto}
.hymn-card-art--tall img{max-height:none}
.hymn-card-art figcaption{padding:10px 16px 0;font-size:.86rem;line-height:1.6;color:#4a3a28}
.hymn-player{padding:10px 16px 0;background:#e9dcc2}
.hymn-audio{display:block;width:100%;max-width:100%;margin:0}
.hymn-player-note{margin:8px 0 0;font-size:.92rem;line-height:1.8;color:#4a3a28}
.hymn-card-body{padding:12px 16px 0}
.hymn-card-title{margin:0 0 8px;font-size:1.1rem;line-height:1.45;color:#2b1d13}
.hymn-card-read{margin:0;font-size:.97rem;line-height:1.75}
.hymn-card-read a{color:#14625e;text-decoration:none;border-bottom:1px solid rgba(20,98,94,.45);padding-bottom:1px}
.hymn-card-read a:hover{border-bottom-color:#14625e}
.hymn-words{padding:0 16px 18px}
.hymn-words-title{margin:16px 0 8px;font-size:1rem;line-height:1.5;color:#2b1d13}
.hymn-words-meaning{margin:0 0 10px;font-size:.98rem;line-height:1.95;color:#2b1d13}
.hymn-words-meaning:last-of-type{margin-bottom:0}
.hymn-words-src,.hymn-words-note{margin:.55em 0 0;font-size:.84rem;line-height:1.7;color:#5a4832}
.hymn-card-extra{margin:10px 0 0;font-size:.9rem;line-height:1.7}
.hymn-card-extra a{color:#14625e;text-decoration:none;border-bottom:1px solid rgba(20,98,94,.45);padding-bottom:1px}
@media (max-width:520px){.hymn-card-art img{max-height:none}.hymn-audio{height:44px}}
</style>"""


def esc(value):
    return html.escape(value or "", quote=True)


def pick(entry, lang):
    """A string that may be given per language, or as one plain string."""
    if isinstance(entry, dict):
        return entry.get(lang) or entry.get("ar") or entry.get("en") or ""
    return entry or ""


def art_block(card, lang):
    art = card.get("art") or {}
    src = pick(art.get("src"), lang)
    if not src:
        return ""
    img = ('<img src="%s" width="%s" height="%s" alt="%s" loading="lazy" decoding="async">'
           % (esc(src), esc(str(art.get("width", 1200))), esc(str(art.get("height", 880))),
              esc(pick(art.get("alt"), lang))))
    full = pick(art.get("full"), lang)
    if full:
        img = ('<a class="hymn-card-art-link" href="%s" aria-label="%s">%s</a>'
               % (esc(full), esc(pick(art.get("full_label"), lang) or pick(card.get("title"), lang)), img))
    caption = pick(art.get("caption"), lang)
    cap = ('\n        <figcaption>%s</figcaption>' % esc(caption)) if caption else ""
    cls = "hymn-card-art hymn-card-art--tall" if art.get("tall") else "hymn-card-art"
    return ('      <figure class="%s">\n        %s%s\n      </figure>' % (cls, img, cap))


def player_block(card, lang, cfg):
    audio = card.get("audio")
    if not audio:
        return ""
    if not os.path.exists(os.path.join(HERE, audio)):
        print("  ! %s: %s is missing, the card gets no player" % (card.get("id"), audio))
        return ""
    note = pick(card.get("player_note"), lang)
    note_html = ('\n        <p class="hymn-player-note">%s</p>' % esc(note)) if note else ""
    return ('      <div class="hymn-player">\n'
            '        <audio class="hymn-audio" controls preload="metadata" playsinline src="%s"></audio>%s\n'
            '      </div>' % (esc(audio), note_html))


def card_block(card, lang, cfg):
    title = pick(card.get("title"), lang)
    anchor = (' id="hymn-%s"' % esc(card["id"])) if card.get("id") else ""
    parts = ['    <div class="hymn-card"%s>' % anchor]
    parts.append(art_block(card, lang))
    parts.append(player_block(card, lang, cfg))

    body = ['      <div class="hymn-card-body">',
            '        <h3 class="hymn-card-title">%s</h3>' % esc(title)]
    read = card.get("read") or {}
    if read.get("href"):
        body.append('        <p class="hymn-card-read"><a href="%s">%s</a></p>'
                    % (esc(pick(read.get("href"), lang)), esc(pick(read.get("label"), lang))))
    extra = card.get("extra") or {}
    if extra.get("href"):
        body.append('        <p class="hymn-card-extra"><a href="%s">%s</a></p>'
                    % (esc(pick(extra.get("href"), lang)), esc(pick(extra.get("label"), lang))))
    body.append('      </div>')
    parts.append("\n".join(body))

    meaning = card.get("meaning") or {}
    lines = meaning.get(lang) or meaning.get("ar") or []
    if isinstance(lines, str):
        lines = [lines]
    if lines:
        words = ['      <section class="hymn-words">',
                 '        <h3 class="hymn-words-title">%s</h3>' % esc(cfg["meaning_title"])]
        for line in lines:
            words.append('        <p class="hymn-words-meaning">%s</p>' % line)
        source = pick(card.get("source"), lang)
        note = pick(card.get("note"), lang)
        if source:
            words.append('        <p class="hymn-words-src">%s</p>' % esc(source))
        if note:
            words.append('        <p class="hymn-words-note">%s</p>' % esc(note))
        words.append('      </section>')
        parts.append("\n".join(words))

    parts.append('    </div>')
    return "\n".join(p for p in parts if p)


def main_region(lang, cfg, cards):
    rows = [card_block(card, lang, cfg) for card in cards]
    rows = [r for r in rows if r]
    body = "\n".join(rows) if rows else (
        '    <p class="hymn-empty">%s</p>'
        % esc("لسه مفيش ترنيمة مرفوعة." if lang == "ar" else "No hymn is up yet."))
    return "\n".join([
        STYLE,
        '  <main class="reading">',
        '  <div class="sheet">',
        '    <h1 class="tale-name">%s</h1>' % esc(cfg["title"]),
        '    <p class="pair-note">%s</p>' % esc(cfg["lead"]),
        '    <h2 class="sheet-head">%s</h2>' % esc(cfg["heading"]),
        body,
        '  </div>',
        '  </main>',
    ])


def rebuild(lang, cfg, cards):
    path = os.path.join(HERE, cfg["file"])
    if not os.path.exists(path):
        print("  %-14s not found, skipped" % cfg["file"])
        return 0
    page = open(path, encoding="utf-8").read()

    # drop a style block from an earlier build so it is never doubled
    page = re.sub(r'<style id="hymn-cards">.*?</style>\s*', "", page, count=1, flags=re.S)

    start = page.find('<main class="reading">')
    end = page.find('</main>', start)
    if start == -1 or end == -1:
        print("  %-14s has no <main class=\"reading\">, skipped" % cfg["file"])
        return 0
    end += len('</main>')

    new = page[:start] + main_region(lang, cfg, cards) + page[end:]
    if new != page:
        open(path, "w", encoding="utf-8").write(new)
    count = sum(1 for c in cards if (not c.get("audio")) or os.path.exists(os.path.join(HERE, c["audio"])))
    print("  %-14s %d cards (%s)" % (cfg["file"], len(cards), lang))
    return count


def main():
    wanted = (sys.argv[1] if len(sys.argv) > 1 else "all").lower()
    data = json.load(open(DATA, encoding="utf-8"))
    cards = data.get("cards", [])
    for lang in ("ar", "en"):
        if wanted not in (lang, "all"):
            continue
        shown = [c for c in cards if not c.get("langs") or lang in c["langs"]]
        rebuild(lang, data[lang], shown)


if __name__ == "__main__":
    main()
