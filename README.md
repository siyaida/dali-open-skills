# Dali Open Skills

**18 Claude Code skills distilled from real, paid production work.** Brand films rendered in Blender on
rented GPUs, multilingual brand packs from a single logo, cinematic scroll sites, AI story films, analytics
wiring, QA runs, SEO and AI-search audits, and the unglamorous ops jobs in between.

Each skill carries the gotchas that cost money or a client deadline to learn, so you don't pay for them twice.
Every example uses a [fictional brand](docs/FICTIONAL-BRANDS.md). MIT licensed.

```text
/plugin marketplace add siyaida/dali-open-skills
/plugin install brand-and-media@dali-open-skills
```

---

## The skills

### brand-and-media: films, brand packs, AI video

| Skill | In → out |
|---|---|
| [blender-brand-film](skills/blender-brand-film/) | A logo (and optionally a photo, with consent) → a 45–60 s, 4K, fully code-generated 3D brand film with an original score, rendered on rented GPUs |
| [logo-to-brand-pack](skills/logo-to-brand-pack/) | One logo image → brand kit, copy in 2+ languages, 3D logo bumper, company-profile PDFs, brand films and a website, delivered through a gated hub |
| [storyvid-pipeline](skills/storyvid-pipeline/) | A folder and a story → a free ffmpeg animatic first, then the AI story film, from one `shots.py` |
| [promo-video-pack](skills/promo-video-pack/) | A YouTube style reference + your repo → a bilingual, multi-format launch video pack in Remotion |
| [higgsfield-cinema](skills/higgsfield-cinema/) | A script → a character-consistent cinematic short on Higgsfield, with dialect voice-over and music |

### web-builds: sites, rebrands, decks

| Skill | In → out |
|---|---|
| [product-to-cinematic-site](skills/product-to-cinematic-site/) | Any product source → a localized, beat-based cinematic scroll site (RTL included) with its logo system |
| [3d-websites](skills/3d-websites/) | An idea → a Three.js / React Three Fiber experience that stays fast on phones and works without WebGL |
| [website-redesigner](skills/website-redesigner/) | An existing site URL → a modern rebuild with before/after evidence and SEO preserved |
| [repo-rebrander](skills/repo-rebrander/) | A public repo + a `brand.json` → a rebranded, deploy-ready private fork with behaviour proven unchanged |
| [repo-to-presentation](skills/repo-to-presentation/) | A repo → a slide deck in Marp, Slidev, reveal.js or an editable PowerPoint |

### product-engineering: ship, measure, test, audit

| Skill | In → out |
|---|---|
| [posthog-integration-studio](skills/posthog-integration-studio/) | A SaaS codebase → PostHog wired end to end (events, flags, replay, errors, LLM analytics) + a cookbook |
| [emergent-liberator](skills/emergent-liberator/) | An emergent.sh-generated repo → an independent, tested, Docker-deployable app |
| [oss-to-product](skills/oss-to-product/) | A mature open-source project → a sellable self-hosted product that runs, is legal to resell and carries your brand |
| [ai-solution-auditor](skills/ai-solution-auditor/) | An AI product → an eight-agent audit (site, back office, infra, AI layer, competitors), a roadmap and a report |
| [issue-qa-runner](skills/issue-qa-runner/) | A test pack written as GitLab or GitHub issues → each case run in Chrome and its verdict written back |

### growth-and-ops: visibility, CRM, servers

| Skill | In → out |
|---|---|
| [seo-geo-audit](skills/seo-geo-audit/) | Any website → an SEO and AI-search (GEO) baseline, then rechecks that diff against it and map failures to tickets |
| [twenty-apollo-bridge](skills/twenty-apollo-bridge/) | Apollo.io prospecting → clean, deduplicated people and companies in Twenty CRM, with a preview before any write |
| [vps-retire-project](skills/vps-retire-project/) | A project you want off a server → a verified, restore-complete backup, then a gated erase |

---

## Install

### As Claude Code plugins (recommended)

```text
/plugin marketplace add siyaida/dali-open-skills
/plugin install brand-and-media@dali-open-skills
/plugin install web-builds@dali-open-skills
/plugin install product-engineering@dali-open-skills
/plugin install growth-and-ops@dali-open-skills
```

Install only the groups you want. Plugin skills are namespaced, for example `/web-builds:3d-websites`,
and Claude also picks them up automatically from what you ask.

### One skill, by hand

```bash
git clone https://github.com/siyaida/dali-open-skills.git
cp -r dali-open-skills/skills/seo-geo-audit ~/.claude/skills/
```

On Windows (PowerShell): `Copy-Item -Recurse dali-open-skills\skills\seo-geo-audit $HOME\.claude\skills\`.

A few skills ship their own subagents in an `agents/` folder. The plugin install registers them. By hand,
copy them to `~/.claude/agents/`, or skip that: each skill falls back to general-purpose subagents that
read the same prompt files.

---

## How these skills behave

- **Pilot before you pay.** Skills that call paid APIs ask for a spending cap first, run a free dry run or
  animatic, report spend as they go, and resume from checkpoints instead of re-billing.
- **Gates on anything outward-facing.** Deploys, deletes, sends, CRM writes and public pushes stop for an
  explicit yes.
- **Honest output.** Facts about real companies are sourced or marked as placeholders; nothing is
  invented to fill a slide.
- **Dated facts.** Model names, versions and prices carry a "verified" date. Vendors move fast; when a
  skill is stale, it tells you where to check, and an issue here gets it fixed.
- **Portable.** Standard `SKILL.md` frontmatter, relative paths through `${CLAUDE_SKILL_DIR}`, secrets
  from environment variables, scripts that run on Windows, macOS and Linux.

## Repository layout

```text
skills/<name>/
  SKILL.md        what Claude reads: the workflow, short
  README.md       what you read: outputs, requirements, gotchas, limits
  CHANGELOG.md
  references/     detail Claude loads only when needed
  scripts/        runnable helpers (--help, --dry-run where it matters)
  agents/         subagent definitions, where the skill uses a team
  examples/       small outputs for a fictional brand
.claude-plugin/marketplace.json   the four plugin groups
scripts/validate_skills.py        the checks CI runs on every push
docs/FICTIONAL-BRANDS.md          the invented brands used in examples
```

## Contributing

Bug reports from real runs are the most useful thing you can send, especially "the vendor renamed this
model" reports. See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
pip install pyyaml && python scripts/validate_skills.py
```

## Licence and author

[MIT](LICENSE). Made by Dali Belajouza. The skills come from client and product work at
[SiyadaTech](https://siyadatech.com); the examples are fictional and no client material is included.
