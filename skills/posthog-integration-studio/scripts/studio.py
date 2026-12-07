#!/usr/bin/env python3
"""PostHog Integration Studio helper: run folder setup, config checks, repo fingerprint, progress.

Subcommands
  init    create the run folder and config.json (no secrets are stored)
  check   compare region, hosts and key prefixes from the environment (prints prefixes only)
  detect  fingerprint the codebase and write detect.json
  status  show which agent outputs exist and are complete
  wait    poll until a phase's outputs are complete (used by the optional tmux mode)

Stdlib only, Python 3.10+. Works on Windows, macOS and Linux.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SENTINEL = "<!-- studio:done -->"
SKIP_DIRS = {
    "node_modules", ".git", ".venv", "venv", "env", "dist", "build", ".next", ".nuxt",
    ".svelte-kit", "__pycache__", ".mypy_cache", ".pytest_cache", ".turbo", ".cache",
    "coverage", ".posthog-run", ".liberator", "vendor", "target",
}
CODE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"}
MAX_FILE_BYTES = 1_000_000

TOKEN_VARS = ["POSTHOG_PROJECT_TOKEN", "POSTHOG_PROJECT_API_KEY", "POSTHOG_API_KEY", "POSTHOG_KEY",
              "VITE_POSTHOG_KEY", "NEXT_PUBLIC_POSTHOG_KEY", "REACT_APP_POSTHOG_KEY", "PUBLIC_POSTHOG_KEY"]
HOST_VARS = ["POSTHOG_HOST", "VITE_POSTHOG_HOST", "NEXT_PUBLIC_POSTHOG_HOST", "REACT_APP_POSTHOG_HOST",
             "PUBLIC_POSTHOG_HOST", "VITE_POSTHOG_UI_HOST", "NEXT_PUBLIC_POSTHOG_UI_HOST"]
SECRET_VARS = ["POSTHOG_SECRET_KEY", "POSTHOG_PERSONAL_API_KEY"]
PUBLIC_PREFIXES = ("VITE_", "NEXT_PUBLIC_", "REACT_APP_", "PUBLIC_", "NUXT_PUBLIC_", "EXPO_PUBLIC_")

PHASE_FILES = {
    "1": [("run", "outputs/1a-scanner.md"), ("run", "outputs/1b-mapper.md"), ("run", "outputs/1c-gaps.md")],
    "2": [("run", "outputs/2-plan.md")],
    "4": [("run", "outputs/4-build.md")],
    "5": [("run", "outputs/5-qa.md")],
    "6": [("out", "cookbook.md"), ("out", "roadmap.md")],
}

JS_PACKAGES = ["posthog-js", "posthog-node", "@posthog/ai", "posthog-react-native", "@posthog/nextjs-config",
               "openai", "@anthropic-ai/sdk", "ai", "@ai-sdk/openai", "@ai-sdk/anthropic", "langchain",
               "next", "vite", "react", "react-scripts", "@craco/craco", "vue", "nuxt", "svelte",
               "@sveltejs/kit", "express", "@nestjs/core", "axios", "bullmq"]
PY_PACKAGES = ["posthog", "anthropic", "openai", "langchain", "langchain-core", "google-genai",
               "google-generativeai", "litellm", "fastapi", "starlette", "django", "djangorestframework",
               "flask", "celery", "rq", "dramatiq", "python-jose", "pyjwt", "uvicorn", "gunicorn"]

LEGACY_PATTERNS = {
    "posthog_old_ai_import": (r"from\s+posthog\.(openai|anthropic|langchain)\b", "G27"),
    "posthog_api_key_kwarg": (r"Posthog\(\s*api_key\s*=", "G26"),
    "posthog_python_identify": (r"\bposthog\.identify\(|\bph\.identify\(", "G26"),
    "send_feature_flags": (r"send_feature_flags\s*=", "G34"),
    "personal_api_key_option": (r"personal_api_key\s*=|personalApiKey\s*:", "G36"),
    "add_tracing_headers_deprecated": (r"__add_tracing_headers", "G18"),
    "tracing_headers_origin": (r"tracing_headers\s*:\s*\[[^\]]*location\.origin", "G18"),
    "evaluation_environments": (r"evaluation_environments", "G37"),
    "base_http_middleware": (r"BaseHTTPMiddleware", "G28"),
    "generic_exception_handler": (r"exception_handler\(\s*Exception\s*\)", "G28"),
    "console_log_recording_on": (r"enable_recording_console_log\s*:\s*true", "G20"),
}
LLM_PY_IMPORT = re.compile(r"^\s*(from|import)\s+(anthropic|openai|langchain\w*|google\.genai|litellm)\b", re.M)
LLM_CLI = re.compile(r"""(subprocess\.(run|Popen|call|check_output)|create_subprocess_exec)\([^)]*["'](claude|codex|gemini|llm)["']""", re.S)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_config(run_dir: Path) -> dict:
    cfg = run_dir / "config.json"
    if not cfg.is_file():
        sys.exit(f"error: {cfg} not found. Run `studio.py init` first.")
    return json.loads(cfg.read_text(encoding="utf-8"))


def mask(value: str) -> str:
    return f"{value[:4]}... ({len(value)} chars)" if value else "(empty)"


# ---------------------------------------------------------------- init
def cmd_init(a: argparse.Namespace) -> int:
    codebase = Path(a.codebase).expanduser().resolve()
    if not codebase.is_dir():
        sys.exit(f"error: codebase not found: {codebase}")
    run_dir = Path(a.run_dir).expanduser().resolve()
    output = Path(a.output).expanduser().resolve()
    for d in (run_dir / "outputs", run_dir / "prompts", output):
        d.mkdir(parents=True, exist_ok=True)
    if a.tenant == "multi" and not a.group_key:
        sys.exit("error: --group-key is required with --tenant multi")
    config = {
        "created": now(),
        "codebase": str(codebase),
        "run_dir": str(run_dir),
        "output_dir": str(output),
        "region": a.region,
        "hosting": a.hosting,
        "tenant": a.tenant,
        "group_key": a.group_key if a.tenant == "multi" else None,
        "scope": a.scope,
        "llm_mode": a.llm_mode,
        "proxy_prefix": a.proxy_prefix,
    }
    (run_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(json.dumps(config, indent=2))
    print(f"\nconfig written: {run_dir / 'config.json'}")
    return 0


# ---------------------------------------------------------------- check
def parse_env_file(path: Path) -> dict:
    values = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        values[key] = val.strip().strip('"').strip("'")
    return values


def host_region(host: str) -> str | None:
    h = host.lower()
    if "posthog.com" not in h:
        return None
    if re.search(r"(^|//|\.)eu(-assets)?\.(i\.)?posthog\.com", h):
        return "eu"
    if re.search(r"(^|//|\.)(us(-assets)?\.(i\.)?|app\.)posthog\.com", h):
        return "us"
    return None


def cmd_check(a: argparse.Namespace) -> int:
    run_dir = Path(a.run_dir).expanduser().resolve()
    cfg = load_config(run_dir)
    env = dict(os.environ)
    sources = ["process environment"]
    for f in a.env_file or []:
        p = Path(f).expanduser()
        if not p.is_file():
            sys.exit(f"error: env file not found: {p}")
        env.update(parse_env_file(p))
        sources.append(str(p))

    results: list[tuple[str, str, str]] = []  # (level, gotcha, message)
    region = cfg["region"]

    tokens = {k: env[k] for k in TOKEN_VARS if env.get(k)}
    if not tokens:
        results.append(("WARN", "-", "no project token variable found; fine for scope=audit"))
    for k, v in tokens.items():
        if v.startswith("phc_"):
            results.append(("OK", "-", f"{k} looks like a project token: {mask(v)}"))
        elif v.startswith(("phx_", "phs_")):
            results.append(("FAIL", "G13", f"{k} holds a SECRET key ({v[:4]}), not a phc_ project token"))
        else:
            results.append(("WARN", "-", f"{k} does not start with phc_: {mask(v)}"))

    for k in SECRET_VARS:
        v = env.get(k)
        if v:
            ok = v.startswith(("phx_", "phs_"))
            results.append(("OK" if ok else "WARN", "G36", f"{k} present: {mask(v)}" +
                            ("" if ok else " (expected phx_ or phs_)")))
    for k, v in env.items():
        if k.startswith(PUBLIC_PREFIXES) and isinstance(v, str) and v.startswith(("phx_", "phs_")):
            results.append(("FAIL", "G13", f"{k} is a public-prefixed variable holding a secret key"))

    hosts = {k: env[k] for k in HOST_VARS if env.get(k)}
    if not hosts:
        results.append(("WARN", "G08", "no POSTHOG_HOST-style variable found; the Python SDK defaults to US"))
    for k, v in hosts.items():
        r = host_region(v)
        if r is None:
            results.append(("OK", "G01", f"{k}={v} is not a posthog.com host (proxy?); make sure its upstream is {region}"))
        elif r != region:
            results.append(("FAIL", "G08", f"{k}={v} is a {r.upper()} host but config region is {region.upper()}"))
        else:
            results.append(("OK", "G08", f"{k}={v} matches region {region.upper()}"))

    report = {"checked": now(), "sources": sources, "results": [
        {"level": lv, "gotcha": g, "message": m} for lv, g, m in results]}
    (run_dir / "check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for lv, g, m in results:
        print(f"[{lv:4}] {g:4} {m}")
    failed = any(lv == "FAIL" for lv, _, _ in results)
    print("\nresult:", "FAIL: stop and fix before Phase 1" if failed else "ok")
    return 1 if failed else 0


# ---------------------------------------------------------------- detect
def walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield Path(dirpath) / name


def read_text(p: Path) -> str:
    try:
        if p.stat().st_size > MAX_FILE_BYTES:
            return ""
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def py_requirements(text: str) -> dict:
    found = {}
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*(.*)$", line)
        if m:
            found[m.group(1).lower().replace("_", "-")] = m.group(3).strip() or "*"
    return found


def pyproject_deps(text: str) -> dict:
    found = {}
    for m in re.finditer(r'["\']([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*([<>=!~^][^"\']*)?["\']', text):
        found[m.group(1).lower().replace("_", "-")] = (m.group(3) or "*").strip()
    for m in re.finditer(r"^([A-Za-z0-9_\-]+)\s*=\s*[\"'{]", text, re.M):  # poetry style
        found.setdefault(m.group(1).lower().replace("_", "-"), "*")
    return found


def cmd_detect(a: argparse.Namespace) -> int:
    run_dir = Path(a.run_dir).expanduser().resolve()
    cfg = load_config(run_dir)
    root = Path(cfg["codebase"])
    rel = lambda p: str(p.relative_to(root)).replace("\\", "/")  # noqa: E731

    js: dict[str, dict] = {}
    py: dict[str, dict] = {}
    files: dict[str, list[str]] = {k: [] for k in [
        "vite_config", "next_config", "nuxt_config", "svelte_config", "django_manage", "dockerfile",
        "compose", "nginx", "caddyfile", "vercel_json", "netlify_toml", "wrangler", "systemd_unit",
        "pm2", "env_examples"]}
    legacy: dict[str, list[str]] = {k: [] for k in LEGACY_PATTERNS}
    llm_imports: list[str] = []
    llm_cli: list[str] = []
    vendored_skill: list[str] = []

    for p in walk(root):
        name = p.name.lower()
        r = rel(p)
        if name == "package.json":
            try:
                data = json.loads(read_text(p) or "{}")
            except json.JSONDecodeError:
                data = {}
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            hits = {k: deps[k] for k in JS_PACKAGES if k in deps}
            if hits:
                js[r] = hits
            skill = p.parent / "node_modules" / "posthog-js" / "skills" / "posthog-js" / "SKILL.md"
            if skill.is_file():
                vendored_skill.append(rel(skill.parent))
        elif re.match(r"requirements.*\.txt$", name) or name == "pipfile":
            hits = {k: v for k, v in py_requirements(read_text(p)).items() if k in PY_PACKAGES}
            if hits:
                py[r] = hits
        elif name == "pyproject.toml":
            hits = {k: v for k, v in pyproject_deps(read_text(p)).items() if k in PY_PACKAGES}
            if hits:
                py[r] = hits
        elif name.startswith("vite.config"):
            files["vite_config"].append(r)
        elif name.startswith("next.config"):
            files["next_config"].append(r)
        elif name.startswith("nuxt.config"):
            files["nuxt_config"].append(r)
        elif name.startswith("svelte.config"):
            files["svelte_config"].append(r)
        elif name == "manage.py":
            files["django_manage"].append(r)
        elif name.startswith("dockerfile") or name.endswith(".dockerfile"):
            files["dockerfile"].append(r)
        elif re.match(r"(docker-)?compose.*\.ya?ml$", name):
            files["compose"].append(r)
        elif name.endswith(".conf") and "nginx" in r.lower():
            files["nginx"].append(r)
        elif name == "caddyfile":
            files["caddyfile"].append(r)
        elif name == "vercel.json":
            files["vercel_json"].append(r)
        elif name == "netlify.toml":
            files["netlify_toml"].append(r)
        elif name.startswith("wrangler."):
            files["wrangler"].append(r)
        elif name.endswith(".service"):
            files["systemd_unit"].append(r)
        elif name.startswith("ecosystem.config"):
            files["pm2"].append(r)
        elif name.startswith(".env") and name.endswith((".example", ".sample", ".template")):
            files["env_examples"].append(r)

        if p.suffix.lower() in CODE_EXT:
            text = read_text(p)
            if not text:
                continue
            for key, (pattern, _g) in LEGACY_PATTERNS.items():
                if key == "posthog_python_identify" and p.suffix != ".py":
                    continue
                if re.search(pattern, text):
                    legacy[key].append(r)
            if p.suffix == ".py":
                if LLM_PY_IMPORT.search(text):
                    llm_imports.append(r)
                if LLM_CLI.search(text):
                    llm_cli.append(r)

    all_py = {k for deps in py.values() for k in deps}
    all_js = {k for deps in js.values() for k in deps}
    llm_auto = bool(llm_imports or llm_cli or ({"anthropic", "openai", "langchain", "google-genai", "litellm"} & all_py))
    llm_mode = {"on": True, "off": False}.get(cfg.get("llm_mode", "auto"), llm_auto)

    stack = []
    for cond, label in [
        (files["next_config"], "nextjs"), (files["nuxt_config"], "nuxt"), (files["svelte_config"], "sveltekit"),
        (files["vite_config"], "vite"), ({"react-scripts", "@craco/craco"} & all_js, "create-react-app"),
        ("fastapi" in all_py, "fastapi"), (files["django_manage"] or "django" in all_py, "django"),
        ("flask" in all_py, "flask"), ("express" in all_js, "express"), ("@nestjs/core" in all_js, "nestjs"),
    ]:
        if cond:
            stack.append(label)
    workers = sorted({"celery", "rq", "dramatiq"} & all_py | ({"bullmq"} & all_js))

    result = {
        "detected": now(),
        "codebase": str(root),
        "stack": stack,
        "workers": workers,
        "llm_mode": llm_mode,
        "llm_mode_reason": "config" if cfg.get("llm_mode") in ("on", "off") else "auto-detected",
        "llm_python_imports": sorted(llm_imports)[:50],
        "llm_cli_calls": sorted(llm_cli)[:50],
        "js_packages": js,
        "python_packages": py,
        "files": {k: sorted(v)[:30] for k, v in files.items() if v},
        "legacy_patterns": {k: {"gotcha": LEGACY_PATTERNS[k][1], "files": sorted(v)[:30]}
                            for k, v in legacy.items() if v},
        "vendored_posthog_skill": vendored_skill,
        "note": "Heuristic. Agents must confirm by reading the code.",
    }
    (run_dir / "detect.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"stack: {', '.join(stack) or 'unknown'} | workers: {', '.join(workers) or 'none'} | llm_mode: {llm_mode}")
    for k, v in result["legacy_patterns"].items():
        print(f"legacy {v['gotcha']}: {k} in {len(v['files'])} file(s)")
    if vendored_skill:
        print(f"PostHog's own agent skill is vendored at: {vendored_skill[0]}")
    print(f"detect written: {run_dir / 'detect.json'}")
    return 0


# ---------------------------------------------------------------- status / wait
def phase_state(run_dir: Path, out_dir: Path, phases: list[str]) -> list[tuple[str, str]]:
    rows = []
    for ph in phases:
        for base, relpath in PHASE_FILES[ph]:
            p = (run_dir if base == "run" else out_dir) / relpath
            if not p.is_file():
                state = "missing"
            elif SENTINEL in read_text(p)[-2000:]:
                state = "done"
            else:
                state = "incomplete"
            rows.append((str(p), state))
    return rows


def cmd_status(a: argparse.Namespace) -> int:
    run_dir = Path(a.run_dir).expanduser().resolve()
    cfg = load_config(run_dir)
    phases = [a.phase] if a.phase else list(PHASE_FILES)
    rows = phase_state(run_dir, Path(cfg["output_dir"]), phases)
    for path, state in rows:
        print(f"{state:10} {path}")
    return 0 if all(s == "done" for _, s in rows) else 1


def cmd_wait(a: argparse.Namespace) -> int:
    run_dir = Path(a.run_dir).expanduser().resolve()
    cfg = load_config(run_dir)
    start = time.monotonic()
    while True:
        rows = phase_state(run_dir, Path(cfg["output_dir"]), [a.phase])
        pending = [p for p, s in rows if s != "done"]
        if not pending:
            print(f"phase {a.phase} complete")
            return 0
        elapsed = int(time.monotonic() - start)
        if elapsed > a.timeout:
            print(f"timeout after {a.timeout}s; pending: {', '.join(pending)}", file=sys.stderr)
            return 124
        print(f"[{elapsed:5}s] waiting on {len(pending)} file(s)", flush=True)
        time.sleep(a.interval)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create the run folder and config.json")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--codebase", required=True)
    p.add_argument("--output", required=True, help="folder for cookbook.md, roadmap.md, audit.md")
    p.add_argument("--region", choices=["us", "eu"], required=True)
    p.add_argument("--hosting", choices=["direct", "proxy", "cloudflare", "managed-proxy"], required=True)
    p.add_argument("--tenant", choices=["single", "multi"], default="single")
    p.add_argument("--group-key", default=None)
    p.add_argument("--scope", choices=["audit", "wire"], default="wire")
    p.add_argument("--llm-mode", choices=["auto", "on", "off"], default="auto")
    p.add_argument("--proxy-prefix", default="/ingest")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("check", help="check region, hosts and key prefixes (values are never printed)")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--env-file", action="append", help="also read this dotenv file (repeatable)")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("detect", help="fingerprint the codebase into detect.json")
    p.add_argument("--run-dir", required=True)
    p.set_defaults(fn=cmd_detect)

    p = sub.add_parser("status", help="show agent output completion")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--phase", choices=list(PHASE_FILES))
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser("wait", help="poll until a phase is complete")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--phase", choices=list(PHASE_FILES), required=True)
    p.add_argument("--timeout", type=int, default=1800)
    p.add_argument("--interval", type=int, default=5)
    p.set_defaults(fn=cmd_wait)

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
