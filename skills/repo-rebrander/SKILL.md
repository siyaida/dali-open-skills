---
name: repo-rebrander
description: >-
  Rebrands a public GitHub repository for a brand defined in a brand.json file - licence and
  trademark audit first, four parallel analyses, a visual rebrand and UI polish that never
  touches business logic, proof that behaviour is unchanged (diff audit, build and test parity,
  DOM contract and screenshots), then a deploy-ready private repo created only after explicit
  confirmation. Use when the user says "rebrand this repo", "white-label this GitHub project",
  "fork and rebrand", "clone and rebrand for our brand", "make a branded version of this
  open-source app", or "create our version of this repo". Default example brand is Lumora.
license: MIT
compatibility: >-
  Needs git, Python 3.10+ and the target project's own toolchain to build and test it.
  Optional: GitHub CLI (gh) to create the private repo, Playwright with Chromium for the DOM
  contract and screenshot check, Pillow for pixel diffs. Windows, macOS or Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Repo Rebrander

Change every pixel of identity, touch no behaviour, and prove it. The rebranded app must work
exactly like the original while looking like the new brand built it.

## Inputs

1. **Repo URL** (public GitHub, or any git URL).
2. **Brand file** - copy `${CLAUDE_SKILL_DIR}/examples/brand.json` (the fictional brand Lumora)
   and fill it: name, tagline per language, colours (`background`, `text`, `primary`, `accent`),
   fonts, logo SVG, GitHub owner, git identity. Ask only for fields that are missing; never invent
   them.
3. **Enhancement level**: `light` (identity only), `medium` (+ spacing, type scale, hover and
   focus states), `full` (+ motion and visual polish). Default `light`.
4. **Deploy target** (optional): config files only; no deploy unless asked and confirmed.

## Phase 1 - Clone, then the licence and trademark gate

```bash
git clone --origin upstream <URL> <workdir>
cd <workdir>
git remote set-url --push upstream DISABLED   # nothing can ever be pushed to the original
git tag upstream-base                         # the exact commit you started from
git switch -c rebrand
```

1. `python ${CLAUDE_SKILL_DIR}/scripts/licence_scan.py .` and read every licence file it lists.
   Classify with `references/licence-and-trademark.md`. RED (no licence, source-available,
   added restrictions, commercial-licence folders) - stop, explain, and continue only if the user
   explicitly says so.
2. **Trademark rule.** Open-source licences cover copyright, not trademarks. Remove the
   original's marks (product name, logo, icons, screenshots, domain) from the product identity,
   the new repo name and the new product name. Keep the attribution the licence requires: the
   LICENSE file verbatim, copyright lines, Apache NOTICE content, plus an `ATTRIBUTION.md`
   stating the origin factually. Never imply endorsement. Read any `TRADEMARK*` file.
3. Copyleft note: a private repo is fine for GPL or AGPL code you keep in-house. Shipping
   binaries means shipping source; deploying a modified AGPL app for others means offering its
   source in the running app.

## Phase 2 - Understand before changing anything

Fan out four read-only analyses with the **Agent** tool in one message (`subagent_type:
"Explore"` where available, else general-purpose). Prompts: `references/parallel-agents.md`.

1. Architecture and build (stack, entry points, build/test commands, env, deploy target).
2. Brand inventory (every name, logo, colour, font, meta tag, footer, social link - with paths).
3. **Do-not-touch manifest** (routes, API calls, auth, state, forms, ids and names used by code,
   storage keys, env var names, workers).
4. UI surfaces and enhancement opportunities.

In parallel, run the deterministic inventory:
`python ${CLAUDE_SKILL_DIR}/scripts/brand_scan.py . --name "<Original>" --name "<org>" --color "#<hex>" --assets --claims`

Record a **baseline** now: run the project's install, build and test commands on the clean
clone and note the results. A test that already fails upstream is not your regression.

Write `REBRAND-PLAN.md`: files to change, the do-not-touch manifest, new names, enhancement
level. Show it to the user and proceed on their yes.

## Phase 3 - Rebrand in strict order

Commit after each step so any regression is one `git bisect` away. Build after each step.

1. **Attribution.** Keep `LICENSE` byte-for-byte. Append (never replace) to an Apache `NOTICE`.
   Write `ATTRIBUTION.md` from the template in `references/licence-and-trademark.md`.
2. **Tokens.** `python ${CLAUDE_SKILL_DIR}/scripts/brand_tokens.py brand.json --out brand-tokens/`
   writes CSS variables, a Tailwind v4 `@theme` block, a Tailwind v3 snippet, head tags and a
   contrast report. Map them into the project's existing colour system (CSS variables, Tailwind
   config, theme file) rather than adding a second one. Use `--brand-primary-strong` for links
   and small coloured text when the raw primary fails contrast.
3. **Assets.** Replace logo, favicon (SVG plus PNG sizes), apple-touch icon, OG image and
   manifest icons. **Overwrite files in place under their existing paths** so no code changes;
   only rename when the old file name itself is the upstream's mark, and then update references.
4. **Typography.** Font links or `@font-face`, `font-family` tokens, fallbacks. Arabic or other
   cursive scripts: never letter-space them.
5. **Text.** Titles, meta and OG tags, header and footer, manifest, locale files, error pages,
   `package.json` metadata fields only (`name`, `description`, `author`, `homepage`,
   `repository`, `bugs`, `keywords`), README.
   Do **not** rename: import paths and package scopes, env var names, API paths, route paths,
   CSS classes or ids used by scripts, test ids, `localStorage` / cookie / IndexedDB keys
   (renaming them logs users out or loses their data), database names, queue names, Docker
   service names that code resolves.
6. **Enhancements** at the chosen level: `references/enhancement-patterns.md`. CSS first,
   presentation-only markup wrappers at most, `prefers-reduced-motion` respected, nothing hidden
   when JavaScript fails.

## Phase 4 - Prove behaviour is unchanged

All three checks, results saved to `VERIFICATION.md`. Details: `references/verification.md`.

1. **Diff audit + build and test parity**
   `python ${CLAUDE_SKILL_DIR}/scripts/verify_unchanged.py --base upstream-base --cmd "<install && build>" --cmd "<test>"`
   It classifies every changed file (safe, text-only, review, high) and runs the commands in a
   temporary worktree of the original and in the rebrand. Target: PASS. Explain every REVIEW
   line; fix every FAIL.
2. **DOM contract and screenshots.** Run the original (worktree at `upstream-base`) and the
   rebrand side by side, then
   `python ${CLAUDE_SKILL_DIR}/scripts/dom_contract.py --base <original URL or folder> --head <rebrand URL or folder> --route / --route /login`
   Ids, form fields, inputs, internal links and button counts must match; no new console errors.
   Look at every screenshot pair yourself.
3. **Residue.** `python ${CLAUDE_SKILL_DIR}/scripts/brand_scan.py . --name "<Original>" --claims --fail-on-hit`
   must report zero user-facing and claim hits. Attribution files and code references stay by
   design; list them in `VERIFICATION.md`.

Then an independent review: if the `rebrand-verifier` subagent is installed use it; otherwise
spawn a general-purpose Agent with the prompt in `${CLAUDE_SKILL_DIR}/agents/rebrand-verifier.md`.

## Phase 5 - Package, then push only after confirmation

1. Deploy config if requested (`netlify.toml`, `vercel.json`, or the existing Dockerfile). Env
   vars documented in `.env.example`, never hard-coded.
2. README from `references/repo-and-sync.md` (what changed, getting started, deploy, upstream
   sync, credits, licence).
3. Commit with the brand's git identity set **in this repo only**
   (`git config user.name ...`, `git config user.email ...`).
4. Secret check: `git ls-files | grep -iE '(^|/)\.env($|\.)|secret|token|\.pem$|\.key$'` must
   show only `.env.example`-style files.
5. **Confirmation gate.** Show the user: owner/name, visibility `private`, branch, file count,
   the verification verdicts. Wait for an explicit yes. Then:
   ```bash
   gh repo create <owner>/<name> --private --source . --remote origin
   git push -u origin rebrand
   gh repo edit <owner>/<name> --default-branch rebrand
   ```
6. Deploying is a separate gate: ask again before any deploy.

## Phase 6 - Upstream sync (when the user asks)

`references/repo-and-sync.md`: fetch, merge into `rebrand`, resolve conflicts by category
(brand files: ours; logic files: theirs; mixed: by hand), re-run Phase 4, tag the sync point.

## Quick rules

- Licence first, always. Missing licence = no permission.
- Same licence as the original; LICENSE kept verbatim.
- Identity changes only; when in doubt, it is behaviour - leave it.
- Overwrite assets in place instead of renaming paths.
- Prove it: diff audit, parity, DOM contract, residue scan. "It builds" is not proof.
- Private by default; nothing remote without an explicit yes.

## Scripts

| Script | Job |
|---|---|
| `scripts/licence_scan.py PATH` | Licence files, families, riders, open-core folders; GREEN/YELLOW/RED |
| `scripts/brand_scan.py PATH --name X [--color --assets --claims --fail-on-hit]` | Brand inventory before, residue proof after |
| `scripts/brand_tokens.py brand.json --out DIR [--check]` | CSS / Tailwind v4 / Tailwind v3 tokens, head tags, WCAG contrast report |
| `scripts/verify_unchanged.py --base REF [--cmd ...] [--dry-run]` | Diff audit + build/test parity in a temporary worktree |
| `scripts/dom_contract.py --base A --head B [--route ...]` | Functional DOM diff + screenshots (needs Playwright) |

Python 3.10+; all stdlib except `dom_contract.py` (Playwright, optional Pillow). Each has `--help`.

## References

- `references/licence-and-trademark.md` - read in Phase 1: licence table (not legal advice),
  trademark rule, attribution template, copyleft and private repos.
- `references/parallel-agents.md` - read in Phase 2: the four parallel agent prompts.
- `references/enhancement-patterns.md` - read in Phase 3 step 6: token-based CSS patterns per level.
- `references/verification.md` - read in Phase 4: running both apps, what each check proves, its blind spots.
- `references/repo-and-sync.md` - read in Phases 5 and 6: README template, push gate, upstream sync.
