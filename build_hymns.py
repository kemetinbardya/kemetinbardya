import json, os, html, io

SITE = "https://kemetinbardya.github.io/kemetinbardya/"
VOICE = {"man": ("راجل", "Man"), "woman": ("ست", "Woman"), "duet": ("دويتو", "Duet")}

def page(lang, items):
    ar = lang == "ar"
    other = "hymns-en.html" if ar else "hymns.html"
    title = "الترانيم" if ar else "Hymns"
    lead = ("كل ترنيمة بتتعمل على الموقع، باسمها ومين بيغنيها ومدتها. المدة كلها دقيقة أو أقل."
            if ar else
            "Every hymn made for this site: its name, who sings it, and how long it runs. Each one is a minute or less.")
    empty = ("لسه مفيش ترنيمة مرفوعة. أول ما تخلص، بتتنزل هنا بملفها الصوتي."
             if ar else
             "No hymn is up yet. Each one lands here with its audio as soon as it is finished.")
    rows = []
    for h in items:
        name = h.get("name_ar" if ar else "name_en") or h.get("name_ar") or h.get("name_en") or ""
        voice = VOICE.get(h.get("voice", ""), ("", ""))[0 if ar else 1]
        dur = h.get("duration") or ""
        src = h.get("src") or ""
        dl = h.get("download") or src
        meta = " · ".join([x for x in (voice, dur) if x])
        rows.append(f"""      <li class="hymn">
        <h3 class="hymn-name">{html.escape(name)}</h3>
        <p class="hymn-meta">{html.escape(meta)}</p>
        <audio class="hymn-audio" controls preload="none" src="{html.escape(src)}"></audio>
        <p class="hymn-dl"><a href="{html.escape(dl)}" download>{"حمّل MP3" if ar else "Download the MP3"}</a></p>
      </li>""")
    body = ('    <ul class="hymn-list">\n' + "\n".join(rows) + "\n    </ul>") if rows else (
        '    <p class="hymn-empty">%s</p>' % html.escape(empty))
    return f"""<!doctype html>
<html lang="{'ar' if ar else 'en'}" dir="{'rtl' if ar else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<title>{title} — KEMET IN BARDYA</title>
<meta name="description" content="{html.escape(lead)}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/fonts.css">
<link rel="stylesheet" href="assets/css/site.css">
<link rel="canonical" href="{SITE}{'hymns.html' if ar else 'hymns-en.html'}">
</head>
<body class="warm" data-lang="{'ar' if ar else 'en'}">
<div class="wrap">
  <nav class="bar">
    <a href="index.html" class="wordmark">KEMET IN BARDYA</a>
    <a href="{'hymns-en.html' if ar else 'hymns.html'}" hreflang="{'en' if ar else 'ar'}">{'English' if ar else 'العربية'}</a>
  </nav>
  <main class="reading">
  <div class="sheet">
    <h1 class="tale-name">{title}</h1>
    <p class="pair-note">{html.escape(lead)}</p>
{body}
  </div>
  </main>
</div>
</body>
</html>
"""

if __name__ == "__main__":
    data = json.load(open("content/hymns.json", encoding="utf-8"))
    items = []
    for h in data.get("hymns", []):
        src = h.get("src") or ""
        if src and not os.path.exists(src):
            continue          # never publish a player that points at a missing file
        items.append(h)
    for lang, path in (("ar", "hymns.html"), ("en", "hymns-en.html")):
        open(path, "w", encoding="utf-8").write(page(lang, items))
        print(path, "hymns:", len(items))
