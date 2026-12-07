# Copy notes — Maison Nadi (example)

> Example notes, kept short. On a real run the copy master writes the first two sections and each
> transcreator appends its own list for a native reader.

## Tone rules followed (master, English)

- Short, tactile, confident. No exclamation marks, no "elevate", "unlock", "discover".
- Headlines under 8 words, one emphasised phrase each (`headline_em`, an exact substring).
- The maker's claims are always attributed in the `note` or `detail` field ("according to the maker").
- The Gulf house is a proposal: conditional voice in `house`, `close` and the footer.
- Logo strings come from `01-brand/tokens.json` and are never rewritten.

## Glossary (every language keeps these consistent)

| Term | en | fr | ar | Note |
|---|---|---|---|---|
| linen (household textiles) | linen | linge | القماش / البيت | In `drop` and `range` it means household linen, not the flax fabric |
| linen (the fabric) | linen | lin | الكتان | Only in `fall` ("the linen drinks it in") and the cloth swatches |
| house (the maker) | house | maison | الدار | The fragrance house; "home" is `البيت` |
| gesture | gesture | geste | لمسة | The three ways of using the range |
| mark | mark | signe | الشعار | Never "logo" in body copy |
| Product and scent names | — | — | — | Stay in French in all three languages (`Eau de linge`, `Musc Clair`…) |

## Lines the owner must confirm

- Every scent `mood` in `wardrobe.scents`: written from the names, not from the maker. The page says so
  in `wardrobe.mood_note`.
- The four pillars in `house`: a proposal of what the Gulf house would do.
- The Arabic name `ميزون ندي` (a transliteration; the founder may prefer another).

## French — for a native reader

- `drop.headline` « Le parfum habite le linge. »: check that "habite" carries the same warmth as "lives".
- `fall.lines[2]` « Désormais, l'étoffe porte la maison. »: a little literary; keep or simplify.
- Narrow no-break spaces (U+202F) are set before `; : ? !` and inside « »; check that they render.

## Arabic — for a native reader

- `wardrobe.headline` «اختر للبيت ثوبا من عطر.»: the image of dressing the house in a scent.
- `play.headline` «شعار يمسك باليد.»: check the passive reads naturally.
- Units after the number ("500 مل", "6 كغ"), Western digits, no tashkeel; emphasis is colour, never italic.
