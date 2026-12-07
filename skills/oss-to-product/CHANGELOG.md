# Changelog

## 2.0.0 — 2026-12-07

- Renamed from a company-specific skill to `oss-to-product`; the vendor brand is now an input
  file (`examples/lumora.brand.json`), nothing about the vendor is hard-coded.
- Licence gate moved to the start, before any build effort, with an explicit stop on RED and a
  user decision recorded in the handoff.
- New decision table (MIT/Apache/BSD, weak copyleft, GPL, AGPL, licence plus rider,
  source-available, open-core folders, no licence), marked "not legal advice".
- Worked example re-verified against the upstream on 2026-12-07: Inbox Zero's licence now carries
  added commercial terms (since May 2025) on top of the `ee/` commercial folder, so the example now
  shows the gate stopping and the three options.
- Corrected the copyleft guidance: AGPL section 13 needs a source offer in the running app, and
  "services not licences" is a framing, not a legal requirement.
- Added four stdlib scripts: `licence_scan.py`, `brand_scan.py` (brand residue and borrowed
  claims), `gen_env.py` (only self-issued secrets, never fake provider keys), `wait_ready.py`.
- Emulator gotchas updated: loopback binding (`--host 0.0.0.0`) and the upstream "emulator stack"
  shortcut; compose interpolation trap made explicit.
- Added templates (`NOTICE`, `LICENSING`, vendor note, `HANDOFF`) and a `product-critic` subagent.
- Removed author-specific design system, hosts, accounts and git identity; static-host deploy
  hygiene generalised.
