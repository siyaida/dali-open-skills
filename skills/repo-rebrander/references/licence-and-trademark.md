# Licence and trademark gate

**Not legal advice.** A checklist to catch risk before you spend effort. For anything you will
sell or deploy for others, have a lawyer read the licence files.

## Run it

1. `python ${CLAUDE_SKILL_DIR}/scripts/licence_scan.py .` - every licence file, its family,
   riders, open-core folders, package licence fields, install hooks.
2. `gh api repos/OWNER/REPO --jq .license.spdx_id` - `NOASSERTION` on a standard-looking file
   usually means added terms. Read the whole file.
3. Read every file the scan lists, and any `TRADEMARK*` file or trademark page.

## Licence table (verified 2026-12)

| Licence | Rebrand? | You must | Watch out |
|---|---|---|---|
| MIT, ISC | Yes | Keep the copyright line and licence text | - |
| BSD-2-Clause | Yes | Keep copyright and licence text | - |
| BSD-3-Clause | Yes | As BSD-2 | Do not use the original authors' names to endorse or promote |
| Apache-2.0 | Yes | Keep LICENSE; keep NOTICE content and append yours; mark changed files | Section 6: no trademark rights granted |
| Unlicense, CC0-1.0 | Yes | Nothing; credit anyway | CC0 does not license patents or trademarks |
| MPL-2.0 | Yes | Changed MPL files stay MPL, keep their headers, share their source with recipients | File-level copyleft |
| LGPL-2.1 / 3.0 | Yes | Changes to the library stay LGPL; allow relinking | - |
| GPL-2.0 / 3.0 | Yes, conditions | Same licence for the whole work; source to anyone you give binaries; state changes | Cannot become proprietary |
| AGPL-3.0 | Yes, conditions | As GPL, plus: users of a modified version over a network must be offered its source | A rebrand is a modification. A private repo does not satisfy this for a public deployment |
| Standard licence + added terms | Stop | Read every added clause; ask the copyright holder | Common: "no commercial use", user-count caps, Commons Clause |
| BUSL-1.1, SSPL-1.0, Elastic-2.0, FSL, Sustainable Use, PolyForm | Stop | Read the terms; usually no resale or hosting for others | Not open source under the OSI definition |
| Folder with its own commercial licence (`ee/`, `enterprise/`) | Core only | Keep the folder out of production use, or license it | The build often imports it |
| No licence | No | Ask the owner to add one, in writing | Public on GitHub is not permission |

## The trademark rule

1. **Remove the original's marks from your product identity**: product name, logo, icon,
   wordmark, mascot, distinctive screenshots, domain names, social handles.
2. **Your new names must not contain the original's mark** - repo name, package `name`, page
   titles, app store names. Name the brand and the purpose (`lumora-whiteboard`), not the
   original (`lumora-<original>`).
3. **Keep required attribution**: `LICENSE` unchanged, copyright notices in source headers,
   Apache `NOTICE` content, and `ATTRIBUTION.md` (below). A factual "based on X" in the README and
   `ATTRIBUTION.md` is attribution, not branding.
4. **No endorsement**: never "official", "certified by", "the X team's", or the original's logo
   next to yours.
5. If the project publishes a trademark policy, it wins over these defaults.

## ATTRIBUTION.md template

```markdown
# Attribution

This project is based on **{{ORIGINAL_NAME}}**.

- Original repository: {{ORIGINAL_URL}}
- Original authors: {{ORIGINAL_AUTHORS}}
- Original licence: {{LICENCE}} (full text in LICENSE, unchanged)
- Original copyright: {{COPYRIGHT_LINES}}
- Based on commit: {{UPSTREAM_SHA}} (tag `upstream-base`)

## Changes by {{BRAND_LEGAL_NAME}}

- Visual identity: name, logo, colours, typography, icons.
- Interface polish: {{ENHANCEMENTS}}.
- Documentation and deployment configuration.

Behaviour is unchanged; see VERIFICATION.md for the evidence.

{{ORIGINAL_NAME}} is a trademark of its owner. This project is not affiliated with or endorsed
by the original authors. It is distributed under the same {{LICENCE}} licence.
```

## Copyleft and private repositories

- Keeping GPL or AGPL code in a private repo for internal use is fine.
- Giving someone a binary, image or app bundle means giving them the source (or a written
  offer) under the same licence.
- Deploying a modified AGPL app that others use over a network means offering them the source of
  the version they use: a "Source" link in the running app to an archive of the exact commit.
