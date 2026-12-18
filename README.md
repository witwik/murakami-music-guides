# Murakami: Music from the Text

Reader's guides to the music named in Haruki Murakami's novels and story collections, one page per playlist.

## Change the look
Edit `site/assets/theme.css`. Every colour and font on the site comes from the settings at the top of that file.
Fonts are self-hosted in `site/assets/fonts/` (listed in `site/assets/fonts.css`).

## Change the words
Each book's guide is `build/data/guides/NN.json`. Playlist rows are `build/data/tracks/NN_*.tsv`.
Page layout is `build/templates/page.html`. After editing, run:

    python3 build/build.py

That rewrites the pages in `site/`. Commit and push; Netlify publishes automatically.

## Netlify
Base directory: `site` · Build command: (none) · Publish directory: `site`.
Security headers are in `site/netlify.toml`.
