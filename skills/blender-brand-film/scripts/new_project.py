"""Scaffold a new film project from the engine plus one example story (Windows, macOS, Linux).

  python scripts/new_project.py --target ~/films/my-film
  python scripts/new_project.py --target ~/films/my-film --example claude-builds-the-logo
  python scripts/new_project.py --list
The example's *.py files go into scripts/ (they replace engine defaults of the same name), its ui/
into ui/ and its assets/ (the sample Lumora logo) into assets/. Then: put your own logo in
assets/logo_src/ (remove the sample), optional fonts in assets/fonts/, and run scripts/01_trace_logo.py.
"""
import argparse, os, shutil, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(SKILL, "examples")
GITIGNORE = """# secrets and heavy outputs stay out of version control
.env
renders/
blend/*.blend1
deliver/
audio/src/
ui/frames/
ui/page/
__pycache__/
"""


def main():
    names = sorted(d for d in os.listdir(EXAMPLES) if os.path.isdir(os.path.join(EXAMPLES, d)))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", help="new project folder")
    ap.add_argument("--example", default="founder-at-the-desk", choices=names)
    ap.add_argument("--force", action="store_true", help="write into a folder that is not empty (overwrites files of the same name)")
    ap.add_argument("--list", action="store_true", help="list the example stories")
    a = ap.parse_args()
    if a.list:
        for n in names:
            print(n)
        return
    if not a.target:
        ap.error("--target is required")
    target = os.path.abspath(os.path.expanduser(a.target))
    if os.path.isdir(target) and os.listdir(target) and not a.force:
        sys.exit("%s is not empty: choose another folder or pass --force" % target)
    for d in ("scripts/farm", "assets/logo_src", "assets/fonts", "ui", "audio/src", "renders/qc", "blend", "deliver"):
        os.makedirs(os.path.join(target, d), exist_ok=True)
    src = os.path.join(SKILL, "scripts")
    for f in os.listdir(src):
        if f.endswith(".py") and f != "new_project.py":
            shutil.copy2(os.path.join(src, f), os.path.join(target, "scripts", f))
    for f in os.listdir(os.path.join(src, "farm")):
        shutil.copy2(os.path.join(src, "farm", f), os.path.join(target, "scripts", "farm", f))
    ex = os.path.join(EXAMPLES, a.example)
    for f in os.listdir(ex):
        p = os.path.join(ex, f)
        if os.path.isfile(p) and f.endswith(".py"):
            shutil.copy2(p, os.path.join(target, "scripts", f))
        elif os.path.isdir(p) and f in ("ui", "assets"):
            shutil.copytree(p, os.path.join(target, f), dirs_exist_ok=True)
    gi = os.path.join(target, ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w", encoding="utf-8") as fh:
            fh.write(GITIGNORE)
    print("Project created at %s from example '%s'." % (target, a.example))
    print("Next: python scripts/preflight.py, then your logo into assets/logo_src/ and python scripts/01_trace_logo.py")


if __name__ == "__main__":
    main()
