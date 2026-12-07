#!/usr/bin/env python3
"""Validate every skill in this repository.

Checks each skills/<name>/ folder against the portable Agent Skills subset
(the same rules as anthropics/skills quick_validate.py) plus this repo's own
conventions, and checks .claude-plugin/marketplace.json against the folders.

Usage:
    python scripts/validate_skills.py            # validate everything
    python scripts/validate_skills.py 3d-websites seo-geo-audit

Exit code 0 = no errors (warnings allowed), 1 = errors found.
Requires PyYAML (pip install pyyaml).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ABS_PATH_RE = re.compile(r"([A-Za-z]:[\\/]+Users[\\/]|/home/[a-z_][a-z0-9_-]*/|/Users/[A-Za-z][A-Za-z0-9_-]*/)")
MD_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
SKILL_DIR_RE = re.compile(r"\$\{CLAUDE_SKILL_DIR\}/([A-Za-z0-9_./-]+)")
TEXT_EXT = {".md", ".py", ".sh", ".ps1", ".js", ".mjs", ".ts", ".tsx", ".json", ".yml", ".yaml", ".html", ".css", ".toml", ".txt"}
MAX_BODY_LINES = 500


def split_frontmatter(text: str) -> tuple[dict | None, str, str | None]:
    if not text.startswith("---"):
        return None, text, "SKILL.md must start with a YAML frontmatter block (---)"
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if not match:
        return None, text, "frontmatter is not closed with ---"
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        return None, match.group(2), f"frontmatter is not valid YAML: {exc}"
    if not isinstance(data, dict):
        return None, match.group(2), "frontmatter must be a mapping"
    return data, match.group(2), None


def check_links(md_file: Path, skill_dir: Path, errors: list[str]) -> None:
    text = md_file.read_text(encoding="utf-8", errors="replace")
    in_code = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        for target in MD_LINK_RE.findall(line):
            if re.match(r"^(https?:|mailto:|#|/)", target):
                continue
            path = target.split("#", 1)[0]
            if path and not (md_file.parent / path).exists():
                errors.append(f"{md_file.relative_to(ROOT)}: broken link -> {target}")
    for rel in SKILL_DIR_RE.findall(text):
        rel = rel.rstrip(".")
        if "*" in rel or "<" in rel:
            continue
        if not (skill_dir / rel).exists():
            errors.append(f"{md_file.relative_to(ROOT)}: missing bundled file ${{CLAUDE_SKILL_DIR}}/{rel}")


def validate_skill(skill_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    rel = skill_dir.relative_to(ROOT)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"{rel}: missing SKILL.md"], warnings

    data, body, err = split_frontmatter(skill_md.read_text(encoding="utf-8"))
    if err:
        return [f"{rel}/SKILL.md: {err}"], warnings

    extra = set(data) - ALLOWED_KEYS
    if extra:
        errors.append(f"{rel}/SKILL.md: unsupported frontmatter keys {sorted(extra)} (portable keys: {sorted(ALLOWED_KEYS)})")

    name = data.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{rel}/SKILL.md: name must be kebab-case, max 64 chars (got {name!r})")
    elif name != skill_dir.name:
        errors.append(f"{rel}/SKILL.md: name {name!r} must match folder {skill_dir.name!r}")

    desc = data.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{rel}/SKILL.md: description is required")
    else:
        if len(desc) > 1024:
            errors.append(f"{rel}/SKILL.md: description is {len(desc)} chars (max 1024)")
        if "<" in desc or ">" in desc:
            errors.append(f"{rel}/SKILL.md: description must not contain < or >")

    comp = data.get("compatibility")
    if comp is not None and (not isinstance(comp, str) or len(comp) > 500):
        errors.append(f"{rel}/SKILL.md: compatibility must be a string of max 500 chars")

    if data.get("license") != "MIT":
        warnings.append(f"{rel}/SKILL.md: license should be MIT")

    meta = data.get("metadata") or {}
    if not isinstance(meta, dict) or "version" not in meta:
        warnings.append(f"{rel}/SKILL.md: add metadata.version")

    body_lines = body.count("\n") + 1
    if body_lines > MAX_BODY_LINES:
        errors.append(f"{rel}/SKILL.md: body is {body_lines} lines (max {MAX_BODY_LINES}); move detail to references/")

    for required in ("README.md", "CHANGELOG.md"):
        if not (skill_dir / required).exists():
            errors.append(f"{rel}: missing {required}")

    for md in [skill_md, skill_dir / "README.md"]:
        if md.exists():
            check_links(md, skill_dir, errors)

    agents_dir = skill_dir / "agents"
    if agents_dir.is_dir():
        for agent in sorted(agents_dir.glob("*.md")):
            adata, _, aerr = split_frontmatter(agent.read_text(encoding="utf-8"))
            if aerr:
                errors.append(f"{agent.relative_to(ROOT)}: {aerr}")
            elif not adata.get("name") or not adata.get("description"):
                errors.append(f"{agent.relative_to(ROOT)}: subagent needs name and description")

    for f in skill_dir.rglob("*"):
        if f.is_file() and f.suffix.lower() in TEXT_EXT and "node_modules" not in f.parts:
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if ABS_PATH_RE.search(line):
                    errors.append(f"{f.relative_to(ROOT)}:{i}: absolute user path")
                    break
        if f.is_dir() and f.name == "node_modules":
            errors.append(f"{f.relative_to(ROOT)}: node_modules must not be committed")

    return errors, warnings


def validate_marketplace(skill_names: set[str]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    path = ROOT / ".claude-plugin" / "marketplace.json"
    if not path.exists():
        return [".claude-plugin/marketplace.json is missing"], warnings
    data = json.loads(path.read_text(encoding="utf-8"))
    listed: list[str] = []
    for plugin in data.get("plugins", []):
        for skill in plugin.get("skills", []):
            if not (ROOT / skill).joinpath("SKILL.md").exists():
                errors.append(f"marketplace: plugin {plugin.get('name')} lists missing skill {skill}")
            listed.append(Path(skill).name)
        for agent in plugin.get("agents", []):
            if not (ROOT / agent).is_file():
                errors.append(f"marketplace: plugin {plugin.get('name')} lists missing agent {agent}")
    dupes = {n for n in listed if listed.count(n) > 1}
    if dupes:
        errors.append(f"marketplace: skills listed more than once: {sorted(dupes)}")
    missing = skill_names - set(listed)
    if missing:
        errors.append(f"marketplace: skills not in any plugin: {sorted(missing)}")
    return errors, warnings


def main(argv: list[str]) -> int:
    dirs = sorted(d for d in SKILLS.iterdir() if d.is_dir())
    if argv:
        dirs = [d for d in dirs if d.name in argv]
    errors: list[str] = []
    warnings: list[str] = []
    for d in dirs:
        e, w = validate_skill(d)
        errors += e
        warnings += w
        print(f"{'FAIL' if e else 'ok  '} {d.name}")
    if not argv:
        e, w = validate_marketplace({d.name for d in dirs})
        errors += e
        warnings += w
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"\n{len(dirs)} skills, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
