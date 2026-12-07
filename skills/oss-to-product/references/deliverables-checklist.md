# "Is it actually a product?" - deliverables checklist

Tick every box. A gap in any section means it is not sellable yet.

## Bar 1 - It runs
- [ ] The project's own bring-up command starts the whole stack (for example
      `docker compose --profile all up -d`).
- [ ] `.env` generated with fresh self-issued secrets; every boot-validated key has a value.
- [ ] Readiness checked fail-loud (`scripts/wait_ready.py`), not "it should be up".
- [ ] Main integration connects: real tenant, or an emulator with the networking fixes.
- [ ] Evidence in `evidence/`: login, consent, first screen after sign-in, the log line.
- [ ] One-command demo scripts (`demo-up` / `demo-down`, `.sh` and `.ps1`) that exit non-zero
      on failure.

## Bar 2 - Legal to resell
- [ ] `licence_scan.py` output saved; every licence file read by a human.
- [ ] Riders and open-core folders identified; RED items decided by the user in writing.
- [ ] `NOTICE`: upstream name, URL, licence, copyright, SHA, open-core exceptions.
- [ ] `docs/LICENSING.md` in plain language.
- [ ] `<open-core-dir>/VENDOR-NOTE.md`: the non-invocation mechanism and how it was verified.
- [ ] Copyleft source offer in place (AGPL: "Source" link in the running app).
- [ ] Fragile upstream hooks removed (private-repo `postinstall`, telemetry to upstream).

## Bar 3 - Vendor product at runtime
- [ ] Product name, page title, login footer, support and sender email = vendor, verified on
      the **running** app (screenshot).
- [ ] Build-from-source path documented and working for the full chrome.
- [ ] `brand_scan.py --fail-on-hit` clean for user-facing and claim hits.
- [ ] Borrowed claims removed (SOC 2, ISO 27001, CASA, HIPAA, awards, testimonials, counts).

## Bar 4 - Sellable
- [ ] Install README: 15-minute quickstart, production integration guide, build-from-source,
      licensing pointer, the emulator disclosure.
- [ ] Docs pack in `docs/pack/` (research, architecture, infra, rules, runbook) + any gap you
      authored (the identity / OAuth app registration guide is the usual one).
- [ ] Site: every language in the brand file (RTL flip for Arabic or Hebrew), brand colours and
      fonts, honest copy, OG tags and favicon. Deployed only after the user said yes.
- [ ] Deck: HTML (keyboard and hash navigation, print CSS one slide per page) + PDF, "Prepared
      for <client>". PPTX only as native editable shapes and text.
- [ ] Private repo: fresh history, upstream SHA in the first commit, vendor git identity,
      created only after the user said yes.
- [ ] `HANDOFF.md`: demo script, proven vs needs-real-credentials, licence position, guardrails.

## Site and deck build workflow (parallel, with critics)

One shared `marketing/COPY.md` feeds both artifacts so they never drift:

```
Copy    one agent writes COPY.md in every brand language; guardrails enforced
Build   in parallel (Agent tool, one message, two calls):
          site: build from COPY.md + brand file  ->  critic (design + honesty)  ->  fix pass
          deck: build from COPY.md + brand file  ->  critic (design + honesty)  ->  fix pass
Verify  site: every section present, attribution footer, no console errors, mobile 360 px
        deck: N slides, PDF has N pages, 0 console errors, nothing overflows
```

The critic returns a list of findings (`where`, `problem`, `fix`), and the fix pass applies them
surgically. Export the deck PDF with Playwright: viewport 1280x720, `print_background=True`,
`prefer_css_page_size=True`, CSS `@page { size: 1280px 720px; margin: 0 }`.

## Design defaults from the brand file

- Colours: `colors.background`, `colors.text`, `colors.primary`, `colors.accent`. Check text
  contrast against the background (WCAG AA: 4.5:1 body, 3:1 large text); a bright brand colour
  often passes only for large text and UI accents.
- Fonts: `fonts.latin`, `fonts.arabic` (or other script), `fonts.mono`. Load from Google Fonts or
  self-host OFL fonts with their licence file.
- Theme: `theme` (`light` or `dark`). Languages: `languages`, first one is the default.
- A language toggle sets `lang` and `dir` on `<html>` and persists in `localStorage`.
