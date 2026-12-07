# Outline patterns and the outline format

## The outline JSON (input to every renderer)

`scripts/repo_outline.py` writes it; you edit it; `scripts/outline_to_pptx.py` renders it. Hand-
written outlines use the same shape (see `examples/fieldnote-outline.json`).

```json
{
  "meta":   {"title": "...", "template": "overview", "audience": "...", "repo_url": "https://..."},
  "slides": [ {"type": "bullets", "title": "...", "bullets": ["..."], "notes": "...", "todo": "..."} ]
}
```

| `type` | Fields | Notes |
|---|---|---|
| `cover` | `title`, `subtitle`, `meta` | Dark by default (`cover_dark` in the theme) |
| `section` | `title`, `subtitle` | Divider between parts |
| `bullets` | `title`, `bullets` | A bullet is a string or `{"text": "...", "level": 1}`; at most 6 |
| `stats` | `title`, `stats: [{value, label}]` | Up to 4 cards; only numbers with a source |
| `table` | `title`, `columns`, `rows` | Native table; row heights estimated from the longest cell |
| `code` | `title`, `language`, `code` | Up to 22 lines, monospace on a dark panel |
| `diagram` | `title`, `nodes`, `caption` | 2 to 6 boxes joined by glued arrows, left to right |
| `closing` | `title`, `subtitle`, `meta` | Repo URL or contact |

Every slide may carry `notes` (speaker notes; say where the content came from) and `todo` (what a
human must supply). The renderer copies `todo` into the notes as `TODO:` and lists them at the end;
`--strict` fails while any remain. Arabic text in any field is detected and set right-to-left.

## Templates in `repo_outline.py`

| Template | Slides | When |
|---|---|---|
| `overview` | cover, problem, features, map, stack, install, usage, stats, next, closing | Default; mixed audience |
| `deep-dive` | cover, problem, map, stack, tree, usage, stats, recent, next, closing | Engineers who will read the code |
| `release` | cover, recent, features, install, next, closing | What shipped since the last tag |
| `lightning` | cover, problem, features, usage, install, closing | 5 minutes |
| `onboarding` | cover, problem, tree, map, stack, install, stats, recent, closing | New team members |

`map` is a diagram only when the repo shows at least two real top-level components; otherwise it
is left out rather than invented.

## Longer patterns to build by hand

**Conference talk (20-30 min, 15-20 slides).** Title; who is speaking and why; the problem with a
concrete example (2-3 slides); the project in one sentence; architecture (2-3); one slide per key
feature with 5-10 lines of code; demo set-up slide; results (only measured ones); lessons learned;
roadmap; how to contribute; questions with the repo URL large.

**Stakeholder update (10-15 min, 8-12 slides).** Three-line summary; done since last update;
current architecture; metrics with dates; new features (2-3); blockers; next milestone; what you
need; discussion.

**Onboarding (12-18 slides).** Why it exists; repository tour; architecture with
responsibilities; stack with versions; local set-up step by step; entry-point walkthrough; two key
modules; testing; CI/CD; configuration; common tasks; debugging tips; contributing; where to ask.

## Where each fact comes from

| Fact | Source | Trust |
|---|---|---|
| Name, tagline, features, install, usage | README, package manifest | Author's words; keep verbatim |
| Languages, layout, tests, CI, Docker | The file tree | Measured |
| Commits, contributors, tags, recent changes | `git log`, `git tag` | Measured; say "as of <date>" |
| Stars, forks, open issues | `gh api repos/<owner>/<repo>` | Changes daily; date it |
| Licence | LICENSE file and manifest field | Quote the SPDX id |
| Problem, audience pain, roadmap, impact | People | Never infer; mark `todo` |

Do not present a stars count, adoption number, benchmark or customer quote that you did not read
from a source in the same session. Commit counts are not users.

## Slide design rules

1. One idea per slide; at most 6 bullets; titles say the point, not the topic.
2. Code: 5-15 lines, trimmed to the essential logic; cite the file path in the notes.
3. Diagrams over paragraphs for architecture and flow.
4. Body text 20 pt or larger for a room; detail goes in speaker notes.
5. Use the project's or the presenter's brand colours, with body text at 4.5:1 contrast or better.
6. A dark cover and closing with light content slides reads well on projectors and prints well.
