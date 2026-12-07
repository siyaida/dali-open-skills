# Example: Orme Construction (French + English + Arabic, dummy data)

Orme Construction is a **fictional** French general contractor. This folder shows a dummy-data run: the
client's real facts arrive later, so every company fact comes from one placeholder file and the pack is
built so that one swap replaces them all. Domains use `.example`; phones use the fictional
`+1 555 01xx` range; identifiers are zeros.

| Path | What it shows |
|---|---|
| `00-source/orme-logo.svg` | The input logo (straight-edged slabs: a case for a snapped classical trace). |
| `args.json` | Three languages (French at `/`, English at `/en/`, Arabic at `/ar/`), `data.mode: dummy`, providers, caps. |
| `00-source/dummy-facts.json` | The single source of every company fact. `_known` holds facts that are already real (the name); the swap tools ignore it. |
| `00-source/real-facts.example.json` | What the user sends later: the same shape, real values (still fictional here, so the swap can be tried). |
| `02-copy/copy.fr.json`, `copy.en.json`, `copy.ar.json` | The copy deck, trimmed, with identical key paths. |
| `02-copy/facts-map.json` | Written by the copy agent: each dummy value, the copy keys that print it, and the wording that counts something (reword by hand). |
| `DATA-SWAP.md` | The inventory and a dry-run swap, as the QA agent leaves them. |
| `09-hub/hub.config.json` | The delivery hub config for three languages, with placeholder studio contacts. |

Try it from this folder:

```bash
python ../../scripts/check_copy_keys.py 02-copy
python ../../scripts/data_swap.py inventory --project . --dummy 00-source/dummy-facts.json
python ../../scripts/data_swap.py apply --project . --dummy 00-source/dummy-facts.json --real 00-source/real-facts.example.json
python ../../scripts/render_prompts.py render args.json --dry-run
```

`apply` is a dry run unless you add `--write`. To try the hub on stand-in files, copy this folder
somewhere else first (the fixtures add about 55 small files):

```bash
cp -r . /tmp/orme && cp -r ../../template/hub/. /tmp/orme/09-hub/
python /tmp/orme/09-hub/tools/make_fixtures.py /tmp/orme
cd /tmp/orme/09-hub
export HUB_VIEW_CODE="pick four random words" HUB_DOWNLOAD_CODE="pick four other words"
python build.py && node tools/test_gate.mjs _deploy
```
