# Contributing

Issues and pull requests are welcome: bug reports from real runs, gotchas you hit, model or API changes
that made a skill stale, and new examples.

## The rules every skill follows

1. **Portable frontmatter.** Only `name`, `description`, `license`, `compatibility`, `metadata` (and
   optionally `allowed-tools`). `name` equals the folder name, kebab-case, 64 characters or fewer.
   `description` is 1024 characters or fewer, has no `<` or `>`, and says what the skill does and when to
   use it, with the phrases people actually type.
2. **A short SKILL.md.** 500 lines at most. Detail goes in `references/`, one level deep, each file linked
   from SKILL.md with a line saying when to read it.
3. **Relative paths only.** Bundled files are referenced as `${CLAUDE_SKILL_DIR}/scripts/...`. No
   absolute paths, no author-specific hosts, accounts or IDs.
4. **Secrets from the environment.** Never in files, never printed.
5. **Money and side effects behind gates.** Paid APIs ask for a spending cap first and offer a free
   dry run or pilot. Deploys, deletes, sends and pushes need an explicit confirmation step.
6. **Dated facts.** Model names, versions and prices carry a "verified YYYY-MM" note, or are phrased so the
   reader checks the live source.
7. **Fictional examples.** Use the brands in [docs/FICTIONAL-BRANDS.md](docs/FICTIONAL-BRANDS.md), with
   `.example` domains and `+1 555 01xx` phone numbers. No real client data, logos, photos or voices.
8. **README.md and CHANGELOG.md** in every skill folder. The README follows the same sections as the
   others: what you get, example, requirements, install, how it works, gotchas, limits, origin.

## Before you open a pull request

```bash
pip install pyyaml
python scripts/validate_skills.py          # frontmatter, links, paths, marketplace
python -m compileall -q skills scripts     # Python scripts compile
claude plugin validate .                   # optional: Claude Code's own manifest check
```

New skills must also be added to a plugin in `.claude-plugin/marketplace.json` and to the catalogue in
the root `README.md`. The catalogue shows a card for each skill: a 720×480 WebP in `assets/readme/cards/`,
in the same miniature-diorama style (a scene on a dark walnut plinth, no text or logos). If you can't make
one, say so in the pull request and the maintainer will add it.

## Reporting a stale skill

Open an issue with the skill name, what you ran, what the skill said, and what actually happened
(error text, the provider's current docs link). Vendors change model names and parameters often; these
reports are the most useful contribution.
