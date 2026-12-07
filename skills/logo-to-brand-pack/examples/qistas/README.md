# Example: Qistas Law Firm (Arabic + English, researched facts)

Qistas Law Firm (قسطاس للمحاماة) is a **fictional** boutique commercial law firm. This folder shows the
inputs of a researched-facts run and a trimmed sample of its outputs. Every "source" points at the
reserved `.example` domain; the phone number is in the fictional `+1 555 01xx` range.

| Path | What it shows |
|---|---|
| `00-source/qistas-logo.svg` | The input: one logo file (an SVG with live text, so the brand agent has to outline or flag it). |
| `args.json` | The run settings passed to `scripts/render_prompts.py`: languages (Arabic at `/`, English at `/en/`), look, mark and bumper hints, providers, caps. |
| `00-source/BRIEF.md` | The filled brief every agent reads first: facts with sources, honesty rules, brand, language rules, folder contract, tool rules. |
| `02-copy/research.md` | One fact per row with its source and confidence; what was not found; what was drafted. |
| `02-copy/copy.ar.json`, `copy.en.json` | The copy deck, trimmed. Identical key paths (check with `scripts/check_copy_keys.py`); drafted wording under `to_confirm`. |
| `03-ai-images/manifest.json` | The image manifest shape: `generic_place`, alt text per language written from the picture, provider, model, cost. |
| `05-company-profile/spread-about.html` | One profile page in English and in Arabic: the same layout mirrored with logical CSS; the mark inlined as vector. |
| `07-website/index.html` | The Arabic home page, trimmed: RTL, hreflang, JSON-LD with sourced facts only, relative links. |
| `OPEN-ITEMS.md` | The numbered list the client answers. |

Try it:

```bash
python ../../scripts/check_copy_keys.py 02-copy
python ../../scripts/honesty_sweep.py . --paths 02-copy 07-website --facts 02-copy/research.md
python ../../scripts/render_prompts.py render args.json --dry-run
```

A real run also produces the brand kit, the Blender renders and bumper, the AI images, the PDFs, the
films and the QA report; they are not included here, to keep the repository light.
