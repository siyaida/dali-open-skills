# Editable PPTX: the hard rule and how to meet it

**Rule.** A delivered `.pptx` is native PowerPoint: text boxes, shapes, tables, connectors,
speaker notes. Never one screenshot per slide. The person receiving it will edit a word, move a
box, translate a slide; an image-per-slide file makes all of that impossible. Only an explicit
request ("just images", "exact visual fidelity") changes this, and you say so before doing it.

`scripts/check_pptx_editable.py deck.pptx` enforces it: exit 2 when any slide is a full-slide
picture with no editable text.

## Which tool gives you what (verified 2026-12-07)

| Route | PPTX result | Use it? |
|---|---|---|
| `scripts/outline_to_pptx.py` (python-pptx 1.0.2) | Native shapes, text, tables, glued connectors, notes | **Default** |
| Slidev `slidev export --format pptx-editable` (since v52.20, Sept 2026) | Native shapes measured from the browser; SVG, Mermaid, canvas, gradients and filters stay pictures per element; a slide that cannot be rebuilt falls back to an image; fonts referenced, not embedded | Yes, when the deck already lives in Slidev; run the checker |
| Marp `marp --pptx --pptx-editable` (experimental) | Editable, but needs LibreOffice Impress, lower fidelity, no presenter notes, may fail on complex themes | Only for simple Marp decks; run the checker |
| Marp `marp --pptx` | Pre-rendered slide images | **No** |
| Slidev `slidev export --format pptx` | Slide images (notes kept) | **No** |

## Archetype dispatch, not a generic converter

Do not write a general HTML-to-PPTX engine. Classify each slide into a layout archetype and render
each archetype with hand-tuned native shapes. `outline_to_pptx.py` ships eight: `cover`,
`section`, `bullets`, `stats`, `table`, `code`, `diagram`, `closing`. Add archetypes for your
deck (timeline, card grid, quote, comparison) the same way: a function that places shapes on the
1280x720 grid.

If the source is an existing HTML deck, parse it (BeautifulSoup) and read the text from the HTML,
so the PPTX cannot drift from the source; keep author text verbatim.

## Geometry for free

A 16:9 PowerPoint slide is 13.333 x 7.5 in. At 96 dpi a 1280x720 px deck maps at exactly
**9525 EMU per px**, so `emu = round(px * 9525)` and HTML pixel coordinates reuse verbatim.
Font sizes: `pt = px * 0.75`.

## The traps

1. **No autolayout.** PowerPoint will not grow a box for you in generated files. Estimate wrapped
   lines from `len(text) / ((box_width - padding) / char_width)` with a per-font advance (about
   0.53 em for proportional sans, 0.6 em for monospace) and size rows and boxes from the tallest
   cell. `outline_to_pptx.py` shrinks text to fit and warns when even the minimum size overflows.
2. **Default shadows.** Every auto shape gets the theme's shadow unless you set
   `shape.shadow.inherit = False`.
3. **Transparency.** `fill.transparency` is a silent no-op in python-pptx; write `<a:alpha>` in
   the colour XML, or use a solid tint.
4. **Arabic and other cursive scripts.** Never letter-space them (it breaks joining). Detect per
   run (`[\u0600-\u06FF...]`), set `<a:pPr rtl="1">`, right-align, set both `a:latin` and `a:cs`
   typefaces (Latin fonts carry no Arabic glyphs), and mirror x as `1280 - x - w`.
5. **Custom markup.** When parsing an HTML deck, check the real tags (`<k>`, `<v>`, web
   components) - `find_all("span")` will not see them.
6. **Fonts are referenced, not carried.** A deck in a brand font renders in a fallback on any
   machine without it. Options, best first:
   - Use a font installed everywhere your audience is (Arial, Calibri, Aptos, Segoe UI on
     Windows; Helvetica, Arial on macOS).
   - Install the brand font as **static** TTFs on the build machine and let PowerPoint embed it:
     `scripts/embed_fonts_powerpoint.ps1 -In deck.pptx -Out deck.embedded.pptx` (Windows), or
     PowerPoint for Mac Preferences > Save > Embed fonts.
   - Hand-built embedding is unreliable. PowerPoint stores embedded fonts as EOT (Embedded
     OpenType 0x00020002, subset and compressed) parts in `ppt/fonts/*.fntdata`. In a December
     2026 test, raw TTF bytes and an uncompressed EOT wrapper in those parts were both reported
     as embedded by PowerPoint for Windows, yet slides still rendered and exported with Calibri.
7. **Variable fonts.** Google Fonts serves one variable file for every weight (the `wght@400`
   and `wght@700` URLs return the same bytes); its default instance can be Light. Install or embed
   static instances: `scripts/instance_font.py "Inter[opsz,wght].ttf" --family Inter --weight 400
   --weight 700` pins every axis and fixes name IDs 1/2/4/6/16/17, `usWeightClass`,
   `fsSelection` and `macStyle`. Verify with `usWeightClass` and the absence of `fvar`, not by file
   size.
8. **Font licences.** Embed only fonts whose licence allows it (SIL OFL and Apache fonts do; check
   `OS/2.fsType` for commercial fonts).

## Verification loop (look at every slide)

1. `python scripts/check_pptx_editable.py deck.pptx` - no screenshot slides; lists fonts at risk.
2. Render to images and look:
   - Windows with PowerPoint (PowerShell):
     ```powershell
     $ppt = New-Object -ComObject PowerPoint.Application
     $p = $ppt.Presentations.Open("C:\full\path\deck.pptx", $true, $false, $false)
     $p.Export("C:\full\path\render", "PNG", 1280, 720); $p.Close(); $ppt.Quit()
     ```
   - Any OS with LibreOffice: `soffice --headless --convert-to pdf deck.pptx`, then view the PDF.
3. Stitch a contact sheet (Pillow) and check: overlaps, overflow, wrong fonts, RTL alignment,
   contrast. Collisions and font substitution are invisible in the XML.
