#!/usr/bin/env python3
"""Regenerate .claude-plugin/marketplace.json from the skill folders.

Each plugin groups several skills. Subagents shipped in skills/<name>/agents/*.md are
registered with the plugin that contains the skill. Edit GROUPS to move a skill.

Usage: python scripts/build_marketplace.py [--check]
  --check  exit 1 if the file on disk differs from what would be generated (used in CI).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".claude-plugin" / "marketplace.json"
VERSION = "2.0.0"

GROUPS = {
    "brand-and-media": (
        "Brand films in Blender, logo-to-brand-pack, AI story films, promo video packs and cinematic shorts.",
        ["blender-brand-film", "logo-to-brand-pack", "storyvid-pipeline", "promo-video-pack", "higgsfield-cinema"],
        ["video", "blender", "branding", "elevenlabs", "seedance", "remotion"],
    ),
    "web-builds": (
        "Cinematic scroll sites, 3D websites, redesigns, repo rebrands and repo-to-deck.",
        ["product-to-cinematic-site", "3d-websites", "website-redesigner", "repo-rebrander", "repo-to-presentation"],
        ["web", "threejs", "gsap", "redesign", "rebrand", "slides", "pptx"],
    ),
    "product-engineering": (
        "PostHog wiring, emergent.sh liberation, open-source productization, AI product audits and issue-driven QA.",
        ["posthog-integration-studio", "emergent-liberator", "oss-to-product", "ai-solution-auditor", "issue-qa-runner"],
        ["posthog", "analytics", "self-hosting", "licensing", "audit", "qa"],
    ),
    "growth-and-ops": (
        "SEO and AI-search audits for any site, Apollo-to-Twenty CRM seeding, and safe VPS project retirement.",
        ["seo-geo-audit", "twenty-apollo-bridge", "vps-retire-project"],
        ["seo", "geo", "crm", "twenty", "apollo", "backup", "vps"],
    ),
}


def build() -> dict:
    plugins = []
    for name, (description, skills, keywords) in GROUPS.items():
        agents = []
        for skill in skills:
            if not (ROOT / "skills" / skill / "SKILL.md").exists():
                sys.exit(f"missing skill folder: skills/{skill}")
            agents += [f"./{p.relative_to(ROOT).as_posix()}" for p in sorted((ROOT / "skills" / skill / "agents").glob("*.md"))]
        entry = {
            "name": name,
            "description": description,
            "version": VERSION,
            "source": "./",
            "strict": False,
            "license": "MIT",
            "keywords": keywords,
            "skills": [f"./skills/{s}" for s in skills],
        }
        if agents:
            entry["agents"] = agents
        plugins.append(entry)
    return {
        "name": "dali-open-skills",
        "owner": {"name": "Dali Belajouza", "url": "https://github.com/siyaida"},
        "metadata": {
            "description": "Production-tested Claude Code skills for brand films, cinematic sites, product engineering and growth ops.",
            "version": VERSION,
        },
        "plugins": plugins,
    }


def main() -> int:
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print("marketplace.json is out of date: run python scripts/build_marketplace.py")
            return 1
        print("marketplace.json is up to date")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(GROUPS)} plugins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
