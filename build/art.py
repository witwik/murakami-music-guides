"""Book illustrations: data-driven placement of decorative artwork.

One manifest per book: build/data/art/<slug>.json. Images live in site/assets/art/<slug>/.
A book with no manifest renders exactly as before.

Manifest format (all sizes in CSS px):

{
  "assets": [
    {
      "id": "hokkaido",                 # unique within the book; letters, digits, hyphens
      "src": "hokkaido.webp",           # file in site/assets/art/<slug>/
      "width": 1600, "height": 800,     # intrinsic size of src (reserves space, avoids layout shift)
      "mobileSrc": "hokkaido-m.webp",   # optional smaller file for narrow screens
      "anchor": "hero",                 # hero | section:<index> | track:<number as shown, e.g. 5 or 1–4> | named
      "desktop": {                      # optional: margin placement on wide screens (omit = not shown there)
        "side": "left",                 # left | right
        "width": 160,                   # rendered width (the minimum, when maxWidth is set)
        "maxWidth": 300,                # optional: grow with the free margin up to this width
        "top": 0,                       # offset from the top of the anchor
        "opacity": 0.6
      },
      "mobile": {                       # optional: inline vignette when the margins are too narrow (omit = hidden)
        "height": 120,
        "align": "center",              # left | center | right
        "opacity": 0.7
      },
      "provenance": "who made it, how, and when"
    }
  ]
}

Rules this module enforces: artwork is decorative (empty alt, aria-hidden, no pointer events),
never sits on top of the reading column, and each margin image only appears once the
viewport is wide enough for it to fit beside the 1040px column.
"""
import json, os, re, html

COLUMN = 1040      # .wrap max-width in site.css
PAD = 40           # .wrap horizontal padding at wide sizes
GUTTER = 28        # space between the column and margin art
SCROLLBAR = 16     # media queries and vw include a desktop scrollbar; keep art clear of it
ID_RE = re.compile(r"^[a-z0-9-]+$")

def e(s):
    return html.escape(str(s), quote=True)

def load(data_dir, slug):
    p = os.path.join(data_dir, "art", f"{slug}.json")
    if not os.path.exists(p):
        return None
    m = json.load(open(p, encoding="utf-8"))
    seen = set()
    for a in m.get("assets", []):
        if not ID_RE.match(a.get("id", "")):
            raise ValueError(f"{slug}: bad art id {a.get('id')!r}")
        if a["id"] in seen:
            raise ValueError(f"{slug}: duplicate art id {a['id']}")
        seen.add(a["id"])
        if not (a.get("desktop") or a.get("mobile")):
            raise ValueError(f"{slug}/{a['id']}: needs a desktop or mobile placement")
    return m

def check_files(site_dir, slug, m):
    """Return a list of problems (missing files)."""
    missing = []
    for a in m.get("assets", []):
        for k in ("src", "mobileSrc"):
            if a.get(k) and not os.path.exists(os.path.join(site_dir, "assets", "art", slug, a[k])):
                missing.append(f"{slug}/{a[k]}")
    return missing

def desktop_min_width(a):
    d = a["desktop"]
    return COLUMN + 2 * (d["width"] + GUTTER) + SCROLLBAR

def figures(slug, m, anchor, root="../", eager=False):
    """HTML for every asset anchored at `anchor`."""
    if not m:
        return ""
    out = []
    for a in m.get("assets", []):
        if a.get("anchor") != anchor:
            continue
        base = f"{root}assets/art/{e(slug)}/"
        img = (f'<img src="{base}{e(a["src"])}" alt="" width="{int(a["width"])}" height="{int(a["height"])}" '
               f'decoding="async"{"" if eager else " loading=\"lazy\""}>')
        if a.get("mobileSrc"):
            img = (f'<picture><source media="(max-width: {desktop_min_width(a) - 1 if a.get("desktop") else 9999}px)" '
                   f'srcset="{base}{e(a["mobileSrc"])}">{img}</picture>')
        out.append(f'<figure class="art" id="art-{e(slug)}-{e(a["id"])}" aria-hidden="true">{img}</figure>')
    return "".join(out)

def css(slug, m):
    """Per-asset CSS (CSP forbids inline style attributes, so placement lives in a generated file)."""
    rules = []
    for a in m.get("assets", []):
        sel = f"#art-{slug}-{a['id']}"
        d, mo = a.get("desktop"), a.get("mobile")
        # Narrow layout: inline vignette, or hidden.
        if mo:
            align = {"left": "0 auto 0 0", "right": "0 0 0 auto"}.get(mo.get("align"), "0 auto")
            rules.append(f"{sel}{{display:block;margin:{align};height:{int(mo['height'])}px;opacity:{float(mo.get('opacity', 0.7))}}}"
                         f"{sel} img{{height:100%;width:auto;max-width:100%;object-fit:contain}}")
        else:
            rules.append(f"{sel}{{display:none}}")
        # Wide layout: in the margin beside the column.
        if d:
            mw = desktop_min_width(a)
            side = "right:calc(100% + {o}px)" if d["side"] == "left" else "left:calc(100% + {o}px)"
            # .wrap anchors (hero, section, named) are positioned on the column edge; tracks sit inside its padding.
            side = side.format(o=GUTTER + (PAD if a["anchor"].startswith("track:") else 0))
            w = f"{int(d['width'])}px"
            if d.get("maxWidth") and int(d["maxWidth"]) > int(d["width"]):
                # Free margin on each side, less the gap and scrollbar allowance.
                free = f"calc((100vw - {COLUMN + SCROLLBAR}px) / 2 - {GUTTER}px)"
                w = f"clamp({int(d['width'])}px,{free},{int(d['maxWidth'])}px)"
            rules.append(f"@media (min-width:{mw}px){{{sel}{{display:block;position:absolute;grid-column:auto;grid-row:auto;top:{int(d.get('top', 0))}px;{side};"
                         f"width:{w};height:auto;margin:0;opacity:{float(d.get('opacity', 0.6))}}}"
                         f"{sel} img{{width:100%;height:auto}}}}")
    return "\n".join(rules) + "\n"
