<a href="#the-skills"><img src="assets/readme/hero.svg" width="100%" alt="Dali Open Skills: 18 Claude Code skills, pictured as a row of miniature dioramas on a workbench at night"></a>

<p align="center">
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-F2B84B?style=flat-square&labelColor=0B0D12"></a>
  <a href=".claude-plugin/marketplace.json"><img alt="Claude Code plugin marketplace" src="https://img.shields.io/badge/Claude_Code-plugin_marketplace-5B8CFF?style=flat-square&labelColor=0B0D12"></a>
  <a href="#the-skills"><img alt="18 skills" src="https://img.shields.io/badge/skills-18-3DD6B5?style=flat-square&labelColor=0B0D12"></a>
  <a href="#the-skills"><img alt="37 subagents" src="https://img.shields.io/badge/subagents-37-FF6F59?style=flat-square&labelColor=0B0D12"></a>
  <a href="#how-every-skill-behaves"><img alt="Facts verified December 2026" src="https://img.shields.io/badge/facts_verified-2026--12-F6F4EF?style=flat-square&labelColor=0B0D12"></a>
</p>

<h3 align="center">Skills that were paid for once, so you don't pay for them twice.</h3>

<p align="center">
  Brand films rendered in Blender on rented GPUs. Brand packs in three languages from one logo.<br>
  Cinematic scroll sites, AI story films, analytics wiring, QA runs, SEO and AI-search audits,<br>
  and the unglamorous ops jobs in between. Each skill carries the gotchas that cost real money<br>
  or a client deadline to learn.
</p>

<p align="center">
  <a href="#install"><b>Install</b></a>&nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#the-skills"><b>The 18 skills</b></a>&nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#real-output-not-mockups"><b>Real output</b></a>&nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#how-every-skill-behaves"><b>How they behave</b></a>&nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#the-cast"><b>The cast</b></a>&nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#contributing"><b>Contributing</b></a>
</p>

<br>

## Install

<img src="assets/readme/install.svg" width="100%" alt="A terminal: /plugin marketplace add siyaida/dali-open-skills, /plugin install web-builds@dali-open-skills, then a plain request that the product-to-cinematic-site skill picks up">

```text
/plugin marketplace add siyaida/dali-open-skills
/plugin install brand-and-media@dali-open-skills
/plugin install web-builds@dali-open-skills
/plugin install product-engineering@dali-open-skills
/plugin install growth-and-ops@dali-open-skills
```

Install only the groups you want. Plugin skills are namespaced (`/web-builds:3d-websites`), and Claude
also picks them up on its own from what you ask.

<details>
<summary><b>One skill, by hand</b></summary>
<br>

```bash
git clone https://github.com/siyaida/dali-open-skills.git
cp -r dali-open-skills/skills/seo-geo-audit ~/.claude/skills/
```

On Windows (PowerShell): `Copy-Item -Recurse dali-open-skills\skills\seo-geo-audit $HOME\.claude\skills\`

A few skills ship their own subagents in an `agents/` folder. The plugin install registers them. By hand,
copy them to `~/.claude/agents/`, or skip that: each skill falls back to general-purpose subagents that
read the same prompt files.

</details>

<br>

## The skills

<a href="#install"><img src="assets/readme/plugin-brand-and-media.svg" width="100%" alt="Plugin 01 of 04: Brand and media, 5 skills"></a>

```text
/plugin install brand-and-media@dali-open-skills
```

<table>
<tr>
<td width="33%" valign="top">
<a href="skills/blender-brand-film/"><img src="assets/readme/cards/blender-brand-film.webp" width="260" alt="A miniature film crew lowering a sculpted logo onto a desk set"></a>
<br><a href="skills/blender-brand-film/"><b>blender-brand-film</b></a>
<br><sub>A logo → a 45–60 s, 4K, fully code-generated 3D brand film with an original score, rendered on rented GPUs. Free local preview first.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/logo-to-brand-pack/"><img src="assets/readme/cards/logo-to-brand-pack.webp" width="260" alt="A lacquered emblem with a fan of tiny brand items around it"></a>
<br><a href="skills/logo-to-brand-pack/"><b>logo-to-brand-pack</b></a>
<br><sub>One logo → brand kit, copy in 2+ languages, 3D bumper, profile PDFs, films and a website, behind a gated hub.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/storyvid-pipeline/"><img src="assets/readme/cards/storyvid-pipeline.webp" width="260" alt="A storyboard strip turning into film and curling into a projector"></a>
<br><a href="skills/storyvid-pipeline/"><b>storyvid-pipeline</b></a>
<br><sub>A story → a free ffmpeg animatic first, then the AI story film, all from one <code>shots.py</code>.</sub>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<a href="skills/promo-video-pack/"><img src="assets/readme/cards/promo-video-pack.webp" width="260" alt="Three tiny screens in portrait, square and wide formats beside an editing desk"></a>
<br><a href="skills/promo-video-pack/"><b>promo-video-pack</b></a>
<br><sub>A style reference + your repo → a bilingual, multi-format launch video pack in Remotion.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/higgsfield-cinema/"><img src="assets/readme/cards/higgsfield-cinema.webp" width="260" alt="A tiny camera crane over a rain-soaked night street set"></a>
<br><a href="skills/higgsfield-cinema/"><b>higgsfield-cinema</b></a>
<br><sub>A script → a character-consistent cinematic short on Higgsfield, with dialect voice-over and music.</sub>
</td>
<td width="33%" valign="middle">
<sub><b>VERIFIED STACK&nbsp;·&nbsp;2026-12</b></sub>
<br><sub>Blender 5.3 · Cycles on Runpod · ElevenLabs <code>eleven_v4</code> and <code>music_v2_5</code> · Seedance 2.5 · Remotion 4 · FFmpeg</sub>
<br><br><sub>Every paid step asks for a cap and shows a free dry run first.</sub>
</td>
</tr>
</table>

<br>

<a href="#install"><img src="assets/readme/plugin-web-builds.svg" width="100%" alt="Plugin 02 of 04: Web builds, 5 skills and 9 subagents"></a>

```text
/plugin install web-builds@dali-open-skills
```

<table>
<tr>
<td width="33%" valign="top">
<a href="skills/product-to-cinematic-site/"><img src="assets/readme/cards/product-to-cinematic-site.webp" width="260" alt="A perfume bottle whose mist becomes the sections of a web page"></a>
<br><a href="skills/product-to-cinematic-site/"><b>product-to-cinematic-site</b></a>
<br><sub>Any product source → a localized, beat-based cinematic scroll site (RTL included) with its logo system.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/3d-websites/"><img src="assets/readme/cards/3d-websites.webp" width="260" alt="A low-poly island rising out of a browser window"></a>
<br><a href="skills/3d-websites/"><b>3d-websites</b></a>
<br><sub>An idea → a Three.js or React Three Fiber experience that stays fast on phones and works without WebGL.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/website-redesigner/"><img src="assets/readme/cards/website-redesigner.webp" width="260" alt="Builders swapping grey cardboard panels for glowing glass"></a>
<br><a href="skills/website-redesigner/"><b>website-redesigner</b></a>
<br><sub>An existing site → a modern rebuild with before/after evidence and its SEO preserved.</sub>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<a href="skills/repo-rebrander/"><img src="assets/readme/cards/repo-rebrander.webp" width="260" alt="Two figurines repainting a folder-shaped building in new colours"></a>
<br><a href="skills/repo-rebrander/"><b>repo-rebrander</b></a>
<br><sub>A public repo + a <code>brand.json</code> → a rebranded, deploy-ready private fork, behaviour proven unchanged.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/repo-to-presentation/"><img src="assets/readme/cards/repo-to-presentation.webp" width="260" alt="A tiny projector showing a chart to an audience of four"></a>
<br><a href="skills/repo-to-presentation/"><b>repo-to-presentation</b></a>
<br><sub>A repo → a deck in Marp, Slidev, reveal.js or a genuinely editable PowerPoint (native shapes, no screenshots).</sub>
</td>
<td width="33%" valign="middle">
<sub><b>VERIFIED STACK&nbsp;·&nbsp;2026-12</b></sub>
<br><sub>Three.js 0.187 · React Three Fiber · GSAP 3.15 · Vite 8 · Astro + Tailwind · python-pptx</sub>
<br><br><sub>Both 3D starters and the Maison Nadi example site build as shipped.</sub>
</td>
</tr>
</table>

<br>

<a href="#install"><img src="assets/readme/plugin-product-engineering.svg" width="100%" alt="Plugin 03 of 04: Product engineering, 5 skills and 28 subagents"></a>

```text
/plugin install product-engineering@dali-open-skills
```

<table>
<tr>
<td width="33%" valign="top">
<a href="skills/posthog-integration-studio/"><img src="assets/readme/cards/posthog-integration-studio.webp" width="260" alt="A tiny lab of glass funnels pouring into beakers beside a glowing bar chart"></a>
<br><a href="skills/posthog-integration-studio/"><b>posthog-integration-studio</b></a>
<br><sub>A SaaS codebase → PostHog wired end to end: events, flags, replay, errors, LLM analytics, plus a cookbook.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/emergent-liberator/"><img src="assets/readme/cards/emergent-liberator.webp" width="260" alt="A glowing cube carried out of a broken bell jar toward a server rack"></a>
<br><a href="skills/emergent-liberator/"><b>emergent-liberator</b></a>
<br><sub>An emergent.sh-generated repo → an independent, tested, Docker-deployable app.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/oss-to-product/"><img src="assets/readme/cards/oss-to-product.webp" width="260" alt="Loose gears on one side, a finished device in a box on the other, a sealed scroll between"></a>
<br><a href="skills/oss-to-product/"><b>oss-to-product</b></a>
<br><sub>A mature open-source project → a sellable self-hosted product that runs, is legal to resell and carries your brand.</sub>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<a href="skills/ai-solution-auditor/"><img src="assets/readme/cards/ai-solution-auditor.webp" width="260" alt="Inspectors with a giant magnifying glass over a server, circuit and neural-network tower"></a>
<br><a href="skills/ai-solution-auditor/"><b>ai-solution-auditor</b></a>
<br><sub>An AI product → an eight-agent audit (site, back office, infra, AI layer, competitors), a roadmap and a write-up.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/issue-qa-runner/"><img src="assets/readme/cards/issue-qa-runner.webp" width="260" alt="Tiny robots stamping test cards on a corkboard with green and red seals"></a>
<br><a href="skills/issue-qa-runner/"><b>issue-qa-runner</b></a>
<br><sub>A test pack written as GitLab or GitHub issues → each case run in Chrome, its verdict written back.</sub>
</td>
<td width="33%" valign="middle">
<sub><b>VERIFIED STACK&nbsp;·&nbsp;2026-12</b></sub>
<br><sub>posthog-js 1.457 · posthog-node 6.7 · posthog (Python) 8.13 · @posthog/ai 8.24 · FastAPI · MongoDB · Docker</sub>
<br><br><sub>A licence gate runs before any build: no licence, source-available terms or a commercial rider stops the run until you decide.</sub>
</td>
</tr>
</table>

<br>

<a href="#install"><img src="assets/readme/plugin-growth-and-ops.svg" width="100%" alt="Plugin 04 of 04: Growth and ops, 3 skills"></a>

```text
/plugin install growth-and-ops@dali-open-skills
```

<table>
<tr>
<td width="33%" valign="top">
<a href="skills/seo-geo-audit/"><img src="assets/readme/cards/seo-geo-audit.webp" width="260" alt="A lighthouse sweeping its beam over a sea of paper cards, small drones reading them"></a>
<br><a href="skills/seo-geo-audit/"><b>seo-geo-audit</b></a>
<br><sub>Any website → an SEO and AI-search (GEO) baseline: 57 checks, 17 AI crawlers. Rechecks diff against it and map failures to your tickets.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/twenty-apollo-bridge/"><img src="assets/readme/cards/twenty-apollo-bridge.webp" width="260" alt="A brass bridge between two islands with a checkpoint sorting duplicate cards"></a>
<br><a href="skills/twenty-apollo-bridge/"><b>twenty-apollo-bridge</b></a>
<br><sub>Apollo.io prospecting → clean, deduplicated people and companies in Twenty CRM, previewed before any write.</sub>
</td>
<td width="33%" valign="top">
<a href="skills/vps-retire-project/"><img src="assets/readme/cards/vps-retire-project.webp" width="260" alt="A server rack packed into a padded crate, a vial of data on a cushion beside it"></a>
<br><a href="skills/vps-retire-project/"><b>vps-retire-project</b></a>
<br><sub>A project you want off a server → a verified, restore-complete backup first, then a gated erase.</sub>
</td>
</tr>
</table>

<br>

## Real output, not mockups

Captured on a local machine from this repository's own examples. No retouching.

<img src="assets/readme/proof/maison-nadi-scroll.webp" width="100%" alt="Scrolling through the Maison Nadi example site: a fragrance-for-linen story told in full-screen beats">
<p align="center"><sub><b>product-to-cinematic-site</b>&nbsp;·&nbsp;the Maison Nadi example, built from <a href="skills/product-to-cinematic-site/examples/maison-nadi/"><code>examples/maison-nadi</code></a> and scrolled in Chromium</sub></p>

<table>
<tr>
<td width="50%" valign="top">
<img src="assets/readme/proof/3d-starter.webp" width="100%" alt="The 3d-websites starter scene running in a browser">
<br><sub><b>3d-websites</b>&nbsp;·&nbsp;a starter from <a href="skills/3d-websites/"><code>skills/3d-websites</code></a>, as shipped</sub>
</td>
<td width="50%" valign="top">
<img src="assets/readme/proof/seo-audit-terminal.svg" width="100%" alt="Terminal output of seo-geo-audit run against the local Maison Nadi build">
<br><sub><b>seo-geo-audit</b>&nbsp;·&nbsp;a real audit of the local Maison Nadi build</sub>
</td>
</tr>
</table>

<br>

## How every skill behaves

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#11141B", "primaryTextColor": "#F6F4EF", "primaryBorderColor": "#5B8CFF", "lineColor": "#F2B84B", "secondaryColor": "#11141B", "tertiaryColor": "#11141B", "edgeLabelBackground": "#0B0D12", "fontFamily": "Inter, Segoe UI, Helvetica, sans-serif", "fontSize": "15px"}}}%%
flowchart LR
    A(["You ask<br/>in plain words"]) --> B["Free pass first<br/>dry run · animatic · preview"]
    B --> C{"Costs<br/>money?"}
    C -- yes --> D["Spending cap<br/>and your yes"]
    C -- no --> E
    D --> E["Builds with checkpoints<br/>never bills twice"]
    E --> F{"Leaves your<br/>machine?"}
    F -- yes --> G["Stops for<br/>your yes"]
    F -- no --> H
    G --> H["Checks its own work<br/>looks · levels · tests"]
    H --> I(["Delivered with<br/>the real costs"])
```

- **Pilot before you pay.** Skills that call paid APIs ask for a spending cap first, run a free dry run or
  animatic, report spend as they go, and resume from checkpoints instead of re-billing.
- **Gates on anything outward-facing.** Deploys, deletes, sends, CRM writes and public pushes stop for an
  explicit yes. Nothing runs with permission checks switched off.
- **Honest output.** Facts about real companies are sourced or marked as placeholders. Nothing is
  invented to fill a slide.
- **Dated facts.** Model names, versions and prices carry a "verified" date. Vendors move fast: when a
  skill goes stale, it tells you where to check, and an issue here gets it fixed.
- **Portable.** Standard `SKILL.md` frontmatter, relative paths through `${CLAUDE_SKILL_DIR}`, secrets
  from environment variables, scripts that run on Windows, macOS and Linux.

<br>

## The cast

<img src="assets/readme/cast.svg" width="100%" alt="The six fictional brands: Lumora, an AI studio; Qistas, a law firm; Orme, a contractor; Maison Nadi, a fragrance house; Drape, a try-on app; Fieldnote, a tender-writing SaaS">

Every example in this repository stars one of six [invented brands](docs/FICTIONAL-BRANDS.md), in English,
Arabic and French. Domains end in `.example`, phone numbers sit in the fictional `+1 555 01xx` range, and
no real logo, photo or voice ships. The skills came from real client work; the clients stay out of it.

<br>

## Contributing

Bug reports from real runs are the most useful thing you can send, especially "the vendor renamed this
model" reports. See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
pip install pyyaml && python scripts/validate_skills.py
```

<details>
<summary><b>Repository layout</b></summary>
<br>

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
assets/readme/                    the pictures on this page
```

</details>

## Licence and author

[MIT](LICENSE). Made by Dali Belajouza. The skills come from real client and product work; the
examples are fictional and no client material is included.

<sub>The miniatures on this page are AI-generated. Lettering is set in Instrument Serif, Inter, JetBrains Mono
and IBM Plex Sans Arabic (SIL Open Font License) and converted to outlines.</sub>
