#!/usr/bin/env python3
"""Build the Murakami reader's guide site.

Reads:   build/data/guides/NN.json   (one guide per book)
         build/data/tracks/NN_*.tsv  (the playlist rows: cite, artist, track, note)
         build/data/apple.json       (Apple Music lookups, optional)
         build/data/spotify_ids.json (Spotify track IDs, "artist|track": id, optional)
         build/templates/page.html   (the page layout)
Writes:  site/index.html and site/<book-slug>/index.html

Run:     python3 build/build.py
Colours and fonts are in site/assets/theme.css, not here.
"""
import csv, glob, hashlib, html, json, os, re, sys, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "build", "data")
SITE = os.path.join(ROOT, "site")
TEMPLATE = open(os.path.join(ROOT, "build", "templates", "page.html"), encoding="utf-8").read()

e = lambda s: html.escape(s or "", quote=True)

def load_json(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default

APPLE = load_json(os.path.join(DATA, "apple.json"), {})
WHY = {}  # build/data/why.tsv: book, artist, track, one line on why this track (for entries with several)
if os.path.exists(os.path.join(DATA, "why.tsv")):
    for r in csv.reader(open(os.path.join(DATA, "why.tsv"), encoding="utf-8"), delimiter="\t"):
        if len(r) >= 4:
            WHY[(r[0], r[1], r[2])] = r[3]
SPOTIFY_IDS = load_json(os.path.join(DATA, "spotify_ids.json"), {})
# Artists each "Artists and composers mentioned" entry names: named_artists.json (book -> entry heading -> [artist]),
# and their Spotify artist pages: spotify_artists.json (artist -> 22-character Spotify artist ID).
NAMED_ARTISTS = load_json(os.path.join(DATA, "named_artists.json"), {})
SPOTIFY_ARTISTS = load_json(os.path.join(DATA, "spotify_artists.json"), {})
# Artists credited on each playlist recording, read from Spotify: track_artists.json (track ID -> [[name, artist ID]]).
TRACK_ARTISTS = load_json(os.path.join(DATA, "track_artists.json"), {})

# ---------- matching playlist rows to guide entries ----------
STOP = set("the a an of in on and op no major minor bwv k d s i ii iii iv v vi vii viii ix x from with to for my your".split())
def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s)
def toks(s):
    return {w for w in norm(s).split() if w not in STOP and len(w) > 1}

# Rows the automatic matcher can't place (grouped entries with different wording).
OVERRIDES = {
    "05": {t: "28–46" for t in ["Yesterday", "Something", "The Fool on the Hill", "Penny Lane", "Blackbird", "Julia",
                                 "When I'm Sixty-Four", "And I Love Her", "Hey Jude", "Pavane pour une infante défunte",
                                 "Clair de lune", "Close to You", "Raindrops Keep Fallin' on My Head", "Walk On By",
                                 "Wedding Bell Blues", "Sukiyaki", "Blue Velvet", "Greenfields", "Eleanor Rigby"]},
    "09": {"Piano Sonata No. 7 in B-flat Major, Op. 83: III. Precipitato": "3–7"},
    "13": {"Années de pèlerinage, 1ère année, S. 160: IX. Les cloches de Genève": "8"},
    "20": {"Piano Concerto No. 3 in C Minor, Op. 37: I. Allegro con brio": "39–41",
           "Symphony No. 9 in D Minor: I. Feierlich, misterioso": "35"},
}

# Rows found not to be in the text (the playlist thread is removing them).
SKIP = {("06", "Moonglow")}

def match_rows(key, guide, rows):
    entries = [(s["name"], t) for s in guide["sections"] for t in s["tracks"]]
    by_n = {t["n"]: t for _, t in entries}
    out = {t["n"]: [] for _, t in entries}
    for r in rows:
        artist, track = r[1], r[2]
        if (key, track) in SKIP:
            continue
        n = OVERRIDES.get(key, {}).get(track)
        if not n:
            tt, at = toks(track), toks(artist)
            best, n = -1, None
            for sec, t in entries:
                sc = len(tt & toks(t["title"])) * 3 + len(at & (toks(t["by"]) | toks(t["title"]) | toks(sec)))
                if sc > best:
                    best, n = sc, t["n"]
        if n in out:
            out[n].append((artist, track))
    return out

# ---------- links ----------
def apple_url(artist, track):
    hits = APPLE.get(f"{artist}|{track}") or []
    at = toks(artist)
    for h in hits:
        if at & toks(h.get("artistName", "")) or not at:
            return h.get("trackViewUrl")
    return "https://music.apple.com/search?term=" + urllib.parse.quote(f"{artist} {track}")

def spotify_url(artist, track):
    tid = SPOTIFY_IDS.get(f"{artist}|{track}")
    if tid and re.fullmatch(r"[A-Za-z0-9]{22}", tid):
        return f"https://open.spotify.com/track/{tid}"
    return "https://open.spotify.com/search/" + urllib.parse.quote(f"{artist} {track}")

def short(track):
    t = re.sub(r"\s*\(.*?\)|\s*-\s*Live$", "", track)
    return t.split(":")[-1].strip() if len(t) > 38 else t

def chips(pairs, named=False, book=None):
    """Each track: its mini player, then a quiet line of links underneath."""
    if not pairs:
        return ""
    out = []
    for artist, track in pairs:
        tid = track_id(artist, track)
        label = "" if tid or not (named or len(pairs) > 1) else f"<b>{e(short(track))}</b> · "
        links = (f'<p class="links">{label}<a href="{e(spotify_url(artist, track))}" rel="noopener" target="_blank">Open in Spotify</a>'
                 f'<span aria-hidden="true"> · </span><a href="{e(apple_url(artist, track))}" rel="noopener" target="_blank">Apple Music</a></p>')
        player = mini(f"spotify:track:{tid}", f"{artist}, {track}") if tid else ""
        why = WHY.get((book, artist, track)) if len(pairs) > 1 else None
        why = f'<p class="why">{e(why)}</p>' if why else ""
        out.append(f'<div class="listen">{why}{player}{links}</div>')
    return '<div class="play">' + "".join(out) + "</div>"

def track_id(artist, track):
    tid = SPOTIFY_IDS.get(f"{artist}|{track}")
    return tid if tid and re.fullmatch(r"[A-Za-z0-9]{22}", tid) else None

def mini(uri, title, big=False):
    """A slot that player.js turns into a Spotify mini player (Spotify's iFrame API).
    Without JavaScript it stays an ordinary embedded player."""
    kind, sid = uri.split(":")[1:]
    h = 152 if big else 80
    return (f'<div class="mini{" big" if big else ""}" data-uri="{e(uri)}">'
            f'<iframe title="Spotify: {e(title)}" src="https://open.spotify.com/embed/{kind}/{sid}" width="100%" height="{h}" '
            'loading="lazy" allow="autoplay; encrypted-media"></iframe></div>')

def players(pairs):
    """One mini player per track. player.js makes sure only one plays at a time."""
    out = []
    for artist, track in pairs:
        tid = track_id(artist, track)
        if tid:
            out.append(mini(f"spotify:track:{tid}", f"{artist}, {track}"))
    return "".join(out)

NAV_V = hashlib.md5(open(os.path.join(SITE, "assets", "nav.js"), "rb").read()).hexdigest()[:8]
PLAYER_V = str(int(os.path.getmtime(os.path.join(SITE, "assets", "player.js"))))
SCRIPTS = ('<script src="../assets/player.js?v={v}"></script>'
           '<script src="https://open.spotify.com/embed/iframe-api/v1" async></script>')

def playlist_id(url):
    m = re.search(r"playlist/([A-Za-z0-9]{22})", url or "")
    return m.group(1) if m else None


RULES = [
    ("Only music the book names", "A track is on a playlist only if the text names a specific song, piece or album. Artists and composers mentioned without a particular work are listed in each guide's “Artists and composers mentioned” section, with a link to their Spotify page. We don't pick songs for them, so nothing on this site is presented as Murakami's choice unless the text names it."),
    ("In the order it appears", "Tracks run in the order the music first turns up in the text, checked against the English editions. Track numbers on these pages match the playlists. A range such as 5–7 is several tracks in a row from the same passage."),
    ("The performer the book names", "Where the text names a performer or a recording, that's the one used. Where it doesn't, the playlist uses a well-known version, and the guide marks it “Stand-in”. A stand-in is also used when the book names a long work, an opera or symphony, without saying which part."),
    ("Albums by their first track", "When a character plays a whole album, the playlist uses its opening track, unless the text says which song was playing."),
    ("Titles that are songs", "A few stories take their titles from songs the text itself never mentions, such as “Drive My Car” and “A Slow Boat to China”. Those songs are included and marked “Title only”."),
    ("Short quotations, no lyrics", "Each entry has one or two sentences from the book for context. Song lyrics are never quoted."),
]

# Labels for books that discuss particular recordings (Absolutely on Music).
STATUS = {
    "exact": "Exact recording",
    "alt": "Alternative version",
    "open": "No recording named",
    "missing": "Not on Spotify",
    "perf": "Performer named only",
}

def rules_html(h="h2"):
    items = "".join(f'<li class="t"><div class="num">{i}</div><div class="body"><h3>{e(t)}</h3><p>{e(d)}</p></div></li>' for i, (t, d) in enumerate(RULES, 1))
    return f'<{h}>How the music was chosen</{h}><ol class="tracks">{items}</ol>'

# ---------- pages ----------
import hashlib
CSS_V = hashlib.md5(b"".join(open(os.path.join(SITE, "assets", f), "rb").read() for f in ("theme.css", "site.css"))).hexdigest()[:8]

# Top menu, built like the back of a record sleeve: Side A is the book-by-book playlists,
# Side B the mixes drawn from several books, and Liner notes the information pages.
# A new section adds one line to its group here and passes its key as `here` to render()
# on its own page. Empty groups are left out.
NAV = [
    ("Side A", "the playlists, book by book", [
        ("All the book playlists", "#books", "books"),
    ]),
    ("Side B", "mixes from across the books", [
        ("The Jazz Bar", "jazz-bar/", "jazz-bar"),
        ("The Non-Fiction", "non-fiction/", "non-fiction"),
        ("Absolutely on Music", "absolutely-on-music/", "absolutely-on-music"),
        ("Listening while reading", "listening/", "listening"),
    ]),
    ("Liner notes", "", [
        ("Where to get the books", "where-to-get-the-books/", "where"),
        ("Short stories", "short-stories/", "short-stories"),
        ("How the music was chosen", "about/", "about"),
    ]),
]

# The bar across the top (issue #18). Wide screens show "Book guides" and "Liner notes" as small
# drop-down lists with The Jazz Bar and Listening while reading between them; narrow screens fold the
# whole sleeve (NAV) behind "Menu". All are <details>, so they open without script; nav.js only closes
# them on Escape or a click elsewhere. A page that isn't on the site yet is left out of both.
PRIMARY = [
    ("Book guides", [("All the book playlists", "#books", "books"), ("The Non-Fiction", "non-fiction/", "non-fiction"),
                     ("Absolutely on Music", "absolutely-on-music/", "absolutely-on-music"), ("Short stories", "short-stories/", "short-stories")]),
    ("The Jazz Bar", "jazz-bar/", "jazz-bar"),
    ("Listening while reading", "listening/", "listening"),
    ("Liner notes", [("Where to get the books", "where-to-get-the-books/", "where"), ("How the music was chosen", "about/", "about")]),
]
CHEVRON = '<svg class="chev" aria-hidden="true" viewBox="0 0 12 8" width="12" height="8"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>'

def on_site(path):
    return path.startswith("#") or os.path.isdir(os.path.join(SITE, path.split("#")[0]))

def nav_html(root, here):
    def link(label, path, key):
        cur = ' aria-current="page"' if key == here else ""
        return f'<li><a href="{root}{path}"{cur}>{e(label)}</a></li>' if on_site(path) else ""
    groups = "".join(f'<h2>{e(t)}{" · <span>" + e(sub) + "</span>" if sub else ""}</h2><ul>{"".join(link(*i) for i in items)}</ul>'
                     for t, sub, items in NAV if any(on_site(i[1]) for i in items))
    primary = []
    for item in PRIMARY:
        if isinstance(item[1], list):
            label, items = item
            cur = ' class="here"' if any(k == here for _, _, k in items) else ""
            inner = "".join(link(*i) for i in items)
            if inner:
                primary.append(f'<li><details class="drop"><summary{cur}>{e(label)} {CHEVRON}</summary><ul>{inner}</ul></details></li>')
        else:
            primary.append(link(*item))
    return (f'<header class="bar"><div class="wrap">'
            f'<a class="brand" href="{root or "./"}">Murakami<span>: Music from the Text</span></a>'
            f'<nav class="primary" aria-label="Main"><ul>{"".join(primary)}</ul></nav>'
            f'<details class="menu"><summary>Menu {CHEVRON}</summary>'
            f'<nav class="sleeve-back" aria-label="Site"><p class="tl">Track listing</p>{groups}</nav></details>'
            f'</div></header>')

def render(page_title, description, content, footer, root, head_extra="", here=""):
    return (TEMPLATE.replace("{{nav}}", nav_html(root, here)).replace("{{nav_v}}", NAV_V).replace("{{head_extra}}", head_extra).replace("{{page_title}}", e(page_title)).replace("{{description}}", e(description))
            .replace("{{root}}", root).replace("{{footer}}", footer).replace("{{content}}", content).replace("{{v}}", CSS_V))

def cover_html(key, title, cls="cover"):
    path = f"assets/covers/{key}.jpg"
    if os.path.exists(os.path.join(SITE, path)):
        return f'<img class="{cls}" src="../{path}" alt="Cover of {e(title)}" width="400" height="600" loading="lazy">'
    return f'<div class="cover-fallback" aria-hidden="true">{e(title)}</div>'

def series_line(s):
    """A quiet line under the title for books in a series, e.g. the Trilogy of the Rat."""
    if not s:
        return ""
    def link(k):
        o = json.load(open(os.path.join(DATA, "guides", f"{k}.json"), encoding="utf-8"))
        return f'<a href="../{o["slug"]}/">{e(o["title"])}</a>'
    parts = [e(s["line"])]
    if s.get("prev"):
        parts.append("Before: " + ", ".join(link(k) for k in s["prev"]))
    if s.get("next"):
        parts.append("After: " + ", ".join(link(k) for k in s["next"]))
    return f'<p class="series">{" · ".join(parts)}</p>'

def book_page(key, g, rows):
    links = match_rows(key, g, rows)
    am = art.load(DATA, g["slug"])
    A = lambda anchor, eager=False: art.figures(g["slug"], am, anchor, eager=eager)
    count = len(rows)
    pid = playlist_id(g.get("spotify"))
    meta = f'{g["year"]} · translated by {e(g["translator"])} · ' + (e(g["meta"]) if g.get("meta") else f'{count} track{"s" if count != 1 else ""}')
    order_note = g.get("orderNote") or "Every piece of music the book names, in the order it appears."
    named_title = g.get("namedTitle") or "Artists and composers mentioned"
    jump = "".join(f'<a href="#s{i}">{e(s.get("short") or s["name"])}</a>' for i, s in enumerate(g["sections"])) + (f'<a href="#named">{e(named_title)}</a>' if g["dropped"] else "") + ('<a href="#longer">Longer listening</a>' if g.get("longer") else "")
    under = bool(am and any(a.get("under") and a.get("anchor") == "hero" for a in am.get("assets", [])))
    head = f'''<header class="book"><div class="wrap{' has-under' if under else ''}">
<div>
<p class="kicker">{e(g["kicker"]) if g.get("kicker") else e(g["kind"]) + " · a reader's guide to the playlist"}</p>
<h1>{e(g["title"])}</h1>
{series_line(g.get("series"))}
<p class="sub">{meta}</p>
{tabs_html(g) if not g.get("intro") else ""}
{f'<p class="intro">{e(g["intro"])}</p>' if g.get("intro") else ""}
{parts_html(g)}
<p class="note">{e(order_note)} <a href="../about/">How the music was chosen</a></p>
{'<ul class="legend">' + "".join(f'<li><span class="tag tag-{e(k)}">{e(STATUS[k])}</span>{e(v)}</li>' for k, v in g["legend"]) + '</ul>' if g.get("legend") else ""}
{f'<div class="btns"><a class="btn" href="{e(g["spotify"])}" rel="noopener" target="_blank">Open the playlist in Spotify</a>{audiobook_btn(g.get("audiobook"))}</div>' if g.get("spotify") else ""}
{guide_book_note(g.get("audiobook"))}
{mini(f"spotify:playlist:{pid}", "the whole playlist", big=True) if pid else ""}
{f'<p class="note">{e(g.get("playerNote") or "Every track below has its own player. Starting one pauses whatever else was playing.")}</p>' if pid else ""}

</div>
{"" if g.get("noCover") else f'<div class="cover-col">{cover_html(g.get("coverKey") or key, g["title"])}</div>'}
{A("hero", eager=True)}
</div>
{f'<div class="wrap"><nav class="jump" aria-label="Sections"><div class="scroll">{jump}</div></nav></div>' if jump else ""}
</header>'''
    body = []
    for i, s in enumerate(g["sections"]):
        items = []
        for t in s["tracks"]:
            if g.get("compact"):
                items.append(compact_item(t))
                continue
            tag = '<span class="tag">Stand-in</span>' if t.get("stand") else ""
            if t.get("status"):
                tag = f'<span class="tag tag-{e(t["status"])}">{e(STATUS[t["status"]])}</span>'
            by = f' <span class="by">· {linked_by(t, links.get(t["n"], []))}</span>' if t.get("by") else ""
            where = t.get("where") or ""
            items.append(f'''<li class="t"><div class="num">{e(t["n"])}</div><div class="body">
<h3>{e(t["title"])}{by}{tag}</h3>
{f'<p class="where">{e(where)}</p>' if where else ""}
<p>{e(t["ctx"])}</p>
{f'<blockquote>{e(t["q"])}</blockquote>' if t.get("q") else ""}
{f'<p class="note">{e(t["stand"])}</p>' if isinstance(t.get("stand"), str) else ""}
{chips(links.get(t["n"], []), book=key)}{direct(t)}
</div>{A("track:" + t["n"])}</li>''')
        when = f'<p class="when">{e(s["when"])}</p>' if s.get("when") else ""
        alt = ' class="alt"' if i % 2 else ""
        body.append(f'<section id="s{i}"{alt}><div class="wrap"><h2>{e(s["name"])}</h2>{when}{A(f"section:{i}")}<ol class="tracks">{"".join(items)}</ol></div></section>')
    named = []
    for d in g["dropped"]:
        picks = d.get("picks") or ([[d.get("pickArtist") or d["artist"], d["pick"]]] if d.get("pick") else [])
        own = heading_artist(key, d["artist"])
        h3 = (f'<a href="https://open.spotify.com/artist/{own}" rel="noopener" target="_blank">{e(d["artist"])}</a>'
              if own else e(d["artist"]))
        named.append(f'''<li class="t"><div class="num">♪</div><div class="body">
<h3>{h3}</h3>
<p class="where">{e(d.get("where", ""))}</p>
<p>{e(d["ctx"])}</p>
{f'<blockquote>{e(d["q"])}</blockquote>' if d.get("q") else ""}
{"" if own else artist_links(key, d["artist"])}
</div></li>''')
    named_intro = g.get("namedIntro") or "The book names these artists or composers but not a particular work. Follow an artist link to explore their music on Spotify."
    if g["dropped"]: body.append(f'''<section id="named" class="alt"><div class="wrap"><h2>{e(named_title)}</h2>{A("named")}
<p class="when">{e(named_intro)}</p>
<ol class="tracks">{"".join(named)}</ol>
{f'<p class="note">{e(g["note"])}</p>' if g.get("note") else ""}</div></section>''')
    body.append(longer_listening(g.get("longer")))
    footer = f'<p>{e(g["title"])} by {e(g.get("authors") or "Haruki Murakami")}, translated by {e(g["translator"])}. Track numbers follow the order the music appears in the text; a range like 5–7 is several tracks in a row.</p>'
    if am:
        page = head + "".join(body)
        lost = [a["id"] for a in am.get("assets", []) if f'id="art-{g["slug"]}-{a["id"]}"' not in page]
        if lost:
            raise SystemExit(f'{g["slug"]}: art anchored to a place not on the page: {", ".join(lost)}')
    return render(f'{g["title"]}: music from the text', f'Every piece of music named in {g["title"]} by Haruki Murakami, with where it appears and a line from the book.', '<main id="main">' + head + "".join(body) + "</main>" + SCRIPTS.format(v=PLAYER_V), footer, "../",
                  head_extra=(f'<link rel="stylesheet" href="../assets/art/{g["slug"]}/art.css?v={art_css(g["slug"], am)}">' if am else ""),
                  here="absolutely-on-music" if g["slug"].startswith("absolutely-on-music") else g["slug"])

AUDIOBOOK_NOTE = ("Spotify Premium subscribers get 15 hours of audiobook listening a month in Australia "
                  "(other countries vary). Anyone can also buy a single audiobook in Spotify's web player.")

def audiobook_ok(ab):
    return bool(ab) and re.fullmatch(r"https://open\.spotify\.com/show/[A-Za-z0-9]{22}", ab.get("url", "")) is not None

def audiobook_btn(ab):
    """The book's own Spotify audiobook, if it has one: guide JSON "audiobook": {"url": ..., "by": "Read by ..."}."""
    if not audiobook_ok(ab):
        return ""
    return f'<a class="btn ghost" href="{e(ab["url"])}" rel="noopener" target="_blank">Play the audiobook</a>'

def audiobook_line(ab):
    """A small "Audiobook on Spotify" line beside a book that has no guide of its own
    (The Non-Fiction page, Absolutely on Music, the other books on the Short stories page)."""
    if not audiobook_ok(ab):
        return ""
    by = f' · {e(ab["by"])}' if ab.get("by") else ""
    return f'<p class="note"><a href="{e(ab["url"])}" rel="noopener" target="_blank">Audiobook on Spotify</a>{by}</p>'

def guide_book_note(ab):
    """One small line under the buttons on each guide; the detail lives on the Where to get the books page."""
    lead = "The audiobook needs Spotify Premium, or you can buy it. " if audiobook_ok(ab) else ""
    return f'<p class="note">{lead}<a href="../where-to-get-the-books/">Where to get the book</a></p>'

def art_css(slug, m):
    """Write the book's generated art stylesheet; return a cache-busting version."""
    problems = art.check_files(SITE, slug, m)
    if problems:
        raise SystemExit("Missing art files: " + ", ".join(problems))
    d = os.path.join(SITE, "assets", "art", slug)
    os.makedirs(d, exist_ok=True)
    text = art.css(slug, m)
    open(os.path.join(d, "art.css"), "w", encoding="utf-8").write(text)
    import hashlib
    return hashlib.md5(text.encode()).hexdigest()[:8]

def page_art(slug, root="../"):
    """Hero artwork for a page outside the book guides (short stories, where to get the books, about),
    from build/data/art/<slug>.json. Returns (figures, stylesheet link, extra hero class)."""
    am = art.load(DATA, slug)
    if not am:
        return "", "", ""
    figs = art.figures(slug, am, "hero", root=root, eager=True)
    lost = [a["id"] for a in am.get("assets", []) if a.get("anchor") != "hero"]
    if lost:
        raise SystemExit(f"{slug}: only hero art is supported on this page: {', '.join(lost)}")
    return figs, f'<link rel="stylesheet" href="{root}assets/art/{slug}/art.css?v={art_css(slug, am)}">', " has-art"

def tabs_html(g):
    """A row of tabs linking the pages one book is split across (Absolutely on Music)."""
    if not g.get("tabs"):
        return ""
    out = []
    for label, slug, n in g["tabs"]:
        txt = f'{e(label)} <span class="count">{e(str(n))}</span>'
        out.append(f'<li><a aria-current="page" href="../{e(slug)}/">{txt}</a></li>' if slug == g["slug"]
                   else f'<li><a href="../{e(slug)}/">{txt}</a></li>')
    return f'<nav class="tabs" aria-label="Parts of this guide"><ul>{"".join(out)}</ul></nav>'

def parts_html(g):
    """On a split guide's introduction page: one card per part, linking to it."""
    if not g.get("parts"):
        return ""
    cards = "".join(f'<li><a href="../{e(slug)}/"><b>{e(label)}</b> <span class="count">{e(str(n))}</span><span>{e(desc)}</span></a></li>'
                    for label, slug, n, desc in g["parts"])
    return f'<ul class="parts">{cards}</ul>'

def compact_item(t):
    """One line per work, with the context, quote and links folded away (long lists of works with no recording)."""
    where = f'<p class="where">{e(t["where"])}</p>' if t.get("where") else ""
    return f'''<li class="t compact"><div class="num">{e(t["n"])}</div><div class="body">
<details><summary><h3>{e(t["title"])}</h3></summary>
{where}<p>{e(t["ctx"])}</p>
{f'<blockquote>{e(t["q"])}</blockquote>' if t.get("q") else ""}
{f'<p class="note">{e(t["stand"])}</p>' if isinstance(t.get("stand"), str) else ""}{direct(t)}
</details></div></li>'''

def direct(t):
    """Entries that carry their own player and links (Absolutely on Music) instead of playlist-matched rows."""
    if not (t.get("sid") or t.get("links")):
        return ""
    sid = t.get("sid")
    player = mini(f"spotify:track:{sid}", t["title"]) if sid and re.fullmatch(r"[A-Za-z0-9]{22}", sid) else ""
    lead = f'{e(t["linksLabel"])} ' if t.get("linksLabel") else ""
    links = '<span aria-hidden="true"> · </span>'.join(f'<a href="{e(u)}" rel="noopener" target="_blank">{e(l)}</a>' for l, u in t.get("links", []))
    return f'<div class="play"><div class="listen">{player}<p class="links">{lead}{links}</p></div></div>'

def artist_links(book, heading):
    """A quiet line linking each artist the entry names to their Spotify artist page."""
    found = [(a, SPOTIFY_ARTISTS.get(a)) for a in NAMED_ARTISTS.get(book, {}).get(heading, [])]
    found = [(a, i) for a, i in found if i and re.fullmatch(r"[A-Za-z0-9]{22}", i)]
    if not found:
        return ""
    sep = '<span aria-hidden="true"> · </span>'
    links = sep.join(f'<a href="https://open.spotify.com/artist/{i}" rel="noopener" target="_blank">{e(a)}</a>' for a, i in found)
    label = "Artist on Spotify" if len(found) == 1 else "Artists on Spotify"
    return f'<p class="links artists"><b>{label}:</b> {links}</p>'

def _norm(s):
    import unicodedata
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("&", "and"))

def heading_artist(book, heading):
    """When an entry names one artist and its heading is that artist, the heading itself links to them."""
    arts = NAMED_ARTISTS.get(book, {}).get(heading, [])
    if len(arts) != 1:
        return None
    i = SPOTIFY_ARTISTS.get(arts[0])
    if not (i and re.fullmatch(r"[A-Za-z0-9]{22}", i)):
        return None
    h, a = _norm(heading), _norm(arts[0])
    same = h == a or (" " not in heading.strip() and a.endswith(h))
    return i if same else None

# Spotify credits written differently from the guides (orchestras in German, "Sir", band suffixes).
CREDIT_ALIASES = {"Wiener Philharmoniker": "Vienna Philharmonic", "Berliner Philharmoniker": "Berlin Philharmonic",
                  "Wiener Konzerthausquartett": "Vienna Konzerthaus Quartet", "Debbie Harry": "Deborah Harry",
                  "Royal Concertgebouw Orchestra": "Concertgebouw Orchestra"}

def credit_aliases(name):
    """Other ways the guides write a Spotify-credited name: the alias above, or the name without
    "Sir" or a band suffix ("Percy Faith & His Orchestra" -> "Percy Faith"), or a performer's surname alone."""
    out = [CREDIT_ALIASES[name]] if name in CREDIT_ALIASES else []
    core = re.sub(r"^Sir |\s+(?:&|and) His Orchestra$|\s+(?:Quartet|Trio|Quintet)$", "", name)
    if core != name:
        out.append(core)
    words = core.split()
    if 2 <= len(words) <= 3 and "," not in core and words[-1][0].isupper() and not re.search(r"Orchestra|Philharmoni|Symphon|Choir|Chorus|Ensemble|Band|Singers|Kinen", core):
        out.append(words[-1])
    return out

def linked_by(t, pairs):
    """The performer line of a track, with each name Spotify credits on its recording linked to their artist page.
    Only exact name matches are linked; anything else stays plain text."""
    by = t["by"]
    credited = {}
    for tid in [track_id(a, tr) for a, tr in pairs] + [t.get("sid")]:
        for name, aid in TRACK_ARTISTS.get(tid or "", []):
            if re.fullmatch(r"[A-Za-z0-9]{22}", aid):
                credited.setdefault(name, aid)
    for name, aid in list(credited.items()):
        for alt in credit_aliases(name):
            credited.setdefault(alt, aid)
    spans = []
    for name in sorted(credited, key=len, reverse=True):
        for m in re.finditer(r"(?<![\w])" + re.escape(name) + r"(?![\w])", by, flags=re.I):
            if not any(m.start() < b and a < m.end() for a, b, _ in spans):
                spans.append((m.start(), m.end(), credited[name]))
    out, pos = [], 0
    for a, b, aid in sorted(spans):
        out.append(e(by[pos:a]))
        out.append(f'<a href="https://open.spotify.com/artist/{aid}" rel="noopener" target="_blank">{e(by[a:b])}</a>')
        pos = b
    out.append(e(by[pos:]))
    return "".join(out)

def chips_single_named(picks):
    return chips(picks, named=True)

WORDS = {20: "twenty", 21: "twenty-one", 22: "twenty-two"}

# Home page banner: a full-width drawing beside the title on wide screens, and below it on phones.
# Ken's approved final artwork (issue #18, handover branch commit b1fb034): an imagined scene, newly
# drawn from a written brief, not the 1980 BRUTUS photograph.
BANNER = {"src": "assets/art/homepage/peter-cat-live-jazz-banner.webp", "width": 2172, "height": 724,
          "alt": "An imagined coloured-pencil drawing of a small Tokyo jazz bar: a piano trio plays in front of blue "
                 "curtains, a bartender polishes a glass, and a young man sits at the counter with a notebook and a whisky."}

def banner_html():
    b = BANNER
    if not os.path.exists(os.path.join(SITE, b["src"])):
        raise SystemExit(f"Missing home page banner: {b['src']}")
    return (f'<div class="banner-art"><img src="{b["src"]}" alt="{e(b["alt"])}" width="{b["width"]}" height="{b["height"]}" '
            f'decoding="async" fetchpriority="high"></div>')

def nonfiction_cards():
    """Home page cards for the non-fiction books on The Non-Fiction page, each linking to its section there."""
    path = os.path.join(DATA, "mixes", "non-fiction.json")
    if not os.path.isdir(os.path.join(SITE, "non-fiction")) or not os.path.exists(path):
        return []
    m = json.load(open(path, encoding="utf-8"))
    order = []
    for t in m["tracks"]:
        if t["sec"] not in order:
            order.append(t["sec"])
    out = []
    for s in m.get("sections", []):
        if s["name"] not in order:
            continue
        i, n = order.index(s["name"]), sum(1 for t in m["tracks"] if t["sec"] == s["name"])
        yr = re.search(r"English (\d{4})", s.get("year", "")) or re.search(r"\d{4}", s.get("year", ""))
        yr = yr.group(1) if yr and yr.groups() else (yr.group(0) if yr else "")
        cpath = f'assets/covers/{s.get("cover", "")}.jpg'
        img = (f'<img class="cover" src="{e(cpath)}" alt="Cover of {e(s["name"])}" width="400" height="600" loading="lazy">'
               if s.get("cover") and os.path.exists(os.path.join(SITE, cpath)) else f'<div class="cover-fallback" aria-hidden="true">{e(s["name"])}</div>')
        out.append((s["name"], f'<li><a class="pl" href="non-fiction/#s{i}"><span class="rec">{img}</span>'
                                   f'<span class="pt"><b>{e(s["name"])}</b><small>Playlist · {n} tracks · {e(yr)}</small></span></a></li>'))
    return out

# Side A on the home page: three groups, each A to Z (ignoring a leading "The", "A" or "An").
HOME_GROUPS = [("novels", "Novels"), ("stories", "Short story collections"), ("nonfiction", "Non-fiction")]

def home_group(g):
    if g.get("nonFiction"):
        return "nonfiction"
    return "stories" if g.get("kind") == "Story collection" else "novels"

def index_page(books):
    groups = {k: [] for k, _ in HOME_GROUPS}
    groups["nonfiction"] = [(sort_title(t), c) for t, c in nonfiction_cards()]
    for key, g, n in books:
        img = cover_html(key, g["title"]).replace('src="../', 'src="')
        groups[home_group(g)].append((sort_title(g["title"]), f'<li><a class="pl" href="{g["slug"]}/"><span class="rec">{img}</span>'
                f'<span class="pt"><b>{e(g["title"])}</b><small>Playlist · {e(n)} · {g["year"]}</small></span></a></li>'))
    notes = {"stories": '<p class="note">Looking for one short story? <a href="short-stories/">Every story, and the book it\'s in</a></p>',
             "nonfiction": '<p class="note">The running, writing and T-shirt books share one page: <a href="non-fiction/">The Non-Fiction</a></p>'}
    cards_html = "".join(f'<h3 class="pls-head" id="{k}">{e(label)}</h3><ol class="pls">{"".join(c for _, c in sorted(groups[k]))}</ol>{notes.get(k, "")}'
                         for k, label in HOME_GROUPS if groups[k])
    content = f'''<main id="main"><header class="hero banner"><div class="wrap"><div class="copy">
<p class="kicker">Playlists and reader's guides</p>
<h1>Murakami: Music from the Text</h1>
<p>Haruki Murakami and his characters are always listening to something. These guides cover all of his fiction translated into English, most of his short stories, and his non-fiction. They follow every song, piece and album each book names, in the order it turns up, with who hears it, where, and a short line from the book.</p>
<div class="btns"><a class="btn" href="#books">Explore the book playlists</a><a class="btn ghost" href="jazz-bar/">Visit The Jazz Bar</a></div>
</div></div>
{banner_html()}</header>
<section id="books"><div class="wrap"><p class="kicker">Side A</p><h2>The playlists, book by book</h2>{cards_html}</div></section>
<section id="mixes" class="alt"><div class="wrap"><p class="kicker">Side B</p><h2>Mixes from across the books</h2><p><b>The Jazz Bar.</b> Not one book but all of them: thirty jazz records from across Murakami's fiction, played as a night at the bar. <a href="jazz-bar/">Go to The Jazz Bar</a></p>
<p><b>The Non-Fiction.</b> The music in his books about running, writing and T-shirts, book by book. <a href="non-fiction/">Go to The Non-Fiction</a></p>
<p><b>Listening while reading.</b> Two long playlists, jazz and solo piano, to leave on while you read. Many of the tracks come from the books, and the rest fit the mood. <a href="listening/">Go to Listening while reading</a></p></div></section>
<section id="rules"><div class="wrap">{rules_html()}</div></section></main>'''
    return render("Murakami: Music from the Text", "Reader's guides to the music in Haruki Murakami's English-translated fiction, most of his short stories and his non-fiction, with Spotify and Apple Music links.", content, "", "")


# ---------- mixes (playlists drawn from across the books) ----------
# All page text lives in build/data/mixes/<slug>.json. Optional keys: kicker, sub ({n} = track count),
# intro (list of paragraphs, may hold links), note, when ({section: line}), sections (list of
# {name, short, intro, cover, year} for a book-by-book mix), left_out ({section: [names]}),
# little (books with little or no music: [{title, year, text}]), jump_extra ([{id, label}]),
# extra (closing sections: [{id, title, html}]), footer, page_title, description.
def mix_page(m):
    am = art.load(DATA, m["slug"])
    A = lambda anchor, eager=False: art.figures(m["slug"], am, anchor, eager=eager)
    secs = []
    for t in m["tracks"]:
        if not secs or secs[-1][0] != t["sec"]:
            secs.append((t["sec"], []))
        secs[-1][1].append(t)
    meta = {s["name"]: s for s in m.get("sections", [])}
    when = m.get("when", {})
    pid = playlist_id(m.get("spotify"))
    btn = (f'<div class="btns"><a class="btn" href="{e(m["spotify"])}" rel="noopener" target="_blank">Open the playlist in Spotify</a></div>'
           + mini(f"spotify:playlist:{pid}", "the whole playlist", big=True)) if pid else ""
    jump = "".join(f'<a href="#s{i}">{e(meta.get(n, {}).get("short", n))}</a>' for i, (n, _) in enumerate(secs))
    if m.get("little"):
        jump += '<a href="#little">' + e(m.get("little_short", "Little or no music")) + "</a>"
    jump += "".join(f'<a href="#{e(x["id"])}">{e(x["label"])}</a>' for x in m.get("jump_extra", []))
    def live(p):  # a link to a page not on the site yet (e.g. a guide still in review) shows as plain text
        return re.sub(r'<a href="\.\./([\w-]+)/">(.*?)</a>', lambda x: x.group(0) if os.path.isdir(os.path.join(SITE, x.group(1))) else x.group(2), p)
    intro = "\n".join(f'<p class="intro">{live(p)}</p>' for p in m.get("intro", []))  # trusted repo data
    note = f'<p class="note">{e(m["note"])}</p>' if m.get("note") else ""
    head = f"""<header class="book mix"><div class="wrap"><div>
<p class="kicker">{e(m.get("kicker", "A mix from across the books"))}</p>
<h1>{e(m["title"])}</h1>
<p class="sub">{e(m.get("sub", "{n} tracks").replace("{n}", str(len(m["tracks"]))))}</p>
{intro}
{note}
{btn}
</div>
{A("hero", eager=True)}
</div>
<div class="wrap"><nav class="jump" aria-label="Sections"><div class="scroll">{jump}</div></nav></div>
</header>"""
    body = []
    for i, (name, tracks) in enumerate(secs):
        items = []
        for t in tracks:
            tag = f'<span class="tag">{e(t["tag"])}</span>' if t.get("tag") else ""
            book = (f'From <a href="../{e(t["slug"])}/">{e(t["book"])}</a>, {e(t["where"])}' if t.get("slug") else e(t["where"]))
            also = f'<p class="note">{e(t["also"])}</p>' if t.get("also") else ""
            pij = '<b>In Portrait in Jazz.</b> ' if t.get("pij") and t.get("about") else ""
            about = f'<p class="about"><span>About the player</span>{pij}{e(t["about"])}</p>' if t.get("about") else ""
            items.append(f"""<li class="t"><div class="num">{e(t["n"])}</div><div class="body">
<h3>{e(t.get("display") or t["title"])} <span class="by">· {e(t["by"])}</span>{tag}</h3>
<p class="where">{book}</p>
<p>{e(t["ctx"])}</p>
{f'<blockquote>{e(t["q"])}</blockquote>' if t.get("q") else ""}
{f'<p class="note">{e(t["note"])}</p>' if t.get("note") else ""}{also}{about}
{chips([(t["artist"], t["title"])])}
</div>{A("track:" + t["n"])}</li>""")
        alt = ' class="alt"' if i % 2 else ""
        sm = meta.get(name)
        if sm:
            cpath = os.path.join(SITE, "assets", "covers", f'{sm.get("cover", "")}.jpg')
            cover = (f'<img class="cover" src="../assets/covers/{e(sm["cover"])}.jpg" alt="Cover of {e(name)}" width="400" height="600" loading="lazy">'
                     if sm.get("cover") and os.path.exists(cpath) else "")
            year = f'<p class="when">{e(sm["year"])} · {len(tracks)} tracks</p>' if sm.get("year") else ""
            left = m.get("left_out", {}).get(name)
            left = f'<p class="note"><b>Named but not on the playlist:</b> {e("; ".join(left))}.</p>' if left else ""
            top = f'<div class="sechead">{cover}<div><h2>{e(name)}</h2>{year}<p>{e(sm.get("intro", ""))}</p>{audiobook_line(sm.get("audiobook"))}{left}</div></div>'
        else:
            top = f'<h2>{e(name)}</h2><p class="when">{e(when.get(name, ""))}</p>'
        body.append(f'<section id="s{i}"{alt}><div class="wrap">{top}{A(f"section:{i}")}<ol class="tracks">{"".join(items)}</ol></div></section>')
    k = len(secs)
    if m.get("little"):
        alt = ' class="alt"' if k % 2 else ""
        items = "".join(f'<li class="t"><div class="num">♪</div><div class="body"><h3>{e(b["title"])} <span class="by">· {e(b["year"])}</span></h3><p>{e(b["text"])}</p>{audiobook_line(b.get("audiobook"))}</div></li>'
                        for b in m["little"])
        lead = f'<p>{e(m["little_intro"])}</p>' if m.get("little_intro") else ""
        body.append(f'<section id="little"{alt}><div class="wrap"><h2>{e(m.get("little_title", "Little or no music"))}</h2>{lead}{A("little")}<ol class="tracks">{items}</ol></div></section>')
        k += 1
    for x in m.get("extra", []):
        alt = ' class="alt"' if x.get("alt", k % 2) else ""
        body.append(f'<section id="{e(x["id"])}"{alt}><div class="wrap"><h2>{e(x["title"])}</h2>{A(x["id"])}{x["html"]}</div></section>')
        k += 1
    if am:
        page = head + "".join(body)
        lost = [a["id"] for a in am.get("assets", []) if f'id="art-{m["slug"]}-{a["id"]}"' not in page]
        if lost:
            raise SystemExit(f'{m["slug"]}: art anchored to a place not on the page: {", ".join(lost)}')
    footer = f'<p>{e(m["footer"])}</p>' if m.get("footer") else ""
    return render(m.get("page_title", m["title"]), m.get("description", ""),
                  '<main id="main">' + head + "".join(body) + "</main>" + SCRIPTS.format(v=PLAYER_V), footer, "../",
                  head_extra=(f'<link rel="stylesheet" href="../assets/art/{m["slug"]}/art.css?v={art_css(m["slug"], am)}">' if am else ""), here=m["slug"])

# ---------- listening while reading (long background playlists, not from the text) ----------
LISTENING = load_json(os.path.join(DATA, "listening.json"), {})

def listening_section(p, sid, alt=False):
    """One long playlist: what it covers, a few example tracks with players, and the whole playlist.
    Used on the Listening while reading page and in a guide's "Longer listening" section."""
    pid = playlist_id(p["url"])
    ex = "".join(f'<li><h4>{e(t)} <span class="by">· {e(a)}</span></h4><p class="note">{e(w)}</p>{mini(f"spotify:track:{tid}", f"{a}, {t}")}</li>'
                 for tid, a, t, w in p["examples"])
    return f"""<section id="{sid}"{' class="alt"' if alt else ""}><div class="wrap">
<h2>{e(p["name"])}</h2>
<p class="sub">Spotify playlist · {p["tracks"]} tracks · {e(p["length"])}</p>
<p class="when">{e(p["mood"])}</p>
{"".join(f"<p>{e(d)}</p>" for d in p["desc"])}
<h3>A few of the tracks</h3><ul class="examples">{ex}</ul>
<div class="btns"><a class="btn" href="{e(p["url"])}" rel="noopener" target="_blank">Open the whole playlist in Spotify</a></div>
{mini(f"spotify:playlist:{pid}", p["name"], big=True) if pid else ""}
</div></section>"""

def longer_listening(keys, root="../"):
    """A guide's "Longer listening" block: long playlists drawn mostly from that book."""
    if not keys:
        return ""
    intro = ('<section id="longer"><div class="wrap"><h2>Longer listening</h2>'
             '<p>Two longer playlists draw almost entirely on this book. They play whole works where the conversations '
             'stop at a movement, and they fill in recordings the book doesn’t name. They are listening companions, '
             f'not part of the guide. <a href="{root}listening/">More playlists for listening while you read</a></p></div></section>')
    return intro + "".join(listening_section(LISTENING["playlists"][k], f"longer-{k}", alt=not i % 2) for i, k in enumerate(keys))

def listening_page(L):
    secs = [listening_section(L["playlists"][k], k, alt=bool(i % 2)) for i, k in enumerate(L["page"])]
    figs, css_link, cls = page_art(L["slug"])
    head = f"""<header class="hero{cls}"><div class="wrap">
<p class="kicker">Background music, partly from the books</p>
<h1>{e(L["title"])}</h1>
{"".join(f'<p>{e(t)}</p>' for t in L["intro"][:-1])}
<p>{e(L["intro"][-1])} <a href="../absolutely-on-music/#longer">Go to them</a></p>
{figs}</div></header>"""
    return render(L["title"], "Long Murakami playlists, jazz and solo piano, to play in the background while you read.",
                  '<main id="main">' + head + "".join(secs) + "</main>" + SCRIPTS.format(v=PLAYER_V), "", "../", head_extra=css_link, here=L["slug"])

DYMOCKS = "https://www.dymocks.com.au/authors/haruki-murakami"
TGBC = "https://www.toughguybookclub.com/"
TGBC_FIND = "https://www.toughguybookclub.com/find_us"
TGBC_BOOKS = "https://www.toughguybookclub.com/books"

def where_page(books):
    figs, css_link, cls = page_art("where-to-get-the-books")
    content = f'''<main id="main"><header class="hero{cls}"><div class="wrap">
<p class="kicker">The books</p>
<h1>Where to get the books</h1>
<p>Where I'd buy them, and where else to look. No link on this site earns anyone a commission.</p>
{figs}</div></header>
<section><div class="wrap prose">
<h2>In Australia: Dymocks</h2>
<p>You know the big online sellers, and the big chains. You don't need me to point you to them. If you're in Australia, I'd rather send you to Dymocks.</p>
<p>William Dymock opened his first bookshop on Pitt Street in Sydney in 1879. When he died in 1900 it passed to his sister Marjory and her husband John Forsyth, and the Forsyth family has run it ever since. It's still privately owned and Australian, and since 1986 many of its shops have been run by local franchise owners. Since 2000 it has also run a children's charity, now Dymocks Children's Charities, that gets books to kids who need them.</p>
<p>It ships anywhere in the country. It's also where my book club buys its books: I'm a member of the <a href="{TGBC}" rel="noopener" target="_blank">Tough Guy Book Club</a>, a network of men's book clubs that meet in local pubs (<a href="{TGBC_FIND}" rel="noopener" target="_blank">find a chapter</a>). The club has no part in this site; it's my own project.</p>
<div class="btns"><a class="btn" href="{DYMOCKS}" rel="noopener" target="_blank">Murakami at Dymocks</a></div>
<h2>Anywhere else</h2>
<p>Murakami is easy to find. Any good bookshop will have him, second-hand shops usually do, and so does your local library.</p>
<h2>Audiobooks</h2>
<p>Most of the books are audiobooks on Spotify. Wherever this site talks about a book that has one, there's an audiobook link right beside it: on each book's playlist page, on The Non-Fiction page, and in the short stories index. {e(AUDIOBOOK_NOTE)}</p>
</div></section></main>'''
    return render("Where to get the books", "Where to buy or borrow Haruki Murakami's books, and the audiobooks.", content, "", "../", head_extra=css_link, here="where")

# ---------- short stories page ----------
# Other English books that reprint stories from the five collections (codes used in build/data/stories.tsv).
ALSO_IN_BOOKS = {
    "birthday": ("Birthday Stories", "2004", "an anthology Murakami chose and translated, with one story of his own"),
    "desire": ("Desire", "2017", "a Vintage Minis selection of five stories"),
    "bgirl": ("Birthday Girl", "2019", "the story on its own"),
    "frog": ("Super-Frog Saves Tokyo", "2025", "the story on its own, illustrated"),
    "manga1": ("Manga Stories 1", "2023", "Haruki Murakami Manga Stories, comic adaptations"),
    "manga2": ("Manga Stories 2", "2024", "the second volume of comic adaptations"),
    "manga3": ("Manga Stories 3", "", "the third volume of comic adaptations"),
}
# Spotify audiobooks for those books, where Spotify has one: code -> {"url": ..., "by": ...}
ALSO_AUDIOBOOK = {
    "frog": {"url": "https://open.spotify.com/show/5acLhX4zaUFlFMBXNCjXOk", "by": "Read by Sadao Ueda."},
}
SOLO_LABEL = {"bgirl": "a book of its own (2019)", "frog": "an illustrated book of its own (2025)"}
ARTICLES = re.compile(r'^(the|a|an)\s+', re.I)

def sort_title(t):
    return ARTICLES.sub("", norm(t).strip()).strip()

def story_links(key, g, title):
    """Where a story sits on its book's guide: its own section, the 'named' list, or just the guide."""
    nt = sort_title(title)
    for i, s in enumerate(g["sections"]):
        ns = sort_title(s["name"])
        if ns == nt or nt.startswith(ns) or ns.startswith(nt):
            n = len(s["tracks"])
            return f"#s{i}", f"{n} track{'s' if n != 1 else ''}" if n else ""
    for d in g.get("dropped") or []:
        nd = sort_title(d.get("where", ""))
        if nd and (nd == nt or nt.startswith(nd)):
            return "#named", "artists mentioned, no song named"
    return "", ""

def stories_page(books):
    guides = {key: g for key, g, n in books}
    rows = [r for r in csv.reader(open(os.path.join(DATA, "stories.tsv"), encoding="utf-8"), delimiter="\t")
            if r and not r[0].startswith("#") and r[0] != "book"]
    stories = []
    for i, r in enumerate(rows):
        key, title = r[0], r[1]
        also = [a for a in (r[2] if len(r) > 2 else "").split(";") if a]
        g = guides[key]
        anchor, music = story_links(key, g, title)
        stories.append(dict(i=i, key=key, title=title, also=also, g=g, anchor=anchor, music=music))

    def item(s, show_book=True):
        g = s["g"]
        bits = []
        if show_book:
            bits.append(f'<a href="../{g["slug"]}/{s["anchor"]}"><i>{e(g["title"])}</i></a>')
        elif s["anchor"]:
            bits.append(f'<a href="../{g["slug"]}/{s["anchor"]}">{e(s["music"])}</a>')
        if show_book and s["music"]:
            bits.append(e(s["music"]))
        line = " · ".join(bits)
        also = ""
        if s["also"]:
            names = [SOLO_LABEL[a] if a in SOLO_LABEL else f'<i>{e(ALSO_IN_BOOKS[a][0])}</i>' for a in s["also"]]
            also = '<p class="also">Also in ' + ", ".join(names) + "</p>"
        return f'<li><h3>{e(s["title"])}</h3>{f"<p>{line}</p>" if line else ""}{also}</li>'

    # A to Z, with a letter heading per group
    az, letter = [], None
    for s in sorted(stories, key=lambda s: sort_title(s["title"])):
        L = sort_title(s["title"])[:1].upper()
        L = L if L.isalpha() else "#"
        if L != letter:
            if letter is not None:
                az.append("</ul>")
            az.append(f'<h2 class="letter">{L}</h2><ul class="stories">')
            letter = L
        az.append(item(s))
    az.append("</ul>")

    # By book, oldest first, stories in book order
    bybook = []
    for key in sorted({s["key"] for s in stories}, key=lambda k: (guides[k]["year"], k)):
        g = guides[key]
        pl = f' · <a href="{e(g["spotify"])}" rel="noopener" target="_blank">Spotify playlist</a>' if g.get("spotify") else ""
        mine = [s for s in stories if s["key"] == key]
        bybook.append(f'<h2 class="letter"><a href="../{g["slug"]}/"><i>{e(g["title"])}</i></a></h2>'
                      f'<p class="sub">{g["year"]} · {len(mine)} stories · <a href="../{g["slug"]}/">Guide</a>{pl}</p>'
                      f'<ul class="stories">{"".join(item(s, show_book=False) for s in mine)}</ul>')

    def ab_link(code):
        ab = ALSO_AUDIOBOOK.get(code)
        return f' · <a href="{e(ab["url"])}" rel="noopener" target="_blank">Audiobook on Spotify</a>' if audiobook_ok(ab) else ""
    key_items = "".join(f'<li><i>{e(t)}</i>{f" ({y})" if y else ""}: {e(d)}{ab_link(c)}</li>' for c, (t, y, d) in ALSO_IN_BOOKS.items())
    shared = sum(1 for s in stories if s["also"])
    figs, css_link, cls = page_art("short-stories")
    content = f'''<main id="main"><header class="hero{cls}"><div class="wrap">
<p class="kicker">The short stories</p>
<h1>Every story, and where to find it</h1>
<p>All {len(stories)} stories from Murakami's five English story collections, with the book each one is in and a link to its music. The five collections never share a story, but {shared} of them turn up again in other books.</p>
{figs}</div></header>
<section><div class="wrap">
<div class="sorter">
<input type="radio" name="order" id="by-az" checked><label for="by-az">A to Z</label>
<input type="radio" name="order" id="by-book"><label for="by-book">By book</label>
<div class="view az">{"".join(az)}</div>
<div class="view bybook">{"".join(bybook)}</div>
</div>
</div></section>
<section class="alt"><div class="wrap prose">
<h2>The other books</h2>
<p>These books reprint stories from the five collections. They aren't guides on this site.</p>
<ul class="other">{key_items}</ul>
<p class="note">"A Shinagawa Monkey" and "Confessions of a Shinagawa Monkey" are two different stories: the second is a sequel.</p>
</div></section></main>'''
    return render("Murakami's short stories: every story and where to find it",
                  "All 62 stories in Haruki Murakami's five English story collections, A to Z or by book, with links to the music in each.",
                  content, "", "../", head_extra=css_link, here="short-stories")

def main():
    books = []
    for path in sorted(glob.glob(os.path.join(DATA, "guides", "*.json"))):
        key = os.path.basename(path)[:2]
        g = json.load(open(path, encoding="utf-8"))
        tsv = glob.glob(os.path.join(DATA, "tracks", f"{key}_*.tsv"))
        rows = [r for r in csv.reader(open(tsv[0], encoding="utf-8"), delimiter="\t") if len(r) >= 3] if tsv else []
        rows = [r for r in rows if (key, r[2]) not in SKIP]
        out = os.path.join(SITE, g["slug"])
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(book_page(key, g, rows))
        if not g.get("hidden"):
            books.append((key, g, g.get("cardMeta") or f"{len(rows)} tracks"))
    for path in sorted(glob.glob(os.path.join(DATA, "mixes", "*.json"))):
        m = json.load(open(path, encoding="utf-8"))
        os.makedirs(os.path.join(SITE, m["slug"]), exist_ok=True)
        open(os.path.join(SITE, m["slug"], "index.html"), "w", encoding="utf-8").write(mix_page(m))
    L = LISTENING
    os.makedirs(os.path.join(SITE, L["slug"]), exist_ok=True)
    open(os.path.join(SITE, L["slug"], "index.html"), "w", encoding="utf-8").write(listening_page(L))
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(index_page(books))
    os.makedirs(os.path.join(SITE, "where-to-get-the-books"), exist_ok=True)
    open(os.path.join(SITE, "where-to-get-the-books", "index.html"), "w", encoding="utf-8").write(where_page(books))
    os.makedirs(os.path.join(SITE, "short-stories"), exist_ok=True)
    open(os.path.join(SITE, "short-stories", "index.html"), "w", encoding="utf-8").write(stories_page(books))
    os.makedirs(os.path.join(SITE, "about"), exist_ok=True)
    figs, css_link, cls = page_art("about")
    about = f'<main id="main"><header class="hero{cls}"><div class="wrap"><p class="kicker">About these guides</p><h1>How the music was chosen</h1><p>The rules behind every playlist and guide on this site, which covers all of Haruki Murakami’s fiction translated into English, most of his short stories, and his non-fiction.</p>{figs}</div></header><section><div class="wrap">{rules_html("h2").split("</h2>",1)[1]}</div></section></main>'
    open(os.path.join(SITE, "about", "index.html"), "w", encoding="utf-8").write(render("How the music was chosen", "The rules used to pick the music for the Murakami playlists.", about, "", "../", head_extra=css_link, here="about"))
    print(f"Built {len(books)} book pages + index")

if __name__ == "__main__":
    main()
