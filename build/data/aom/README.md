# Absolutely on Music: how 21.json is made

`build/data/guides/21.json` is generated, not hand-edited:

1. `quotes.py` pulls each quote verbatim from the numbered book text (`text_line` in the list) and writes `q.json`.
2. `mk.py` combines the reconciled list (`guide-list.tsv`, kept with the project files), `ctx.py` (one line of context per entry) and `q.json` into the guide.

Source list and text live in the project's shared files under `murakami/absolutely-on-music/`. Spotify IDs, once matched, go in the list's `spotify_id` column and become players automatically.
