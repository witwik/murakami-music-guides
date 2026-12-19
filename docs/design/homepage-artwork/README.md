# Murakami: Music from the Text — design handover
19 December 2026 · prepared for Ken and Claude

All nine WebP files have been deposited directly in `site/assets/art/<slug>/` on the design handover branch; the paths listed below are relative to that directory. They are not yet wired into site templates.

## Decision
Build a stronger record-sleeve identity for the homepage; retain the quiet paper / serif / record-list aesthetic everywhere else. The 20 existing fiction guides and Jazz Bar already have original artwork and should not be redone. The live site was inspected at desktop width (homepage screenshots supplied by Ken; Absolutely on Music, short stories, book links, methodology, Jazz Bar and 1Q84 inspected live). The repository inventory confirms 20 fiction art directories and the Jazz Bar art directory, but none for the four page families below.

## 1. Homepage
- Keep the full site title, the dynamic playlist/guide count and the existing introductory information; do not turn it into a marketing strapline.
- Use `homepage/peter-cat-banner.webp` (2172×724, 3:1) as the hero concept: historical Peter Cat atmosphere, hand-drawn coloured pencil, ample light on the left, Murakami seated at the right.
- **Rights review before public deployment:** the 1980 archival photo is used only as a reference for these two generated portrait concepts. It was published in BRUTUS no. 9 (1 Dec 1980); source: https://yada.hatenablog.com/entry/2019/02/03/144007 . No licence/permission for public reproduction has been established. Do not add the actual magazine scan to this public repository or portray generated art as a documentary photograph. The portrait illustrations are deliberately reimagined but still reference the copyrighted photograph: deploy only after the rights question is reviewed and accepted. If in doubt, use the independently drawn no-portrait `homepage/peter-cat-interior-fallback.webp`, based on historical descriptions rather than copying the photo.
- Set the hero artwork full bleed within the masthead, not as a decorative thumbnail. Preserve readable dark type on the light left area (copy roughly 38–43% desktop); use a CSS paper fade if needed, not a fixed text overlay on a busy region. Allow heading to wrap in 2–3 lines. Target roughly 420–520px high at 1440px width, naturally adapting to content.
- Include clear links: **Explore the book playlists** → homepage #books and **Visit The Jazz Bar** → /jazz-bar/. Do not overwrite or duplicate existing sections.
- On phones, use a compact stacked approach: readable heading and intro on paper, followed by an art crop focused on the right-hand subject. Do not squeeze the full 3:1 image onto a tiny screen or put text over the face. Test 375px and 390px widths.
- `homepage/music-from-the-text-lp-cover.webp` (1254×1254) is a separate square LP-jacket concept for the project, not a fake published album. Use as optional project/share artwork or a thoughtfully placed cover motif (not a second competing full-size hero), subject to the same rights review.
- Keep the existing book covers and record peeking out of sleeves, chronological book list, Side A, Side B and methodology content.

## 2. Navigation
- Desktop: site title (home), **Book playlists** (root#books), **The Jazz Bar** (root jazz-bar/), **Short stories** (root short-stories/), **Liner notes ▾** (Where to get the books; How the music was chosen). Consider direct access to Absolutely on Music from Book playlists; it is already listed in Side A, so avoid duplicating or burying it. These labels should be visible without needing to open “Track list”.
- Narrow viewports: use a clear "Menu" label and chevron (not "Track list" by itself); retain the existing Side A, Side B, Liner Notes groupings within the expandable menu. At least Book playlists and Jazz Bar should be obvious in the mobile hero/primary navigation.
- Ensure semantic navigation, keyboard-friendly disclosure, visible focus, current page treatment, correct relative links from every page. Keep all old destinations, and update the shared build generator rather than editing each generated HTML page.

## 3. Four supporting-page treatments
Use the established under-text layer (mobile <700px; tablet 700–1199px; desktop >=1200px; see build/data/art/README.md). These WebPs have actual alpha transparency and are 1200×800. Preserve the existing text, controls and layout. Begin with the placements below and adjust from real desktop/phone renderings.

| Page | Asset | Placement and purpose |
| --- | --- | --- |
| /short-stories/ | short-stories/reading-desk.webp | Right of the header, faint soft fade. Open book, cat-shaped paperweight and a lamp; keep the A–Z / By book switches and index free of art. |
| /where-to-get-the-books/ | where-to-get-the-books/bookshop.webp | Bookshop vignette across the right of the hero; leave the retailer copy and book grid clean. |
| /about/ | about/research-desk.webp | Hero right, open book, notes, record and pencil. Keep the numbered principles legible and uncluttered. |
| /absolutely-on-music/ | absolutely-on-music/listening-conversation.webp | Hero in a position not occupied by the existing book cover, with two cups, record player, score and conductor's baton. Keep three part cards clearly readable. Apply the same restrained motif to the Played, Named and Mentioned page headers if it works there, with one shared visual asset, not three more redundant illustrations. |

Initial opacity: desktop 0.25–0.35 where art is under text, tablet 0.20–0.28, phone 0.18–0.25 as required. On open right-hand hero space it can be a little stronger if contrast remains accessible; use soft alpha edges. Adapt position per page. Avoid art over book cover, tab/click targets, track-player controls or sticky jump navigation. Use existing image pipeline if possible; add simple support-page hooks if the generator currently supports only book/mix pages. Keep decorative art aria-hidden / empty alt, dimensions, response/source sizes, and lazy load where appropriate. Main hero image can have semantic alternative text if appropriate, not redundant if purely decorative.

## 4. Source & build
Repository: witwik/murakami-music-guides
Baseline main checked: 93eb5a2edc61a7364c9360e9066335d3ac797e1a
- build/build.py: shared nav_html, index_page, where_page, stories_page, main about generation, normal book-page/art pipeline.
- build/data/art/README.md documents per-slug manifest and under-text placement.
- site/assets/theme.css: existing palette and DM Serif Display / Source Serif 4. Retain.
- site/assets/site.css + page-specific art CSS: responsive behavior.
- Copy approved assets beneath site/assets/art/<slug>/ using actual dimensions from asset-inventory.json; use the same shared image for AOM tabs, avoiding duplicate binary files.
- Rebuild with python3 build/build.py; do not manually patch generated site HTML. Verify all existing book/mix assets and all generated pages, existing links, playlists, controls, player behaviour and text survive.
- Test desktop and mobile screenshots e.g. 1440, 1024, 390, 375 pixels; art must not obscure text, the portrait must not be accidentally clipped, nav must be accessible, no horizontal overflow, page performance and layout stability (WebP + sizing).
- Check the notably large gap below the Jazz Bar and 1Q84 intro in the inspected desktop view; determine whether it is intentional embedded-player space or a spacing issue, and only adjust if it is genuinely empty across browsers.
- Send Ken a Netlify deploy preview before merging. Do not publish the archival photograph or portrait concepts unless the source rights question is resolved. No live site changes made by ChatGPT.

## Asset provenance
All supplied WebPs are original ChatGPT-generated concept artwork, generated 19 December 2026. The two portrait concepts are based on reference viewing of the 1980 BRUTUS image, not archival photographs. The no-portrait fallback and four support vignettes were generated independently from textual descriptions; no reproduction of an existing magazine photo, logo, or book cover is included.


## Addendum: review of open Netlify deploy previews (19 Dec)

Ken asked to include the new pages in the visual design pass. PR #9 (Non-Fiction), #12 (Rubin findings), #16 (1Q84 mobile) and #17 (Listening while reading / Longer listening, draft) all have successful Netlify build statuses. ChatGPT visually checked the desktop previews at ~1348px, reviewed PR #16's supplied 320/390px comparison, and compared generated HTML. Spotify playback itself and mobile interaction were not independently exercised.

### Two additional hero images (both transparent WebP, 1200×800)
- `site/assets/art/non-fiction/running-writing-music.webp`: running shoes, plain T-shirt, cassette player/headphones and notebook — one vignette under the right-hand portion of The Non-Fiction hero. The book-cover section listings are already visually distinct, so no extra art there.
- `site/assets/art/listening/reading-and-records.webp`: empty reading chair, book, turntable and coffee — hero right on Listening while reading. Let the playlist cover players supply the imagery for the Jazz/Piano sections; don't add art behind controls. The already supplied Absolutely on Music listening-conversation artwork remains suitable for the guide with Longer Listening; do not add distracting illustrations over individual player lists.

### Navigation and release sequencing — supersedes earlier navigation suggestion
With both new routes, use a clear desktop **Book guides ▾** disclosure (all book playlists, The Non-Fiction, Absolutely on Music, Short stories), direct **The Jazz Bar** and **Listening while reading** links, and **Liner notes ▾** (Where to get the books and How the music was chosen). Use explicit labels and a compact Menu disclosure on mobile; keep the Side A/B concept as grouping, not ambiguous controls. All destinations must only be linked once the pages exist.

### Rebuild interdependent PRs from latest main before deployment
- PR #9 preview is behind current main: its homepage shows 20 guides, has no Absolutely on Music guide link and no Short stories menu link. Its Non-Fiction hero mentions Absolutely on Music in italic but does not actually link to the live guide. Rebase/reconcile generator + source data; restore those routes and add the promised hyperlink. Its Spotify playlist widget rendered on desktop.
- PR #12 preview is also stale: its homepage shows 20 guides and lacks Absolutely on Music. The Jazz Bar hero lacks both the playlist button and playlist player present on live main (confirmed in preview HTML and visual inspection). Bring the Rubin text findings forward without losing current music players or navigation. Do not ship old generated HTML.
- PR #16: current-main-based and the supplied side-by-side 390px and 320px screenshots demonstrate both moons now visible beside the title; desktop playlist/cover loaded correctly. Preserve this fix through integration.
- PR #17: current-main-based but draft. Listening page and its cross-link to Absolutely on Music/#longer work; retain the distinction between book-named tracks and background music. Verify Spotify players and mobile presentation after combining new content and navigation.

Integrate on latest main with the approved content changes and the homepage art work; regenerate site pages; verify 21 book guides, all new routes and links, Spotify buttons/players, and existing art. One consolidated Netlify deploy preview is preferable to independently merging stale generated pages. No merge or deployment is authorized by this review.

## Homepage artwork revision — 19 December (supersedes previous hero selection)

Ken's revised direction is the occupied Peter Cat-inspired bar, live trio against dark blue curtains, Murakami quietly watching from a stool, a Japanese woman in silhouette and a discreet curled-up black cat. Use `site/assets/art/homepage/peter-cat-live-jazz-banner.webp` (2172 × 724, 3:1, WebP) as the next review-preview homepage hero, replacing the empty fallback. This is newly generated imagined artwork based on a textual brief, not a reproduction of the BRUTUS photograph or an archival reconstruction. Existing earlier concepts are retained for reference only; the archival photo is not included. Preserve the existing homepage title, calls to action, navigation and layout. Do not obscure the trio or foreground patron with text; retain the light left area and use a responsive stacked crop on phones that preserves the stage and bar rather than cropping to bottles alone. Show Ken the new deploy preview before merging. The cat is intentionally inconspicuous.

### Approved final hero — 19 December 2026

Ken explicitly approved the final revision, now replacing the earlier draft at the same path `site/assets/art/homepage/peter-cat-live-jazz-banner.webp`. The final version includes a clear aisle and stage steps, three jazz musicians, bartender standing properly between the two counters polishing a glass, Murakami's notepad, pen, whisky and ashtray, Japanese woman and the discreet sleeping black cat. This is the approved imagined scene; no earlier portrait-reference art or fallback should be substituted. Use this exact version for Ken's next deploy preview. No authorization to merge or publish the live site is implied. Keep the left text-safe area on desktop and maintain visual balance on narrow screens. Do not crop away the stage or foreground writer; if a separate crop is necessary, use CSS/source sizing and check mobile screenshots.
