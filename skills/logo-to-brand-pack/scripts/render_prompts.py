#!/usr/bin/env python3
"""Render the nine agent prompts for one brand-pack run, and say which agents can start next.

The prompts live in the skill as templates (prompts/_shared.md + prompts/<role>.md). This script fills
them from the run's args.json and writes one ready prompt per agent to <root>/00-source/prompts/.
The orchestrator then spawns each agent with the Agent tool (or the optional Workflow script) and
tells it to read its prompt file.

Agents report by writing <root>/_reports/<role>.json. `status` reads those files and lists the
agents whose upstream work is finished, so the orchestrator always knows what to launch next.

    python render_prompts.py render <root>/00-source/args.json
    python render_prompts.py render args.json --resume film="12 voice takes already paid for in _work/"
    python render_prompts.py status args.json            # done / running-or-missing / ready to launch
    python render_prompts.py show args.json copy          # print one rendered prompt

Standard library only. Python 3.10+.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PureWindowsPath

SKILL_DIR = Path(__file__).resolve().parents[1]
TEMPLATES = SKILL_DIR / "prompts"

ROLES = ["brand", "copy", "images", "stills", "bumper", "profile", "website", "film", "qa"]
# What each agent waits for. Do not flatten this: stills -> bumper -> film is the long chain.
DEPS: dict[str, list[str]] = {
    "brand": [],
    "copy": [],
    "images": ["brand", "copy"],
    "stills": ["brand", "copy"],
    "bumper": ["stills"],
    "profile": ["images", "stills"],
    "website": ["images", "stills"],
    "film": ["images", "bumper"],
    "qa": ["brand", "copy", "images", "stills", "bumper", "profile", "website", "film"],
}
# Reports each agent is told to read first (its direct and indirect inputs).
UPSTREAM = {
    "brand": [], "copy": [],
    "images": ["brand", "copy"], "stills": ["brand", "copy"],
    "bumper": ["brand", "copy", "stills"],
    "profile": ["brand", "copy", "images", "stills"],
    "website": ["brand", "copy", "images", "stills"],
    "film": ["brand", "copy", "images", "bumper"],
    "qa": [],  # the QA prompt reads all reports itself
}
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight"]
RTL_LANGS = {"ar", "he", "fa", "ur", "ps", "sd", "ug", "yi", "dv"}

IF_RE = re.compile(r"\{\{#(if|unless) (\w+)\}\}((?:(?!\{\{#(?:if|unless) ).)*?)\{\{/\1\}\}", re.S)
VAR_RE = re.compile(r"\{\{(\w+)\}\}")


class ArgsError(SystemExit):
    pass


# ───────────────────────── template engine ─────────────────────────

def fill(template: str, ctx: dict) -> str:
    """{{VAR}}, {{#if VAR}}..{{else}}..{{/if}} and {{#unless VAR}}..{{/unless}}. Unknown names fail loudly."""
    def block(m: re.Match) -> str:
        kind, name, body = m.group(1), m.group(2), m.group(3)
        if name not in ctx:
            raise ArgsError(f"template uses unknown flag {name!r}")
        yes, _, no = body.partition("{{else}}")
        truth = bool(ctx[name])
        if kind == "unless":
            truth = not truth
        return yes if truth else no

    while True:
        new = IF_RE.sub(block, template)
        if new == template:
            break
        template = new
    if "{{#" in template or "{{/" in template:
        raise ArgsError("unbalanced {{#if}} / {{/if}} in a prompt template")

    def var(m: re.Match) -> str:
        name = m.group(1)
        if name not in ctx:
            raise ArgsError(f"template uses unknown variable {name!r}")
        return str(ctx[name])

    return VAR_RE.sub(var, template)


# ───────────────────────── args → context ─────────────────────────

def posix(p: str | Path) -> str:
    return Path(str(p).replace("\\", "/")).as_posix()


def load_args(path: Path) -> dict:
    try:
        a = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ArgsError(f"args file not found: {path}")
    except json.JSONDecodeError as e:
        raise ArgsError(f"args file is not valid JSON ({path}): {e}")
    missing = [k for k in ("root", "logoFile") if not a.get(k)]
    if not (a.get("company") or {}).get("en"):
        missing.append("company.en")
    if missing:
        raise ArgsError("args.json is missing: " + ", ".join(missing) + " (see templates/args.template.json)")
    root = str(a["root"])
    if not (root.startswith(("/", "\\")) or PureWindowsPath(root).is_absolute() or Path(root).is_absolute()):
        raise ArgsError(f"root must be an absolute path, got {a['root']!r}")
    cloud = (a.get("render") or {}).get("cloud", "auto")
    if cloud not in ("auto", "never", "always"):
        raise ArgsError(f"render.cloud must be auto, never or always, got {cloud!r}")
    return a


def context(a: dict, role: str, resume: dict[str, str]) -> dict:
    root = posix(a["root"])
    co = a["company"]
    langs_cfg = a.get("languages") or {}
    l1 = langs_cfg.get("primary", "ar")
    l2 = langs_cfg.get("secondary", "en")
    extra = [x for x in langs_cfg.get("extra", []) if x not in (l1, l2)]
    langs = [l1, l2] + extra
    if len(set(langs)) != len(langs):
        raise ArgsError("languages must be distinct")
    others = langs[1:]
    up = str.upper
    rtl = [l for l in langs if l in RTL_LANGS]
    slug = a.get("slug") or re.sub(r"[^a-z0-9]+", "-", co["en"].lower()).strip("-") or "brand"
    name = co.get("fileName") or co["en"].split()[0]

    v = {"width": 1280, "height": 720, "fps": 30, "bumperSeconds": "8 to 9", "filmSeconds": "35 to 45"}
    v.update(a.get("video") or {})
    r = {"cloud": "auto", "localMinutes": 25, "runpodCapUsd": 5, "maxPods": 2, "localGpu": "the local GPU"}
    r.update(a.get("render") or {})
    caps = {"imagesUsd": 8, "videoUsd": 30, "voiceUsd": 5, "soundUsd": 3}
    caps.update(a.get("caps") or {})
    data = a.get("data") or {}
    dummy = data.get("mode") == "dummy"
    data_file = f"{root}/{posix(data.get('file') or '00-source/dummy-facts.json')}"

    skills_dir = Path(posix(a["skillsDir"])) if a.get("skillsDir") else Path.home() / ".claude" / "skills"
    bbf = skills_dir / "blender-brand-film"
    providers = a.get("providers") or []
    providers_text = ", ".join(providers) if providers else "the providers named in the brief's Tool rules"

    p = {k: f"{root}/{d}" for k, d in {
        "P_SOURCE": "00-source", "P_BRAND": "01-brand", "P_COPY": "02-copy", "P_IMAGES": "03-ai-images",
        "P_BLENDER": "04-blender", "P_BUMPER": "04-blender/bumper", "P_PROFILE": "05-company-profile",
        "P_VIDEO": "06-video", "P_SITE": "07-website", "P_QA": "08-qa", "P_REPORTS": "_reports",
        "P_OPEN_ITEMS": "OPEN-ITEMS.md", "BRIEF": "00-source/BRIEF.md"}.items()}

    ups = UPSTREAM[role]
    upstream = ("" if not ups else
                f"Before you start, read the upstream reports in \"{p['P_REPORTS']}\": "
                + ", ".join(f"{u}.json" for u in ups)
                + ". Each gives status, files and weak points. If one is missing or says failed, check that "
                  "agent's folder for whatever exists and work around the gap.\n")

    sections = a.get("profileSections") or ["Cover", "About us", "Vision & Mission", "Values", "Services / Sectors",
                                            "Why us", "Team", "Contact", "Location (HQ)"]
    ctx = {
        "ROLE": role, "ROOT": root, "SKILL_DIR": SKILL_DIR.as_posix(), "SLUG": slug, "NAME": name,
        "CO_EN": co["en"], "CO_FULL": co["en"] + (f" ({co['local']})" if co.get("local") else ""),
        "SECTOR": a.get("sector", "company"), "PLACE_SUFFIX": f" in {a['place']}" if a.get("place") else "",
        "LOGO": f"{root}/{posix(a['logoFile'])}",
        "LOGO_NOTES": a.get("logoNotes") or "Describe the logo to yourself after looking at it: the mark, its separable parts, the wordmark lines.",
        "LOOK": a.get("look") or "take the palette and mood from the supplied logo; restrained and expensive-looking",
        "POSITIONING": a.get("positioningHint") or "Find one sharp idea in the meaning of the company name or in what the company visibly does.",
        "SECTIONS": " · ".join(sections),
        "SCHEMA_TYPE": a.get("schemaType", "Organization"),
        "LEGAL_PAGES": a.get("legalPages", "privacy, disclaimer"),
        "MARK": a.get("markHint") or "a sculpted mark with real relief (frame or base, recessed fields, raised parts, the focal element highest)",
        "BUMPER": a.get("bumperConcept") or ("open on a macro of the brand material under one travelling light; the parts of the mark "
                                             "arrive from depth and seat with weight; the frame or base closes around them; the focal "
                                             "element lands with a soft pulse of light; the camera eases back to the full lock-up as the "
                                             "wordmark resolves; hold 2 seconds on a final frame that matches the composition of the "
                                             "supplied artwork (motif included)."),
        "L1U": up(l1), "LIST": ", ".join(map(up, langs)), "LANGS": ", ".join(langs),
        "NW": WORDS[len(langs)] if len(langs) < len(WORDS) else str(len(langs)),
        "SITE_PATHS": f'{up(l1)} at "/"' + "".join(f', {up(l)} at "/{l}/"' for l in others),
        "OTHERS_NATIVE": (" and ".join(map(up, others)) + (" are native rewrites" if len(others) > 1 else " is a native rewrite")),
        "HAS_RTL": bool(rtl), "RTL_LIST": ", ".join(map(up, rtl)),
        "COPY_FILES": ", ".join(f"copy.{l}.json" for l in langs),
        "COPY_PATHS": ", ".join(f'"{root}/02-copy/copy.{l}.json"' for l in langs),
        "PROFILE_FILES": ", ".join(f"{name}-Company-Profile-{up(l)}.pdf" for l in langs),
        "FILM_FILES": ", ".join(f"{name}-Brand-Film-{up(l)}.mp4" for l in langs),
        "RES": f"{v['width']}x{v['height']}", "RTAG": f"{v['height']}p", "FPS": v["fps"],
        "BUMPER_SECONDS": v["bumperSeconds"], "FILM_SECONDS": v["filmSeconds"],
        "STILLS_MASTER": not ((a.get("stills") or {}).get("master") is False),
        "CLOUD": r["cloud"], "CLOUD_NEVER": r["cloud"] == "never", "CLOUD_ALWAYS": r["cloud"] == "always",
        "CLOUD_AUTO": r["cloud"] == "auto", "LOCAL_MINUTES": r["localMinutes"], "RUNPOD_CAP": r["runpodCapUsd"],
        "MAX_PODS": r["maxPods"], "LOCAL_GPU": r["localGpu"],
        "CAP_IMAGES": caps["imagesUsd"], "CAP_VIDEO": caps["videoUsd"], "CAP_VOICE": caps["voiceUsd"], "CAP_SOUND": caps["soundUsd"],
        "DUMMY": dummy, "DATA_FILE": data_file,
        "HAS_BBF": (bbf / "SKILL.md").exists(), "BBF": bbf.as_posix(),
        "PROVIDERS": providers_text,
        "RESUME_NOTE": resume.get(role, ""),
        "UPSTREAM": upstream,
    }
    ctx.update(p)
    return ctx


def render_one(a: dict, role: str, resume: dict[str, str]) -> str:
    ctx = context(a, role, resume)
    shared = (TEMPLATES / "_shared.md").read_text(encoding="utf-8")
    body = (TEMPLATES / f"{role}.md").read_text(encoding="utf-8")
    return fill(shared, ctx).rstrip() + "\n\n" + fill(body, ctx).rstrip() + "\n"


# ───────────────────────── status ─────────────────────────

def read_reports(root: Path) -> dict[str, dict]:
    out = {}
    for role in ROLES:
        f = root / "_reports" / f"{role}.json"
        if f.exists():
            try:
                out[role] = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                out[role] = {"status": "unreadable"}
    return out


def status(a: dict) -> dict:
    root = Path(posix(a["root"]))
    reps = read_reports(root)
    finished = set(reps)
    ready = [r for r in ROLES if r not in finished and all(d in finished for d in DEPS[r])]
    blocked = {r: [d for d in DEPS[r] if d not in finished] for r in ROLES if r not in finished and r not in ready}
    spend = sum(float(v.get("spend_usd") or 0) for v in reps.values())
    return {
        "done": {r: reps[r].get("status") for r in ROLES if r in reps},
        "ready_to_launch": ready,
        "waiting": blocked,
        "failed_upstream": [r for r, v in reps.items() if v.get("status") in ("failed", "unreadable")],
        "reported_spend_usd": round(spend, 2),
    }


# ───────────────────────── CLI ─────────────────────────

def parse_resume(items: list[str]) -> dict[str, str]:
    notes = {}
    for item in items or []:
        role, sep, note = item.partition("=")
        if not sep or role not in ROLES:
            raise ArgsError(f"--resume needs role=note with role in {ROLES}, got {item!r}")
        notes[role] = note.strip()
    return notes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="write <root>/00-source/prompts/<role>.md for every agent")
    r.add_argument("args_json", type=Path)
    r.add_argument("--resume", action="append", metavar="ROLE=NOTE",
                   help="tell a re-run agent what already exists (repeatable); also read from args.resumeNotes")
    r.add_argument("--out", type=Path, help="output folder (default <root>/00-source/prompts)")
    r.add_argument("--dry-run", action="store_true", help="render and validate, write nothing")
    s = sub.add_parser("status", help="which agents reported, which can launch now")
    s.add_argument("args_json", type=Path)
    s.add_argument("--json", action="store_true")
    w = sub.add_parser("show", help="print one rendered prompt")
    w.add_argument("args_json", type=Path)
    w.add_argument("role", choices=ROLES)
    ns = ap.parse_args()

    a = load_args(ns.args_json)
    if ns.cmd == "status":
        st = status(a)
        if ns.json:
            print(json.dumps(st, indent=2))
        else:
            print("reported:        " + (", ".join(f"{k}={v}" for k, v in st["done"].items()) or "none"))
            print("ready to launch: " + (", ".join(st["ready_to_launch"]) or "nothing (wait for running agents)"))
            for role, deps in st["waiting"].items():
                print(f"waiting:         {role} (needs {', '.join(deps)})")
            if st["failed_upstream"]:
                print("FAILED:          " + ", ".join(st["failed_upstream"]) + "  (re-run with --resume before going on, or accept the gap)")
            print(f"reported spend:  USD {st['reported_spend_usd']}")
        return 0

    resume = dict(a.get("resumeNotes") or {})
    resume.update(parse_resume(getattr(ns, "resume", None) or []))
    if ns.cmd == "show":
        sys.stdout.write(render_one(a, ns.role, resume))
        return 0

    out = ns.out or Path(posix(a["root"])) / "00-source" / "prompts"
    rendered = {role: render_one(a, role, resume) for role in ROLES}
    if ns.dry_run:
        for role, text in rendered.items():
            print(f"{role:8} {len(text):6} chars  OK")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    for role, text in rendered.items():
        (out / f"{role}.md").write_text(text, encoding="utf-8")
    (Path(posix(a["root"])) / "_reports").mkdir(parents=True, exist_ok=True)
    print(f"wrote {len(rendered)} prompts to {out.as_posix()}")
    print("launch order: brand + copy  ->  images + stills  ->  bumper (after stills)  ->  "
          "profile + website (after images and stills)  ->  film (after images and bumper)  ->  qa")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ArgsError as e:
        print(f"error: {e.code if isinstance(e.code, str) else e}", file=sys.stderr)
        sys.exit(2)
