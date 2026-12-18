# Murakami: Music from the Text

Reader's guides to the music named in all of Haruki Murakami's writing translated into English: the novels, the story collections and the non-fiction, with one guide page and Spotify playlist for each book.

Each guide lists every track in the order it turns up in the book, with the chapter, who is listening, what is going on, and a sentence or two from the text.

## How the music was chosen
1. **Only music the book names.** A specific song, piece or album. Artists mentioned without a particular work go in a separate *Murakami Extras* playlist.
2. **In the order it appears**, checked against the English editions.
3. **The performer the book names.** Otherwise a well-known version, marked "Stand-in".
4. **Albums by their first track**, unless the text says which song was playing.
5. **Titles that are songs** (such as "Drive My Car") are included and marked "Title only".
6. **Short quotations, no lyrics.**

## About
A fan project, not affiliated with Haruki Murakami, his publishers or translators, Spotify or Apple. Quotations are brief, for commentary. Book covers belong to their publishers.

---

*The rest of this file is for whoever maintains the site.*

## Change the look
Edit `site/assets/theme.css`. Every colour and font on the site comes from the settings at the top of that file.
Fonts are self-hosted in `site/assets/fonts/` (listed in `site/assets/fonts.css`).

## Change the words
Each book's guide is `build/data/guides/NN.json`. Playlist rows are `build/data/tracks/NN_*.tsv`.
Page layout is `build/templates/page.html`. After editing, run:

    python3 build/build.py

That rewrites the pages in `site/`. Commit and push; Netlify publishes automatically.

## Netlify
Base directory: (empty) · Build command: (none) · Publish directory: `site`.
Security headers are in `netlify.toml`.
