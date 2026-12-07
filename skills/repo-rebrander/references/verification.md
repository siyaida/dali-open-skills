# Proving behaviour is unchanged

"It still builds" proves almost nothing. Three independent checks, each with a known blind spot,
together make a strong case. Save every output in `VERIFICATION.md`.

## 1. Diff audit and command parity - `verify_unchanged.py`

```bash
python ${CLAUDE_SKILL_DIR}/scripts/verify_unchanged.py --base upstream-base \
  --cmd "npm ci && npm run build" --cmd "npm test" [--compare-output]
```

- Classifies every changed file: `safe` (assets, styles, docs), `text-only` (code or markup
  whose changed lines carry no behaviour tokens), `review` (changed lines touch fetch, env,
  routes, ids, names, handlers, imports, functions, SQL...), `high` (non-metadata `package.json`
  keys, deleted or renamed code files).
- With `--cmd`, it creates a temporary `git worktree` at the base, runs each command there and in
  the rebranded tree, compares exit codes and test counts (and full output with
  `--compare-output`), then removes the worktree. `--dry-run` shows the plan without running.
- Exit 0 PASS, 2 REVIEW, 3 FAIL.

**Blind spot:** a string can be behaviour (a unit label, a storage key, a route in a data
table). `text-only` is not proof; the parity commands and the DOM contract are.

Pick commands that are deterministic. For a library, a one-liner that prints results of the
public API is a good `--compare-output` check. For an app, the build plus the test suite.

## 2. DOM contract and screenshots - `dom_contract.py`

Run both apps:

```bash
git worktree add --detach ../original upstream-base     # the untouched original
# start the original on one port and the rebrand on another, e.g.
# (cd ../original && npm ci && npm run dev -- --port 3001) and (npm run dev -- --port 3000)
python ${CLAUDE_SKILL_DIR}/scripts/dom_contract.py --base http://localhost:3001 \
  --head http://localhost:3000 --route / --route /login --route /settings
git worktree remove ../original
```

For static sites, pass the two folders instead of URLs; the script serves them itself.

- Extracts, per route: element ids, `name` attributes, form actions, methods and fields, input
  names and types, `data-testid` hooks, internal links, button count. Text, colours and images
  are ignored on purpose.
- Counts console errors in both; the rebrand may not add any.
- Saves full-page screenshots `<route>.base.png` and `<route>.head.png`, and with Pillow
  installed reports the percentage of changed pixels. Look at every pair: layout should match,
  identity should not.

**Blind spot:** only the routes you list, in their initial state. Add routes behind sign-in by
pointing both apps at the same test account, or by driving the flows with the project's own
end-to-end tests (the best evidence when they exist).

## 3. Residue - `brand_scan.py`

```bash
python ${CLAUDE_SKILL_DIR}/scripts/brand_scan.py . --name "<Original>" --name "<org>" \
  --color "#<old-primary>" --claims --assets --fail-on-hit
```

Zero `user-facing` and `claim` hits required. `attribution` (LICENSE, NOTICE, ATTRIBUTION,
CHANGELOG) and `code-ref` (imports, package scopes) hits remain by design. Old brand colours still
present are listed; leftover ones usually sit in SVG fills or hard-coded inline styles.

## When a check fails

- Parity differs: `git bisect` across your per-step commits finds the step.
- DOM contract differs: the diff names the id, field or link; restore it.
- Residue remains: fix the text, or justify it in `VERIFICATION.md` (for example a required
  copyright line inside a source header).

## VERIFICATION.md skeleton

```markdown
# Verification - {{BRAND}} rebrand of {{ORIGINAL}} at {{UPSTREAM_SHA}}
| Check | Result | Evidence |
|---|---|---|
| Diff audit | PASS / REVIEW (n items, each explained below) | verify_unchanged output |
| Build parity | same (exit 0 / 0) | command + tails |
| Test parity | same (N passed / N passed) | command + tails |
| DOM contract | identical on N routes, 0 new console errors | screenshots folder |
| Residue | 0 user-facing, 0 claims | brand_scan output |
Baseline failures inherited from upstream: {{LIST_OR_NONE}}
```
