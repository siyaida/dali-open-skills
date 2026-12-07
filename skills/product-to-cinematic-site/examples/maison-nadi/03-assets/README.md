# 03-assets (example: empty on purpose)

This example ships no stills, films or product photos. `site/scripts/sync-assets.mjs` draws a labelled
placeholder for every missing asset at build time (gradient stills in the palette, a drawn frame sequence,
white product cards that say "the maker's own photo goes here"), and the build prints the list.

On a real run this folder holds:

```
products-source/   the maker's own packshots, named by product key: wash*, mist*, dose*, sachet*, gift*
                   (or product-<key>*). Read-only. Never generated.
stills/            <id>.jpg (~2400 px) + <id>-1600.webp + <id>-800.webp, ids as in 00-source/BRIEF.md
video/             <id>.mp4 / .webm / -poster.jpg; scroll-scrubbed films also as frame folders
                   <id>/f_001.webp... (1280x720) and <id>-sm/ (640x360)
prompts/           one prompt file per asset
_raw/              everything generated, kept or not, with calls.jsonl (model, cost per call)
manifest.json      {"stills": [...], "films": [...]}: id, files, size, alt per language, model, cost, note
spend.md           calls, rejects, totals against the caps
```

Drop real files in with the right ids and run `npm run build` in `site/`: real media replaces the
placeholders in place.
