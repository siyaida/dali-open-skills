# Repo Rebrander

> A public GitHub repo and a `brand.json` go in; a rebranded, deploy-ready private repo with proof that nothing but the look changed comes out.

White-labelling an open-source app usually fails in one of three ways: the licence never allowed
it, the original's name survives in a dozen corners, or a "harmless" rename breaks logins. This
skill checks the licence and trademarks first, rebrands from a single brand file, and then
proves behaviour is unchanged with a diff audit, build and test parity against the original,
and a DOM contract comparison with screenshots.

## What you get

| Output | What it is |
|---|---|
| Licence verdict | GREEN / YELLOW / RED scan plus a licence table and trademark rule (not legal advice) |
| `REBRAND-PLAN.md` | What changes, what must not (a do-not-touch manifest from four parallel analyses) |
| Brand tokens | CSS variables, Tailwind v4 `@theme`, Tailwind v3 snippet, head tags, WCAG contrast report |
| The rebrand | Name, logo, icons, colours, fonts, meta tags, README; UI polish at the level you pick |
| `VERIFICATION.md` | Diff audit, build/test parity, DOM contract + screenshot pairs, residue scan |
| Private repo | Created on GitHub only after you say yes; upstream kept as a fetch-only remote |

## Example

You say: *"Rebrand github.com/mdn/beginner-html-site-styled for Lumora, light level."*

Claude clones it, finds a CC0 licence (GREEN), inventories the old name and colour, writes
Lumora's tokens (and warns that Lumora's signal blue `#5B8CFF` is only 2.88:1 on paper `#F6F4EF`,
so links use a derived `#4568BB`), swaps the heading, colours and logo, and verifies: diff audit
PASS (one text-only HTML change, the rest styles and assets), DOM contract identical, residue
zero. It then shows you the repo it would create and waits.

## Requirements

- git, Python 3.10+, and the project's own toolchain (Node, Python...) to build and test it.
- Optional: GitHub CLI (`gh`) for the private repo; `pip install playwright pillow` and
  `python -m playwright install chromium` for the DOM contract check.
- No paid APIs. Time: 30 minutes for a static site, a few hours for a large app.

## Install

```
/plugin install web-builds@dali-open-skills
```

Manual: copy `skills/repo-rebrander` to `~/.claude/skills/`.

## How it works

```
1 Clone + gate      upstream remote (push disabled), upstream-base tag, licence + trademark check
2 Understand        4 parallel agents + brand_scan inventory + baseline build/test -> REBRAND-PLAN.md
3 Rebrand           attribution -> tokens -> assets in place -> fonts -> text -> enhancements
4 Prove             verify_unchanged (diff + parity) -> dom_contract (+ screenshots) -> residue scan
5 Package + gate    README, deploy config, secret check, private repo after an explicit yes
6 Sync (on request) merge upstream by file category, re-verify
```

## Gotchas it already knows

- A missing licence means no permission, even on a public repo.
- Licences do not cover trademarks: the original's name stays out of your repo and product names; attribution stays in.
- Renaming `localStorage`, cookie or IndexedDB keys that contain the old brand logs users out or loses data.
- Overwrite logo files in place; renaming asset paths creates code changes for nothing.
- A bright brand primary often fails WCAG for text; links get a derived darker shade.
- `transition: all` and reveal-on-scroll that hides content without JavaScript are regressions, not polish.
- "Text-only" changes can still be behaviour (units, keys); parity commands catch what the diff audit cannot.
- AGPL apps deployed for others need a source link in the running app, even if the repo is private.

## Limits

- Not legal advice; the licence scan is a heuristic and a human reads the files.
- It does not redesign layouts or rewrite components; for deep UI work use a dedicated UI skill.
- The DOM contract covers the routes you list; flows behind sign-in need the project's own
  end-to-end tests or a shared test account.
- It does not deploy or make a repo public unless you ask, and asks again before doing it.

## Origin

Distilled from real white-label runs of open-source web apps. Examples use the fictional brand
Lumora; the smoke test used the public `mdn/beginner-html-site-styled` repo.
