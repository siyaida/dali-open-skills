# Hub template

Copy this folder to `<pack-root>/09-hub/`. It turns a finished brand pack into one gated site: a sign-in page,
a hub page with every deliverable, readers for the profile PDFs, the website under `/website/`, and a
separate downloads page behind a second code. The design and the deploy rules are in
`references/hub-gate.md` of the skill; this file lists what is here.

| File | What it does |
|---|---|
| `build.py` | Finds the deliverables by name, builds `_deploy/` (an allow-list: only what it names goes live), hashes the codes, and refuses to finish if a guard fails (a locked file outside `/downloads/files/`, a download link on a view page, a code string in any published file). |
| `hub.config.example.json` | Copy to `hub.config.json`. Client name and raster logos, studio name and logo, colours, fonts, contact, "What we need from you" items. Filled for the fictional Qistas example; `examples/orme/09-hub/hub.config.json` is a three-language one. |
| `gate/gate.js` | The edge function: two code levels, signed cookies, fails closed (503) without a configured hash. Imports `../gate-config.js`, which `build.py` writes. |
| `netlify.toml.template` | Becomes `_deploy/netlify.toml`: publish folder, edge function on `/*`, no-index and cache headers. |
| `assets/` | `hub.css`, `hub.js` (language and theme switch, one video at a time, image zoom, sign-in page checks), `guard.js` (no right-click save or drag on media), `studio-logo.svg` (a placeholder: replace it with your own). |
| `tools/test_gate.mjs` | Runs the built gate in Node 18+ against about 24 requests, offline. |
| `tools/check_live.py` | Checks a deployed hub from outside, anonymous and signed in. |
| `tools/make_fixtures.py` | Writes small stand-in deliverables into a pack folder, so the hub and its gate can be tested without a real run. |
| `.gitignore` | Keeps `_deploy/`, `.gate-salt`, `.env` and `.netlify/` out of git. |

## Codes

`HUB_VIEW_CODE` (required, 8 characters or more) and `HUB_DOWNLOAD_CODE` (optional) come from the
environment or from `09-hub/.env`. They are lowercased and hashed; only the hashes reach `_deploy/`. Never
put a code in `hub.config.json`, a README or a commit, and never echo one in a shared terminal.

## Build and test

```bash
python build.py --dry-run          # sections found, files and levels; needs no codes
python build.py                    # writes _deploy/
node tools/test_gate.mjs _deploy   # offline gate checks; exit 0 = all passed
python -m http.server -d _deploy/public 8000   # layout check only: no gate locally
```

To try it on stand-ins: copy an example from the skill's `examples/` folder to a scratch folder, copy this
template into its `09-hub/`, run `python 09-hub/tools/make_fixtures.py <scratch-folder>`, then build.

## Requirements

Python 3.10+ (standard library). Optional: Pillow for WebP previews, PyMuPDF for the PDF page readers.
Node 18+ for `test_gate.mjs`. The Netlify CLI only to deploy, and only after the user confirms.

## Limits

- Built for Netlify Edge Functions. The gate is plain Web Crypto and ports to other edge runtimes, but the
  config file and the deploy steps would change.
- What a browser can show, it can record. The view level serves reduced copies only; it does not stop a
  screen recording.
- Sections appear only when their files are found under the expected names (see `discover()` in
  `build.py`); `--dry-run` shows what was found.
