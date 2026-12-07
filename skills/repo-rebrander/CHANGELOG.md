# Changelog

## 2.0.0 — 2026-12-07

- The brand is now an input file (`examples/brand.json`, fictional Lumora); no company,
  account, colours or paths are hard-coded.
- Licence audit kept first and backed by a script (`licence_scan.py`); table extended with
  riders, source-available licences and open-core folders, marked "not legal advice".
- New trademark rule: remove the original's marks from product, package and repo names; keep
  required attribution; no endorsement. Default repo naming no longer reuses the original name.
- New verification phase that proves behaviour is unchanged: `verify_unchanged.py` (diff audit
  plus build and test parity in a temporary worktree) and `dom_contract.py` (ids, forms,
  inputs, internal links, buttons, console errors, screenshot pairs, pixel diff).
- New `brand_tokens.py`: CSS variables, Tailwind v4 `@theme` and v3 snippets, head tags, and a
  WCAG contrast report with an auto-derived link colour.
- Confirmation gate before creating any remote repo; push to the original disabled at clone
  time; repo-local git identity; secret check before push.
- Enhancement patterns rewritten on tokens: no `transition: all`, reduced-motion respected,
  content visible without JavaScript, no letter-spacing on Arabic.
- Added explicit "do not rename" list (storage keys, env vars, routes, test ids) and the
  overwrite-assets-in-place rule.
- Added a `rebrand-verifier` subagent; the four analysis prompts moved to a reference file.
- Removed the hard-coded GitHub owner, local logo lookups and the deploy-from-working-folder
  command (it can upload ignored files such as `.env`).
