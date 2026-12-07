"""Drive a Runpod GPU render farm for the film from this machine (Windows, macOS, Linux).

  python scripts/farm/farm.py gpus                                   live prices and stock (free)
  python scripts/farm/farm.py balance                                account balance and spend (free)
  python scripts/farm/farm.py estimate --gpu "NVIDIA GeForce RTX 4090" --count 4
  python scripts/farm/farm.py create --count 4 --max-usd 8           plan only: prints the estimate
  python scripts/farm/farm.py create --count 4 --max-usd 8 --yes     rent the pods (paid)
  python scripts/farm/farm.py start --samples 96                     upload, GPU test frame, split frames, start
  python scripts/farm/farm.py status                                 frames done per pod, spend so far vs cap
  python scripts/farm/farm.py fetch                                  pack each range, download, verify sha + frames
  python scripts/farm/farm.py remove --yes                           delete pods whose range is verified locally
  python scripts/farm/farm.py remove --force --yes                   delete every pod in the state file
Every paid or remote command accepts --dry-run (prints what it would do, touches nothing).

Needs runpodctl 3.x (noun-verb commands; checked against v3.1, Dec 2026) signed in with
RUNPOD_API_KEY (environment or the project's gitignored .env), an SSH key registered with
`runpodctl ssh add-key --key-file ~/.ssh/id_ed25519.pub`, ssh/scp on PATH, and ffprobe.
State (pod ids, ranges, rates, cap) lives in renders/farm_state.json.
"""
import argparse, concurrent.futures as cf, hashlib, json, math, os, re, shutil, subprocess, sys, tarfile, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
ROOT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import film
from toolpaths import find_ffmpeg, find_ffprobe, load_env

STATE = os.path.join(ROOT, "renders", "farm_state.json")
IMAGE = "runpod/pytorch:2.2.0-cu1281-torch280-ubuntu2404"     # Docker Hub runpod/pytorch, pushed 2026-11-24
# Seconds per 4K frame at 96 samples + denoise, Cycles OptiX. Measured on two films (Nov 2026) except where marked.
SPEED = {"5090": 6.0, "4090": 8.0, "L40S": 12.0, "6000 Ada": 12.0, "A40": 20.0, "A5000": 25.0, "3090": 22.0, "A6000": 22.0}
SPEED_MEASURED = {"4090", "L40S", "A5000"}
SETUP_HOURS = 0.25          # per pod: Blender download, upload, test frame, encode, download, idle tail
SAFETY = 1.3                # the estimate is multiplied by this before it is compared with the cap
GPU_DEFAULT = "NVIDIA GeForce RTX 4090"


# ---- helpers ----------------------------------------------------------------------------------------
def rp():
    exe = shutil.which("runpodctl") or shutil.which(os.path.expanduser("~/.local/bin/runpodctl"))
    if not exe:
        sys.exit("runpodctl not found: install it from github.com/runpod/runpodctl/releases (see references/farm.md)")
    return exe


def rp_json(*args):
    """Run runpodctl and parse its JSON output (v3 prints JSON by default)."""
    r = subprocess.run([rp(), *args], capture_output=True, text=True)
    txt = (r.stdout or "") + (r.stderr or "")
    i = min([k for k in (txt.find("{"), txt.find("[")) if k >= 0], default=-1)
    if i < 0:
        return None, txt.strip()
    try:
        return json.JSONDecoder().raw_decode(txt[i:])[0], txt.strip()
    except ValueError:
        return None, txt.strip()


def speed(gpu):
    for k, v in SPEED.items():
        if k in gpu:
            return v
    return 16.0


def read_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"cap_usd": None, "pods": []}


def write_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)


def live_price(gpu, cloud):
    data, _ = rp_json("gpu", "list")
    for g in data or []:
        if g.get("gpuId") == gpu:
            return g.get("securePricePerHr" if cloud == "SECURE" else "communityPricePerHr"), g.get("stockStatus")
    return None, None


def estimate(gpu, count, price, frames=None):
    frames = film.CG_END if frames is None else frames
    hours = frames * speed(gpu) / 3600 + count * SETUP_HOURS
    return hours * price * SAFETY, frames * speed(gpu) / 3600 / max(1, count) + SETUP_HOURS


def spent(pods):
    now = time.time()
    return sum((p.get("cost") or 0) * (now - p.get("created", now)) / 3600 for p in pods)


def ssh_target(pod_id):
    """(host, port) once the pod has a public SSH port, else None. Reads `pod get`, then `ssh info`."""
    for args in (("pod", "get", pod_id), ("ssh", "info", pod_id)):
        d, _ = rp_json(*args)
        if not isinstance(d, dict):
            continue
        s = d.get("ssh") if isinstance(d.get("ssh"), dict) else d
        if s.get("ip") and s.get("port"):
            return s["ip"], int(s["port"])
        cmd = s.get("ssh_command") or s.get("sshCommand") or s.get("command") or ""
        m_host, m_port = re.search(r"@([\w.\-]+)", cmd), re.search(r"-p\s*(\d+)", cmd)
        if m_host and m_port:
            return m_host.group(1), int(m_port.group(1))
        for port in (d.get("runtime") or {}).get("ports") or []:      # older response shape
            if port.get("privatePort") == 22 and port.get("isIpPublic"):
                return port["ip"], int(port["publicPort"])
    return None


class Pod:
    def __init__(self, pod_id, key):
        self.id, self.key, self.t = pod_id, key, None

    def _opts(self):
        return ["-i", self.key, "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=" + os.devnull,
                "-o", "ServerAliveInterval=30", "-o", "ConnectTimeout=25", "-o", "LogLevel=ERROR", "-o", "BatchMode=yes"]

    def target(self):
        self.t = self.t or ssh_target(self.id)
        return self.t

    def run(self, cmd, timeout=900):
        t = self.target()
        if not t:
            return "ssh not ready"
        r = subprocess.run(["ssh", *self._opts(), "-p", str(t[1]), "root@" + t[0], cmd], capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()

    def put(self, local, remote):
        t = self.target()
        if not t:
            return False
        return subprocess.run(["scp", *self._opts(), "-P", str(t[1]), local, "root@%s:%s" % (t[0], remote)], capture_output=True).returncode == 0

    def get(self, remote, local):
        t = self.target()
        if not t:
            return False
        return subprocess.run(["scp", *self._opts(), "-P", str(t[1]), "root@%s:%s" % (t[0], remote), local], capture_output=True).returncode == 0


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---- commands --------------------------------------------------------------------------------------
def cmd_gpus(a):
    data, raw = rp_json("gpu", "list")
    if not isinstance(data, list):
        sys.exit(raw[:400])
    print("%-46s %8s %10s  %s" % ("gpu id", "secure", "community", "stock   (USD per hour, live)"))
    for g in sorted(data, key=lambda g: g.get("securePricePerHr") or 99):
        print("%-46s %8s %10s  %s" % (g.get("gpuId"), g.get("securePricePerHr"), g.get("communityPricePerHr"), g.get("stockStatus")))


def cmd_balance(a):
    d, raw = rp_json("user")
    if not isinstance(d, dict):
        sys.exit(raw[:400])
    keep = {k: v for k, v in d.items() if re.search(r"balance|spend|credit", k, re.I)}
    print(json.dumps(keep or d, indent=2))


def cmd_estimate(a):
    price = a.price
    if price is None:
        price, stock = live_price(a.gpu, a.cloud)
        if price is None:
            sys.exit("no live price for %r (%s): pass --price, or check the id with `farm.py gpus`" % (a.gpu, a.cloud))
    usd, wall = estimate(a.gpu, a.count, price)
    tag = "" if any(k in a.gpu for k in SPEED_MEASURED) else " (speed is an estimate for this GPU, not a measurement)"
    print("%d frames at 4K / 96 samples on %d x %s (%s, $%.2f/hr): about %.0f min wall-clock, about $%.2f with a %.1fx safety margin%s"
          % (film.CG_END, a.count, a.gpu, a.cloud, price, wall * 60, usd, SAFETY, tag))
    return usd, price


def cmd_create(a):
    if a.max_usd is None:
        sys.exit("create needs a spending cap: --max-usd N (ask the user for it first)")
    usd, price = cmd_estimate(a)
    s = read_state()
    if usd > a.max_usd:
        sys.exit("STOP: the estimate $%.2f is above the cap $%.2f. Raise the cap or pick a cheaper GPU (farm.py gpus)." % (usd, a.max_usd))
    cmd = [rp(), "pod", "create", "--name", "film-render-N", "--image", a.image, "--gpu-id", a.gpu, "--cloud-type", a.cloud,
           "--container-disk-in-gb", str(a.disk), "--ports", "22/tcp"]
    if a.dry_run or not a.yes:
        print("\nwould run %d x: %s" % (a.count, subprocess.list2cmdline(cmd)))
        print("Nothing rented. Re-run with --yes to rent %d pod(s) at about $%.2f/hr in total." % (a.count, a.count * price))
        return
    s["cap_usd"] = a.max_usd
    n = len(s["pods"])
    for i in range(a.count):
        cmd[4] = "film-render-%d" % (n + 1)
        d, raw = rp_json(*cmd[1:])
        if not isinstance(d, dict) or not d.get("id"):
            print("no more capacity for %s (%s): %s" % (a.gpu, a.cloud, raw[:300]))
            break
        n += 1
        s["pods"].append({"id": d["id"], "gpu": a.gpu, "cost": d.get("costPerHr") or price, "created": time.time(),
                          "start": -1, "end": -1, "verified": False})
        print("created %s  %s  $%s/hr" % (d["id"], a.gpu, d.get("costPerHr") or price))
        write_state(s)
    print("pods: %d   burn: $%.2f/hr   cap $%.2f" % (len(s["pods"]), sum(p["cost"] for p in s["pods"]), a.max_usd))


def package():
    tar = os.path.join(tempfile.gettempdir(), "film_project.tar")
    need = [os.path.join(ROOT, "blend", "film.blend")]
    if not os.path.exists(need[0]):
        sys.exit("blend/film.blend is missing: run the full 03_build_scene.py first")
    with tarfile.open(tar, "w") as t:
        t.add(need[0], "blend/film.blend")
        for d in ("scripts", "ui", os.path.join("assets", "fonts")):
            if os.path.isdir(os.path.join(ROOT, d)):
                t.add(os.path.join(ROOT, d), d.replace(os.sep, "/"), filter=lambda ti: None if "__pycache__" in ti.name else ti)
        for f in ("logo_traced.json", "logo_traced.svg"):
            if os.path.exists(os.path.join(ROOT, "assets", f)):
                t.add(os.path.join(ROOT, "assets", f), "assets/" + f)
    return tar


def cmd_start(a):
    s = read_state()
    pods = s["pods"]
    if not pods:
        sys.exit("no pods in renders/farm_state.json: run create first")
    total = film.CG_END
    weights = [1 / speed(p["gpu"]) for p in pods]
    at = 0
    for i, p in enumerate(pods):                       # split in proportion to measured speed
        n = total - at if i == len(pods) - 1 else int(round(total * weights[i] / sum(weights)))
        p["start"], p["end"] = at, at + n - 1
        at += n
    for p in pods:
        print("%s  %-28s frames %4d-%-4d" % (p["id"], p["gpu"], p["start"], p["end"]))
    if a.dry_run:
        print("dry run: nothing uploaded or started"); return
    write_state(s)
    tar = package()
    size = os.path.getsize(tar)
    print("package %.0f MB, %d frames over %d pods" % (size / 1e6, total, len(pods)))

    def one(p):
        pod = Pod(p["id"], a.key)
        for _ in range(60):
            if pod.target() and "up" in pod.run("echo up", timeout=60):
                break
            pod.t = None
            time.sleep(8)
        else:
            return "%s  NEVER REACHABLE: remove it and create another" % p["id"]
        for _ in range(3):
            pod.put(tar, "/workspace/project.tar")
            if pod.run("stat -c %s /workspace/project.tar").strip().endswith(str(size)):
                break
        pod.put(os.path.join(HERE, "pod_setup.sh"), "/workspace/pod_setup.sh")
        o = pod.run("sed -i 's/\\r$//' /workspace/pod_setup.sh; BLENDER_VER=%s TEST_FRAME=%d bash /workspace/pod_setup.sh 2>&1 | tail -4; "
                    "sed -i 's/\\r$//' /workspace/film/scripts/farm/*.sh" % (a.blender, film.CG_END // 2), timeout=1800)
        if "SETUP_OK" not in o:
            return "%s  SETUP FAILED: %s" % (p["id"], " | ".join(o.splitlines()[-3:]))
        o = pod.run("cd /workspace/film && bash scripts/farm/pod_render.sh %d %d %d" % (p["start"], p["end"], a.samples))
        return "%s  %s" % (p["id"], o.splitlines()[-1] if o else "")

    with cf.ThreadPoolExecutor(len(pods)) as ex:
        for line in ex.map(one, pods):
            print(line)


def cmd_status(a):
    s = read_state()
    tot = 0
    for p in s["pods"]:
        if a.dry_run:
            print("%s  %4d-%-4d  (dry run: not contacted)" % (p["id"], p["start"], p["end"])); continue
        o = Pod(p["id"], a.key).run("cd /workspace/film 2>/dev/null && n=0; for i in $(seq %d %d); do [ -s $(printf 'renders/frames_4k/f%%04d.png' $i) ] && n=$((n+1)); done; echo $n $(pgrep -c -x blender)"
                                    % (p["start"], p["end"]), timeout=120).split()
        done = int(o[0]) if o and o[0].isdigit() else 0
        tot += done
        print("%s  %4d-%-4d  %4d/%-4d done  rendering=%s  verified=%s" % (p["id"], p["start"], p["end"], done, p["end"] - p["start"] + 1,
                                                                        o[1] if len(o) > 1 else "?", p["verified"]))
    cost = spent(s["pods"])
    cap = s.get("cap_usd")
    print("total frames: %d   spend so far about $%.2f%s" % (tot, cost, "" if not cap else " of the $%.2f cap" % cap))
    if cap and cost > 0.8 * cap:
        print("WARNING: spend is above 80%% of the cap. Fetch what is done and remove pods, or ask the user to raise the cap.")


def cmd_fetch(a):
    s = read_state()
    os.makedirs(os.path.join(ROOT, "renders", "mezz"), exist_ok=True)
    probe = find_ffprobe()
    if not probe:
        sys.exit("ffprobe not found (comes with FFmpeg)")
    todo = [p for p in s["pods"] if not p["verified"]]
    if a.dry_run:
        for p in todo:
            print("would fetch %s frames %d-%d -> renders/mezz/cg_%04d_%04d.mkv" % (p["id"], p["start"], p["end"], p["start"], p["end"]))
        return

    def one(p):
        pod, name = Pod(p["id"], a.key), "cg_%04d_%04d.mkv" % (p["start"], p["end"])
        for _ in range(240):
            o = pod.run("cd /workspace/film && if pgrep -x blender >/dev/null; then echo STILL_RENDERING; "
                        "else bash scripts/farm/pod_encode.sh %d %d %d 2>&1 | tail -6; fi" % (p["start"], p["end"], film.FPS), timeout=1800)
            if name in o:
                break
            time.sleep(15)
        else:
            return p, False, "not ready: " + " | ".join(o.splitlines()[-2:])
        local = os.path.join(ROOT, "renders", "mezz", name)
        remote_sha = ""
        for _ in range(3):
            pod.get("/workspace/film/mezz/" + name, local)
            remote_sha = pod.run("cut -c1-64 /workspace/film/mezz/%s.sha256" % name).strip()
            if os.path.exists(local) and remote_sha == sha256(local):
                break
        r = subprocess.run([probe, "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
                            "-of", "csv=p=0", local], capture_output=True, text=True)
        nf = int(r.stdout.strip() or 0)
        want = p["end"] - p["start"] + 1
        good = os.path.exists(local) and remote_sha == sha256(local) and nf == want
        return p, good, "%s  %.0f MB  frames %d/%d  sha %s" % (name, os.path.getsize(local) / 1e6 if os.path.exists(local) else 0, nf, want,
                                                              "match" if good else "MISMATCH")

    with cf.ThreadPoolExecutor(max(1, len(todo))) as ex:
        for p, good, note in ex.map(one, todo):
            print(p["id"], note)
            p["verified"] = p["verified"] or good
    write_state(s)
    if s["pods"] and all(p["verified"] for p in s["pods"]):
        parts = sorted(s["pods"], key=lambda p: p["start"])
        lst = os.path.join(ROOT, "renders", "mezz", "concat.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for p in parts:
                f.write("file 'cg_%04d_%04d.mkv'\n" % (p["start"], p["end"]))
        out = os.path.join(ROOT, "renders", "mezz", "cg_full.mkv")
        subprocess.run([find_ffmpeg(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
        print("all ranges verified -> renders/mezz/cg_full.mkv. Next: remove the pods (farm.py remove --yes).")


def cmd_remove(a):
    s = read_state()
    drop = [p for p in s["pods"] if p["verified"] or a.force]
    keep = [p for p in s["pods"] if p not in drop]
    for p in keep:
        print("%s kept: its range is not verified locally (--force drops it and its frames)" % p["id"])
    if not drop:
        print("nothing to remove"); return
    if a.dry_run or not a.yes:
        for p in drop:
            print("would run: runpodctl pod delete %s" % p["id"])
        print("Nothing deleted. Re-run with --yes to delete %d pod(s)." % len(drop)); return
    for p in drop:
        _, raw = rp_json("pod", "delete", p["id"])
        print("%s deleted: %s" % (p["id"], re.sub(r"\s+", " ", raw)[:160]))
    print("spend for the removed pods: about $%.2f" % spent(drop))
    s["pods"] = keep
    write_state(s)
    d, raw = rp_json("pod", "list")
    print("pods still listed by Runpod: %s" % (len(d) if isinstance(d, list) else raw[:200]))
    print("Also check the console for network volumes; they bill while they exist.")


def main():
    load_env(ROOT)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    key = os.environ.get("RUNPOD_SSH_KEY", os.path.expanduser("~/.ssh/id_ed25519"))

    def common(p, dry=True):
        p.add_argument("--key", default=key, help="private SSH key registered with runpodctl (default %(default)s or RUNPOD_SSH_KEY)")
        if dry:
            p.add_argument("--dry-run", action="store_true", help="print what would happen, touch nothing")
        return p

    sub.add_parser("gpus", help="live GPU prices and stock")
    sub.add_parser("balance", help="account balance and spend")
    for name in ("estimate", "create"):
        p = common(sub.add_parser(name, help="estimate the render cost" if name == "estimate" else "rent pods (paid; needs --max-usd and --yes)"),
                   dry=name == "create")
        p.add_argument("--gpu", default=GPU_DEFAULT, help="gpu id from `farm.py gpus` (default %(default)s)")
        p.add_argument("--cloud", default="SECURE", choices=["SECURE", "COMMUNITY"],
                       help="SECURE (default) always maps SSH; COMMUNITY is cheaper but may have no public port 22")
        p.add_argument("--count", type=int, default=4)
        p.add_argument("--price", type=float, help="USD per hour, if the live price cannot be read")
        if name == "create":
            p.add_argument("--max-usd", type=float, help="spending cap for the whole render (required)")
            p.add_argument("--yes", action="store_true", help="really rent the pods")
            p.add_argument("--image", default=IMAGE)
            p.add_argument("--disk", type=int, default=60, help="container disk in GB (4K 16-bit PNGs are about 25 MB each)")
    p = common(sub.add_parser("start", help="upload, verify GPU rendering, start each range"))
    p.add_argument("--samples", type=int, default=96)
    p.add_argument("--blender", default="5.3.0", help="Blender version installed on the pods (default %(default)s; 5.2.5 is the LTS)")
    common(sub.add_parser("status", help="frames done per pod, spend vs cap"))
    common(sub.add_parser("fetch", help="pack, download and verify each range"))
    p = common(sub.add_parser("remove", help="delete pods (needs --yes)"))
    p.add_argument("--force", action="store_true", help="also delete pods whose range is not verified")
    p.add_argument("--yes", action="store_true", help="really delete")
    a = ap.parse_args()
    {"gpus": cmd_gpus, "balance": cmd_balance, "estimate": cmd_estimate, "create": cmd_create, "start": cmd_start,
     "status": cmd_status, "fetch": cmd_fetch, "remove": cmd_remove}[a.cmd](a)


if __name__ == "__main__":
    main()
