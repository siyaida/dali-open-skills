# README, private repo, upstream sync

## Remotes and branches

| Name | Points to | Used for |
|---|---|---|
| `upstream` | the original repo, push disabled | fetching updates only |
| `origin` | the brand's private repo | pushing the rebrand |
| `upstream-base` (tag) | the commit you started from | verification baseline |
| `rebrand` (branch) | all your work | default branch of the new repo |

`git remote set-url --push upstream DISABLED` makes an accidental push to the original fail.

## README template

```markdown
# {{PRODUCT_NAME}}

> {{ONE_LINE_PURPOSE}}

{{TWO_SENTENCES_ON_WHAT_IT_DOES}}

## What is different from the original
- Visual identity of {{BRAND}}: name, logo, colours, typography.
- Interface polish: {{ENHANCEMENTS}}.
- Behaviour unchanged, with evidence in VERIFICATION.md.

## Getting started
{{INSTALL_AND_RUN_COMMANDS - unchanged from upstream unless names changed}}

## Configuration
Environment variables are listed in `.env.example`.

## Deploy
{{DEPLOY_STEPS for the chosen target}}

## Staying in sync with the original
See "Upstream sync" below.

## Credits and licence
Based on {{ORIGINAL_NAME}} ({{ORIGINAL_URL}}) by {{ORIGINAL_AUTHORS}}, licensed under
{{LICENCE}}. See ATTRIBUTION.md. This version is distributed under the same licence; see LICENSE.
```

## Creating the private repo (only after an explicit yes)

Show the user first: `<owner>/<name>`, visibility `private`, branch `rebrand`, file count
(`git ls-files | wc -l`), and the three verification verdicts. Then:

```bash
gh repo create <owner>/<name> --private --source . --remote origin \
  --description "<Brand>'s edition of an open-source <purpose> app"
git push -u origin rebrand
gh repo edit <owner>/<name> --default-branch rebrand
```

Do not add `--public` unless the user asks for it in so many words. For AGPL code that will be
deployed for others, remind the user about the source offer.

Commit messages: keep them factual ("Rebrand: tokens and colour system", "Rebrand: icons"). Use
the brand's git identity set with `git config` inside this repo, never `--global`.

## Upstream sync (when asked: "sync", "pull the latest from the original")

```bash
git fetch upstream
git log --oneline --no-merges rebrand..upstream/HEAD      # what is new upstream
git merge upstream/HEAD --no-edit                          # or the upstream default branch name
```

Resolve conflicts by category:

| File kind | Resolution |
|---|---|
| Brand-only (README, logos, favicons, brand CSS, ATTRIBUTION) | keep ours: `git checkout --ours <file>` |
| Logic-only (API, models, utils, tests) | take theirs: `git checkout --theirs <file>` |
| Mixed (a component with text and logic) | merge by hand: keep their logic, re-apply our text and classes |

Then:

1. Re-run the brand scan: upstream may have added pages with its name.
2. Re-run the three verification checks against the new upstream commit
   (`git tag -f upstream-base upstream/HEAD` first, so the baseline moves with you).
3. Commit, tag `upstream-sync-YYYYMMDD`, and push only after the user confirms.
