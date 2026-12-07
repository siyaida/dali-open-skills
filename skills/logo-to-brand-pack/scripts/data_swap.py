#!/usr/bin/env python3
"""Dummy-data runs: find every placeholder value, swap in the real data, prove nothing dummy is left.

In a dummy-data run every company fact comes from one file (00-source/dummy-facts.json). When the real
data arrives, the same JSON shape filled with real values goes into the same pipeline:

    inventory  where every dummy value appears (data files and built outputs), and what facts-map.json
               says about it. Run it before the swap and paste the result into DATA-SWAP.md.
    apply      replace dummy values with real ones in the DATA files only (copy JSON, company config).
               Dry run by default; --write saves, with a .bak copy of every changed file.
    check      search the built outputs for any dummy value that survived. Exit 1 if one did.
               --films-only checks the film sources and captions (they must never carry a dummy value).

    python data_swap.py inventory --project <root> --dummy <root>/00-source/dummy-facts.json
    python data_swap.py apply --project <root> --dummy <root>/00-source/dummy-facts.json --real real-facts.json
    python data_swap.py apply ... --write
    python data_swap.py check --project <root> --dummy <root>/00-source/dummy-facts.json

After `apply --write`, rebuild the profile (05-company-profile/build.py) and the website generator, then
run `check`. Headings that count things ("six trades") are listed for a human: the script does not
rewrite sentences. Standard library only; PDF text is read too if PyMuPDF is installed.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

SKIP_DIRS = {"_work", "node_modules", ".git", "frames", "_reports", "prompts", "_deploy", "__pycache__", "08-qa", "09-hub"}
TEXT_EXT = {".html", ".htm", ".json", ".md", ".txt", ".vtt", ".srt", ".csv", ".xml", ".j2"}
OUTPUT_DIRS = ["05-company-profile", "06-video", "07-website"]
DATA_GLOBS = ["02-copy/copy.*.json", "02-copy/facts.json", "05-company-profile/company*.json", "07-website/data/*.json"]
MIN_LEN = 4   # shorter strings match too much to be useful


# ───────────────────────── values ─────────────────────────

def flatten(node, prefix: str = "") -> list[tuple[str, object]]:
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).startswith("_") or k in ("dummy", "ar_note", "note", "key", "id", "type"):
                continue
            out += flatten(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += flatten(v, f"{prefix}[{i}]")
    elif isinstance(node, bool) or node is None:
        pass
    elif isinstance(node, (int, float)):
        if abs(node) >= 10:          # single digits match everywhere; counts in words go in facts-map "derived"
            out.append((prefix, node))
    elif isinstance(node, str) and len(node.strip()) >= MIN_LEN:
        out.append((prefix, node.strip()))
    return out


def number_variants(n: int | float) -> list[str]:
    """How a number may be printed: 210000, 210,000, 210 000 (normal, no-break, narrow no-break), 210.000."""
    if isinstance(n, float) and not n.is_integer():
        return [str(n), str(n).replace(".", ",")]
    n = int(n)
    raw = str(n)
    if abs(n) < 1000:
        return [raw]
    grouped = f"{n:,}"
    return list(dict.fromkeys([raw] + [grouped.replace(",", sep) for sep in (",", " ", " ", " ", ".")]))


def variants(value: object) -> list[str]:
    if isinstance(value, (int, float)):
        return number_variants(value)
    s = str(value)
    out = [s, html.escape(s, quote=False)]
    digits = re.sub(r"[^\d+]", "", s)
    if re.fullmatch(r"\+?\d{7,15}", digits) and digits != s:
        out.append(digits)                 # phones written without spaces
    return list(dict.fromkeys(out))


def pattern(v: str) -> re.Pattern:
    body = re.escape(v)
    if v[:1].isdigit() or v[:1] == "+":
        body = r"(?<![\d])" + body
    if v[-1:].isdigit():
        body = body + r"(?![\d])"
    return re.compile(body)


# ───────────────────────── reading files ─────────────────────────

def visible_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        try:
            import fitz  # PyMuPDF, optional
        except ImportError:
            return ""
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    text = path.read_text(encoding="utf-8", errors="replace")
    if ext in (".html", ".htm"):
        text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return text


def walk(root: Path, include_pdf: bool, extra_ext: set[str] = frozenset()) -> list[Path]:
    exts = TEXT_EXT | set(extra_ext) | ({".pdf"} if include_pdf else set())
    out = []
    if root.is_file():
        return [root]
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in exts and not (set(p.relative_to(root).parts[:-1]) & SKIP_DIRS):
            out.append(p)
    return sorted(out)


def find(values: list[tuple[str, object]], files: list[Path], base: Path) -> dict[str, dict[str, int]]:
    texts = {f: visible_text(f) for f in files}
    hits: dict[str, dict[str, int]] = {}
    for key, value in values:
        pats = [pattern(v) for v in variants(value)]
        per_file = {}
        for f, t in texts.items():
            n = sum(len(p.findall(t)) for p in pats)
            if n:
                per_file[f.relative_to(base).as_posix()] = n
        hits[key] = per_file
    return hits


def load(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"error: file not found: {path}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"error: {path} is not valid JSON: {e}")


# ───────────────────────── commands ─────────────────────────

def cmd_inventory(ns) -> int:
    root, dummy = ns.project, load(ns.dummy)
    values = flatten(dummy)
    data_files = [f for g in DATA_GLOBS for f in sorted(root.glob(g))]
    outputs = [f for d in OUTPUT_DIRS if (root / d).exists() for f in walk(root / d, include_pdf=True)]
    in_data = find(values, data_files, root)
    in_out = find(values, outputs, root)
    fm_path = root / "02-copy" / "facts-map.json"
    fm = load(fm_path) if fm_path.exists() else {}
    mapped = {e.get("dummy_path") for e in fm.get("values", [])} if isinstance(fm, dict) else set()

    print(f"# Dummy-data inventory\n\nDummy file: `{ns.dummy.as_posix()}`, {len(values)} values. "
          f"Data files searched: {len(data_files)}. Built files searched: {len(outputs)}.\n")
    print("| Dummy path | Value | In data files | In built outputs | In facts-map |")
    print("|---|---|---|---|---|")
    unused = 0
    for key, value in values:
        d = ", ".join(f"{k} ({n})" for k, n in in_data[key].items()) or "-"
        o = ", ".join(f"{k} ({n})" for k, n in list(in_out[key].items())[:4]) or "-"
        if len(in_out[key]) > 4:
            o += f", +{len(in_out[key]) - 4} more"
        if d == "-" and o == "-":
            unused += 1
        shown = str(value) if len(str(value)) <= 48 else str(value)[:45] + "..."
        print(f"| `{key}` | {shown} | {d} | {o} | {'yes' if key in mapped else 'no'} |")
    if isinstance(fm, dict) and fm.get("derived"):
        print("\n## Derived wording to review by hand\n")
        for item in fm["derived"]:
            print(f"- {item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)}")
    print(f"\n{unused} value(s) appear nowhere (fine if the builders do not print them).")
    return 0


def replace_in(node, mapping: list[tuple[re.Pattern, str]], log: list[str], where: str = ""):
    if isinstance(node, dict):
        return {k: replace_in(v, mapping, log, f"{where}.{k}" if where else k) for k, v in node.items()}
    if isinstance(node, list):
        return [replace_in(v, mapping, log, f"{where}[{i}]") for i, v in enumerate(node)]
    if isinstance(node, str):
        new = node
        for pat, real in mapping:
            new = pat.sub(real, new)
        if new != node:
            log.append(f"{where}: {node[:60]!r} -> {new[:60]!r}")
        return new
    return node


def cmd_apply(ns) -> int:
    root = ns.project
    dummy = dict(flatten(load(ns.dummy)))
    real = dict(flatten(load(ns.real)))
    mapping: list[tuple[re.Pattern, str]] = []
    still_dummy = []
    for key, dv in dummy.items():
        if key not in real:
            still_dummy.append(key)
            continue
        rv = real[key]
        if rv == dv:
            continue
        dvars, rvars = variants(dv), variants(rv)
        if isinstance(dv, (int, float)) and isinstance(rv, (int, float)) and len(dvars) == len(rvars):
            pairs = list(zip(dvars, rvars))     # keep the thousands separator the copy used
        else:
            pairs = [(v, str(rv)) for v in dvars]
        mapping += [(pattern(d), r.replace("\\", "\\\\")) for d, r in pairs]
    # longest first, so a full address is replaced before its street name
    mapping.sort(key=lambda m: len(m[0].pattern), reverse=True)

    globs = ns.files or DATA_GLOBS
    targets = [f for g in globs for f in sorted(root.glob(g)) if f.name != "facts-map.json"]
    if not targets:
        print("error: no data files matched " + ", ".join(globs), file=sys.stderr)
        return 2
    changed = 0
    for f in targets:
        log: list[str] = []
        new = replace_in(load(f), mapping, log)
        if not log:
            continue
        changed += 1
        print(f"\n{f.relative_to(root).as_posix()}: {len(log)} change(s)")
        for line in log[:30]:
            print("   " + line)
        if len(log) > 30:
            print(f"   ... and {len(log) - 30} more")
        if ns.write:
            shutil.copy2(f, f.with_suffix(f.suffix + ".bak"))
            f.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{changed} file(s) {'changed' if ns.write else 'would change (dry run; add --write)'}.")
    if still_dummy:
        print(f"{len(still_dummy)} dummy value(s) have no real counterpart and stay as they are: "
              + ", ".join(still_dummy[:12]) + (" ..." if len(still_dummy) > 12 else ""))
    fm_path = root / "02-copy" / "facts-map.json"
    if fm_path.exists():
        fm = load(fm_path)
        for item in (fm.get("derived") or []) if isinstance(fm, dict) else []:
            print("REVIEW BY HAND (counts something): " + (item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)))
    print("Next: rebuild the profile and the website, then run `data_swap.py check`.")
    return 0


def cmd_check(ns) -> int:
    root = ns.project
    values = flatten(load(ns.dummy))
    real = dict(flatten(load(ns.real))) if getattr(ns, "real", None) else None
    if real is not None:   # a value the real data confirms unchanged is no longer dummy
        values = [(k, v) for k, v in values if not (k in real and real[k] == v)]
    if ns.films_only:
        files = walk(root / "06-video", include_pdf=False, extra_ext={".py"}) if (root / "06-video").exists() else []
        script = root / "02-copy" / "video-script.md"
        files += [script] if script.exists() else []
        # the film section of each copy file
        film_texts = {}
        for f in sorted((root / "02-copy").glob("copy.*.json")):
            doc = load(f)
            film = doc.get("film") if isinstance(doc, dict) else None
            if film is not None:
                film_texts[f"{f.relative_to(root).as_posix()}#film"] = json.dumps(film, ensure_ascii=False)
    else:
        files = [f for d in (ns.paths or OUTPUT_DIRS) if (root / d).exists()
                 for f in walk(root / d, include_pdf=True) if f.name != "facts-map.json"]
        film_texts = {}
    hits = find(values, files, root)
    for label, text in film_texts.items():
        for key, value in values:
            n = sum(len(pattern(v).findall(text)) for v in variants(value))
            if n:
                hits.setdefault(key, {})[label] = n
    bad = {k: v for k, v in hits.items() if v}
    scope = "film sources and captions" if ns.films_only else "built outputs"
    if not bad:
        print(f"OK: no dummy value found in {len(files) + len(film_texts)} {scope} file(s).")
        return 0
    print(f"{len(bad)} dummy value(s) still present in the {scope}:")
    lookup = dict(values)
    for key, where in bad.items():
        tag = "  (no real value supplied yet)" if real is not None and key not in real else ""
        print(f" - {key} = {str(lookup[key])[:50]!r}: " + ", ".join(f"{k} ({n})" for k, n in where.items()) + tag)
    return 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("inventory", "apply", "check"):
        p = sub.add_parser(name)
        p.add_argument("--project", type=Path, required=True, help="the project root")
        p.add_argument("--dummy", type=Path, required=True, help="the dummy-facts JSON")
        if name == "apply":
            p.add_argument("--real", type=Path, required=True, help="the real facts, same JSON shape as the dummy file")
            p.add_argument("--files", nargs="*", help="data-file globs relative to the project (default: copy JSON + company config)")
            p.add_argument("--write", action="store_true", help="save the changes (default is a dry run)")
        if name == "check":
            p.add_argument("--real", type=Path, help="after a swap: the real facts; values it confirms unchanged are not reported")
            p.add_argument("--films-only", action="store_true", help="check only the film sources, captions and film copy")
            p.add_argument("--paths", nargs="*", help="folders to check, relative to the project (default: profile, video, website)")
    ns = ap.parse_args()
    if not ns.project.is_dir():
        print(f"error: project folder not found: {ns.project}", file=sys.stderr)
        return 2
    return {"inventory": cmd_inventory, "apply": cmd_apply, "check": cmd_check}[ns.cmd](ns)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
