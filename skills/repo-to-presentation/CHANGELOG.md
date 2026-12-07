# Changelog

## 2.0.0 — 2026-12-07

- New `scripts/repo_outline.py`: scans a repo (README, manifests, licence, tree, git history) into a typed slide outline JSON with five templates; slides it cannot fill from facts carry a `todo` instead of invented content.
- New `scripts/outline_to_pptx.py`: renders the outline as native, editable PowerPoint (text, tables, glued connectors, speaker notes, right-to-left Arabic), with text fitting and a `--strict` mode.
- New `scripts/check_pptx_editable.py`: fails decks made of full-slide screenshots and lists fonts at risk.
- Hard rule added: a delivered PPTX is never image slides; Marp `--pptx` and Slidev `--format pptx` are named as image exports.
- New `references/editable-pptx.md`: archetype method, geometry, traps and the render-and-look loop, taken from production deck conversions.
- Corrected the font-embedding advice: hand-built embedding was retested and renders a fallback in PowerPoint; the skill now embeds through PowerPoint (`scripts/embed_fonts_powerpoint.ps1`) and cuts static weights with `scripts/instance_font.py`.
- Versions re-verified: Marp CLI 4.5.1, Slidev 53.2.1 (with `pptx-editable` export), reveal.js 6.0.2 (new plugin and CSS paths), python-pptx 1.0.2.
- Added parallel Agent analysis prompts, a `deck-reviewer` agent, a contact-sheet script and a delivery gate for publishing.
- Examples rewritten for the fictional Fieldnote repo, including an Arabic slide.
