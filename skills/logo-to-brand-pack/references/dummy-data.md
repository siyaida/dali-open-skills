# Dummy-data runs

Read this when the user says the company's real facts come later ("make dummy data, I'll send the
figures tomorrow"), and again when the real data arrives.

The idea: every company fact lives in one placeholder file, every builder reads facts only from data
files, and the films carry none of them. When the real file arrives, one swap and two rebuilds (profile and
website) finish the job. The bumper and films are not touched.

## Before launch

1. Stop researching the company at once. The user decides what is real.
2. Write `00-source/dummy-facts.json` yourself, plausible for the sector and the country. Model:
   `examples/orme/00-source/dummy-facts.json`. Rules (keep them in its `_rules` list so every agent sees them):
   - Identifiers that could match a real entity (company number, trade register, VAT, licence, insurance
     policy, postcode) are zeros.
   - Phone numbers come from a range reserved for fiction, such as `+1 555 0100` to `0199`. Some national
     regulators reserve fiction ranges too; check the regulator's current numbering plan before using one.
   - Domains use `.example`.
   - No person is named. The team is roles and trades.
   - Projects are placeholders: drawings, Blender renders or a neutral brand panel, never an AI photograph
     presented as a real site.
   - A placeholder address can turn out to be a real street: hide map links and draw the location page at
     city level until the address is real.
   - What is already real (the company name, say) goes under `_known`. The swap tools ignore every key that
     starts with an underscore, so the films may carry `_known` values.
3. In `args.json`: `"data": {"mode": "dummy", "file": "00-source/dummy-facts.json"}`. `render_prompts.py`
   then switches every prompt to dummy mode (no research, facts from data files, film end card with logo
   and tagline only, `facts-map.json`, `DATA-SWAP.md`).
4. Add the "Data" section of `templates/BRIEF.template.md` to the brief.

## During the run

- The copy agent writes `02-copy/facts-map.json`: for each dummy value, its path in the dummy file, the
  copy keys that print it per language, and the deliverables that show it. Wording that counts something
  ("four trades", "seven site teams") goes under `derived`, because a script cannot reword a sentence.
- Lists that appear twice (profile projects and website project cards) stay in the data, not in two
  templates, so the swap edits both.
- QA runs `data_swap.py check --films-only` (no dummy value in any voice-over, title, caption or film
  source) and writes `DATA-SWAP.md` from `data_swap.py inventory`. Example: `examples/orme/DATA-SWAP.md`.

## When the real data arrives

The user sends a JSON with the same shape (example: `examples/orme/00-source/real-facts.example.json`).
If they send a document instead, fill that shape from it and show them the file before going on.

```bash
S="${CLAUDE_SKILL_DIR}/scripts/data_swap.py"
python "$S" inventory --project <root> --dummy <root>/00-source/dummy-facts.json
python "$S" apply --project <root> --dummy <root>/00-source/dummy-facts.json --real <root>/00-source/real-facts.json          # dry run
python "$S" apply --project <root> --dummy <root>/00-source/dummy-facts.json --real <root>/00-source/real-facts.json --write  # .bak of each file
# reword every REVIEW BY HAND item; switch off services the real data drops
python <root>/05-company-profile/build.py
python <root>/07-website/tools/<generator>.py
python "$S" check --project <root> --dummy <root>/00-source/dummy-facts.json --real <root>/00-source/real-facts.json        # must exit 0
python "${CLAUDE_SKILL_DIR}/scripts/honesty_sweep.py" <root> --facts <root>/00-source/real-facts.json
```

What the tools do and do not do:

- `apply` replaces values in the data files only (copy JSON, the company config, the website's data
  folder), longest values first, keeping each value's printed format ("185 000 m²" stays French-spaced).
  It changes nothing in templates or built outputs; the rebuilds do that.
- Values with no real counterpart are listed and left alone; they stay open items until someone supplies
  them.
- `check` lists any dummy value still present in a built output (HTML, PDF text if PyMuPDF is installed,
  captions). `--real` skips values the real file happens to share.
- `derived` wording is printed as REVIEW BY HAND. Reword it yourself.

Then rebuild the hub if there is one (`references/hub-gate.md`) and tell the user which open items the real
data closed and which remain.
