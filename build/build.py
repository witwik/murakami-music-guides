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
import csv, glob, html, json, os, re, unicodedata, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "build", "data")
SITE = os.path.join(ROOT, "site")
TEMPLATE = open(os.path.join(ROOT, "build", "templates", "page.html"), encoding="utf-8").read()

e = lambda s: html.escape(s or "", quote=True)

def load_json(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default

APPLE = load_json(os.path.join(DATA, "apple.json"), {})
SPOTIFY_IDS = load_json(os.path.join(DATA, "spotify_ids.json"), {})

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

def chips(pairs):
    if not pairs:
        return ""
    many = len(pairs) > 1
    parts = []
    for artist, track in pairs:
        label = f"<b>{e(short(track))}</b> " if many else ""
        parts.append(f'<a class="chip" href="{e(spotify_url(artist, track))}" rel="noopener" target="_blank">{label}Spotify</a>'
                     f'<a class="chip" href="{e(apple_url(artist, track))}" rel="noopener" target="_blank">{label if many else ""}Apple Music</a>')
    return '<div class="play">' + "".join(parts) + "</div>" + players(pairs)

def track_id(artist, track):
    tid = SPOTIFY_IDS.get(f"{artist}|{track}")
    return tid if tid and re.fullmatch(r"[A-Za-z0-9]{22}", tid) else None

def players(pairs):
    """'Play here' links. They all load into the page's one docked player (an iframe named "player"),
    so starting something new replaces whatever was playing. No script needed."""
    out = []
    for artist, track in pairs:
        tid = track_id(artist, track)
        if not tid:
            continue
        label = f"▶ Play here: {short(track)}" if len(pairs) > 1 else "▶ Play here"
        out.append(f'<a class="playhere" href="https://open.spotify.com/embed/track/{tid}" target="player">{e(label)}</a>')
    return '<div class="play">' + "".join(out) + "</div>" if out else ""

PLAYER_V = str(int(os.path.getmtime(os.path.join(SITE, "assets", "player.js"))))

def dock(pid, title):
    """The single docked player. Starts on the whole playlist."""
    return (f'<div class="dock"><iframe name="player" title="Spotify player: {e(title)}" '
            f'src="https://open.spotify.com/embed/playlist/{pid}" allow="encrypted-media; fullscreen; picture-in-picture" '
            'sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation"></iframe></div>'
            f'<script src="../assets/player.js?v={PLAYER_V}"></script>'
            '<script src="https://open.spotify.com/embed/iframe-api/v1" async></script>')

def playlist_id(url):
    m = re.search(r"playlist/([A-Za-z0-9]{22})", url or "")
    return m.group(1) if m else None


RULES = [
    ("Only music the book names", "A track is on a playlist only if the text names a specific song, piece or album. Artists mentioned without a particular work go in each guide's “Named but not on the playlist” section and in a separate Murakami Extras playlist, one well-known track each."),
    ("In the order it appears", "Tracks run in the order the music first turns up in the text, checked against the English editions. Track numbers on these pages match the playlists. A range such as 5–7 is several tracks in a row from the same passage."),
    ("The performer the book names", "Where the text names a performer or a recording, that's the one used. Where it doesn't, the playlist uses a well-known version, and the guide marks it “Stand-in”. A stand-in is also used when the book names a long work, an opera or symphony, without saying which part."),
    ("Albums by their first track", "When a character plays a whole album, the playlist uses its opening track, unless the text says which song was playing."),
    ("Titles that are songs", "A few stories take their titles from songs the text itself never mentions, such as “Drive My Car” and “A Slow Boat to China”. Those songs are included and marked “Title only”."),
    ("Short quotations, no lyrics", "Each entry has one or two sentences from the book for context. Song lyrics are never quoted."),
]

def rules_html(h="h2"):
    items = "".join(f'<li class="t"><div class="num">{i}</div><div class="body"><h3>{e(t)}</h3><p>{e(d)}</p></div></li>' for i, (t, d) in enumerate(RULES, 1))
    return f'<{h}>How the music was chosen</{h}><ol class="tracks">{items}</ol>'

# ---------- pages ----------
def render(page_title, description, content, footer, root):
    return (TEMPLATE.replace("{{page_title}}", e(page_title)).replace("{{description}}", e(description))
            .replace("{{root}}", root).replace("{{footer}}", footer).replace("{{content}}", content))

def cover_html(key, title, cls="cover"):
    path = f"assets/covers/{key}.jpg"
    if os.path.exists(os.path.join(SITE, path)):
        return f'<img class="{cls}" src="../{path}" alt="Cover of {e(title)}" width="400" height="600" loading="lazy">'
    return f'<div class="cover-fallback" aria-hidden="true">{e(title)}</div>'

def book_page(key, g, rows):
    links = match_rows(key, g, rows)
    count = len(rows)
    pid = playlist_id(g.get("spotify"))
    meta = f'{g["year"]} · translated by {e(g["translator"])} · {count} track{"s" if count != 1 else ""}'
    jump = "".join(f'<a href="#s{i}">{e(s["name"])}</a>' for i, s in enumerate(g["sections"])) + '<a href="#named">Named but not on the playlist</a>'
    head = f'''<header class="book"><div class="wrap">
<div>
<p class="kicker">{e(g["kind"])} · a reader's guide to the playlist</p>
<h1>{e(g["title"])}</h1>
<p class="sub">{meta}</p>
<p class="intro">{e(g["intro"])}</p>
<p class="note">Every piece of music the book names, in the order it appears. <a href="../about/">How the music was chosen</a></p>
<div class="btns"><a class="btn" href="{e(g["spotify"])}" rel="noopener" target="_blank">Open the playlist in Spotify</a>{f'<a class="btn alt" href="https://open.spotify.com/embed/playlist/{pid}" target="player">▶ Play the whole playlist here</a>' if pid else ""}</div>
<p class="note">The player sits at the bottom of the page. Press ▶ Play here on any track to play it there.</p>

</div>
<div>{cover_html(key, g["title"])}</div>
</div>
<div class="wrap"><nav class="jump" aria-label="Sections"><div class="scroll">{jump}</div></nav></div>
</header>'''
    body = []
    for i, s in enumerate(g["sections"]):
        items = []
        for t in s["tracks"]:
            tag = '<span class="tag">Stand-in</span>' if t.get("stand") else ""
            by = f' <span class="by">· {e(t["by"])}</span>' if t.get("by") else ""
            where = t.get("where") or ""
            items.append(f'''<li class="t"><div class="num">{e(t["n"])}</div><div class="body">
<h3>{e(t["title"])}{by}{tag}</h3>
{f'<p class="where">{e(where)}</p>' if where else ""}
<p>{e(t["ctx"])}</p>
{f'<blockquote>{e(t["q"])}</blockquote>' if t.get("q") else ""}
{f'<p class="note">{e(t["stand"])}</p>' if isinstance(t.get("stand"), str) else ""}
{chips(links.get(t["n"], []))}
</div></li>''')
        when = f'<p class="when">{e(s["when"])}</p>' if s.get("when") else ""
        alt = ' class="alt"' if i % 2 else ""
        body.append(f'<section id="s{i}"{alt}><div class="wrap"><h2>{e(s["name"])}</h2>{when}<ol class="tracks">{"".join(items)}</ol></div></section>')
    named = []
    for d in g["dropped"]:
        picks = d.get("picks") or ([[d.get("pickArtist") or d["artist"], d["pick"]]] if d.get("pick") else [])
        named.append(f'''<li class="t"><div class="num">♪</div><div class="body">
<h3>{e(d["artist"])}</h3>
<p class="where">{e(d.get("where", ""))}</p>
<p>{e(d["ctx"])}</p>
{f'<blockquote>{e(d["q"])}</blockquote>' if d.get("q") else ""}
{chips([tuple(x) for x in picks]) if len(picks) > 1 else chips_single_named(picks)}
</div></li>''')
    body.append(f'''<section id="named" class="alt"><div class="wrap"><h2>Named but not on the playlist</h2>
<p class="when">Artists the book mentions without naming a song. Each gets one well-known track, collected in the Murakami Extras playlist.</p>
<ol class="tracks">{"".join(named)}</ol>
{f'<p class="note">{e(g["note"])}</p>' if g.get("note") else ""}</div></section>''')
    footer = f'<p>{e(g["title"])} by Haruki Murakami, translated by {e(g["translator"])}. Track numbers follow the order the music appears in the text; a range like 5–7 is several tracks in a row.</p>'
    return render(f'{g["title"]}: music from the text', f'Every piece of music named in {g["title"]} by Haruki Murakami, with where it appears and a line from the book.', '<main id="main">' + head + "".join(body) + "</main>" + (dock(pid, g["title"]) if pid else ""), footer, "../")

def chips_single_named(picks):
    if not picks:
        return ""
    (a, t), = picks
    return ('<div class="play">'
            f'<a class="chip" href="{e(spotify_url(a, t))}" rel="noopener" target="_blank"><b>{e(short(t))}</b> Spotify</a>'
            f'<a class="chip" href="{e(apple_url(a, t))}" rel="noopener" target="_blank">Apple Music</a></div>' + players(picks))

def index_page(books):
    cards = []
    for key, g, n in books:
        img = cover_html(key, g["title"]).replace('src="../', 'src="')
        cards.append(f'<a class="card" href="{g["slug"]}/">{img}<h3>{e(g["title"])}</h3><span>{g["year"]} · {n} tracks</span></a>')
    content = f'''<main id="main"><header class="hero"><div class="wrap">
<p class="kicker">Twenty playlists, twenty reader's guides</p>
<h1>Murakami: Music from the Text</h1>
<p>Haruki Murakami's characters are always listening to something. These guides follow every song, piece and album his novels and story collections name, in the order it turns up, with who hears it, where, and a short line from the book.</p>
</div></header>
<section id="books"><div class="wrap"><h2>The books</h2><div class="grid">{"".join(cards)}</div></div></section>
<section id="rules" class="alt"><div class="wrap">{rules_html()}</div></section></main>'''
    return render("Murakami: Music from the Text", "Reader's guides to the music in Haruki Murakami's novels and stories, with Spotify and Apple Music links.", content, "", "")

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
        books.append((key, g, len(rows)))
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(index_page(books))
    os.makedirs(os.path.join(SITE, "about"), exist_ok=True)
    about = f'<main id="main"><header class="hero"><div class="wrap"><p class="kicker">About these guides</p><h1>How the music was chosen</h1><p>The rules behind every playlist and guide on this site.</p></div></header><section><div class="wrap">{rules_html("h2").split("</h2>",1)[1]}</div></section></main>'
    open(os.path.join(SITE, "about", "index.html"), "w", encoding="utf-8").write(render("How the music was chosen", "The rules used to pick the music for the Murakami playlists.", about, "", "../"))
    print(f"Built {len(books)} book pages + index")

if __name__ == "__main__":
    main()
