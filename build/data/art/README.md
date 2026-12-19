# Book illustrations

Artwork: ChatGPT (design and assets). Code: Claude (this pipeline). See issue #1.

## Where things go
- **Images:** `site/assets/art/<slug>/` — e.g. `site/assets/art/a-wild-sheep-chase/hokkaido.webp`
- **Manifest:** `build/data/art/<slug>.json` — one per book, lists each image and where it sits.
- `<slug>` is the book's folder name on the site (`a-wild-sheep-chase`, `1q84`, `kafka-on-the-shore`, …; full list = folders in `site/`).
- A book with no manifest renders exactly as today.

## Image files
- Transparent background (WebP with alpha preferred; PNG accepted), soft edges, no text or borders.
- Desktop margin art: export at 2× the width it will display (e.g. 2× 160px = 320px wide).
- Optional smaller `mobileSrc` for phone vignettes.

## Manifest format
```json
{
  "assets": [
    {
      "id": "hokkaido",
      "src": "hokkaido.webp",
      "width": 640, "height": 400,
      "mobileSrc": "hokkaido-m.webp",
      "anchor": "hero",
      "desktop": { "side": "left", "width": 300, "top": 40, "opacity": 0.6 },
      "mobile":  { "height": 110, "align": "center", "opacity": 0.7 },
      "provenance": "ChatGPT image generation, 18 Dec 2026, prompt in issue #1"
    }
  ]
}
```
- `width`/`height`: the file's real pixel size (reserves space so the page doesn't jump).
- `anchor`: `hero` (title area), `section:0` (first section heading; `section:1` the second…), `track:5` or `track:1–4` (beside that track number exactly as shown on the page, en dash for ranges), or `named` (the "Named but not on the playlist" heading).
- `desktop`: margin placement beside the reading column. `side` left/right, `width` display width in px, `top` offset from the anchor's top. Each image only appears when the screen is wide enough to fit it beside the 1040px column: needed width = 1040 + 2 × (width + 28) + 16 (scrollbar allowance). So at 1440px wide, margin art can be up to ~164px; at 1920px, up to ~404px. Omit `desktop` to show only on phones.
- `desktop.maxWidth` (optional): lets the image grow with the free margin, from `width` (the size at which it first appears) up to `maxWidth`. Example: `"width": 160, "maxWidth": 300` shows at 160px from about 1430px wide and reaches 300px at about 1710px.
- `mobile`: inline vignette between blocks when the margins are too narrow (phones, tablets, small laptops). Omit to hide it there.
- `id`: lowercase letters, digits, hyphens; unique within the book.

Build: `python3 build/build.py` (fails if a listed file is missing).

## Under-text layer (`under`), issue #3
An asset with an `under` block is drawn faintly *beneath* the words of its anchor (hero, a track row, a section) instead of in the margin. Margin/vignette fields (`desktop`, `mobile`) are then ignored. Place it separately in each layout range; a range you leave out hides it there.

```json
"anchor": "track:1–4",
"under": {
  "mobile":  { "side": "right", "inset": "-10%", "top": "150px", "width": "80%", "opacity": 0.32, "fade": "soft" },
  "tablet":  { "side": "right", "inset": "0", "top": "20px", "width": "40%", "opacity": 0.24, "fade": "soft" },
  "desktop": { "side": "right", "inset": "-22%", "top": "10px", "width": "44%", "maxWidth": "460px", "opacity": 0.32, "fade": "left", "fadeTo": 0.3 }
}
```
- Ranges: `mobile` < 700px, `tablet` 700–1199px, `desktop` ≥ 1200px.
- `side`: `left` | `right` | `center`. `inset`: distance from that edge of the anchor box (negative pushes into the margin; `%` is of the anchor's width). `top`: offset from the anchor's top (or `bottom`: offset from its bottom edge, used instead of `top`). `width` / `maxWidth`: px, `%`, `vw`, `rem`.
- `opacity`: overall strength. `fade`: `soft` (feathered oval) | `left` | `right` | `top` | `bottom` (fades toward that side) | `none`; `fadeTo` is the strength left at the faded end (0–1), useful for keeping the part under text fainter.
- Art never catches taps, never changes layout, and is clipped at the screen edge. Small coloured labels carry a soft paper halo, and links a feathered paper backing, so they stay legible over artwork.

## Pages outside the book guides (issue #18)
The short stories, where-to-get-the-books, about and listening pages take hero art the same way, from `build/data/art/<page>.json` (anchor `hero`, `under` placement only). Their headers get a little extra room on phones for it.
A page can borrow another page's images with a top-level `"folder": "<other-slug>"`: the Absolutely on Music tabs (`absolutely-on-music-played`, `-named`, `-mentioned`) all use the one file in `site/assets/art/absolutely-on-music/`.
