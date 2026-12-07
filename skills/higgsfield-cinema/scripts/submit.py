#!/usr/bin/env python3
"""Higgsfield API client: batch jobs with checkpoints, a spend cap and safe retries.

Nothing that costs money or leaves the machine runs without --run. Every submission carries
a deterministic Idempotency-Key and is journaled in <jobs-dir>/.hf-state/, so a crash, a
timeout or a re-run resumes the same server-side request instead of paying twice.

Commands
  batch JOBS.json         plan (default) or run a jobs file, stage by stage
  run MODEL --args JSON   one job (same engine as batch, state in the current folder)
  estimate MODEL --args   ask Higgsfield what a request would cost (free, needs a key)
  probe MODEL [--args]    send deliberately wrong values to the estimate endpoint to read enums
  status ID | cancel ID | delete ID --yes
  upload FILE             upload a local image/video/audio and print its public URL
  spec                    list the models and fields in the public OpenAPI spec (no key)

Keys (environment or ./.env, never printed):
  HF_API_KEY_ID + HF_API_KEY_SECRET, or HF_KEY="id:secret". Optional HF_API_BASE.

References inside job args:
  "@file:path/to.png"   upload that local file, use its public URL
  "@output:<job-id>"    upload that job's downloaded (and cropped) file
  "@url:<job-id>"       that job's first output URL as returned (CDN, kept about 7 days)
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hf_common import (NET_ERRORS, HttpError, Ledger, add_spend_args, download, env, gate_exit,  # noqa: E402
                       http, is_placeholder, sha256_file, spend_gate, stable_key, utf8_stdout)

SPEC_URL = "https://docs.higgsfield.ai/docs/openapi.json"
TERMINAL = {"completed", "failed", "nsfw", "canceled", "cancelled"}
UPLOAD_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
                ".gif": "image/gif", ".wav": "audio/wav", ".mp4": "video/mp4"}


# ---------------------------------------------------------------- auth + low level
def base_url(root: Path) -> str:
    return env("HF_API_BASE", root, "https://api.higgsfield.ai").rstrip("/")


def auth(root: Path) -> dict:
    kid, sec = env("HF_API_KEY_ID", root), env("HF_API_KEY_SECRET", root)
    combined = f"{kid}:{sec}" if kid and sec else env("HF_KEY", root)
    if not combined or ":" not in combined or is_placeholder(combined.split(":")[0]):
        sys.exit("error: no Higgsfield key. Set HF_API_KEY_ID and HF_API_KEY_SECRET (or HF_KEY='id:secret') "
                 "in the environment or ./.env. Create a key in the Higgsfield console; never paste it in chat.")
    return {"Authorization": f"Key {combined}"}


def retry_after(e: HttpError) -> float:
    for k, v in e.headers.items():
        if k.lower() == "retry-after":
            try:
                return float(v)
            except ValueError:
                pass
    try:
        return float(json.loads(e.body)["detail"]["retry_after_seconds"])
    except Exception:
        return 30.0


def submit_request(root: Path, model: str, args: dict, key: str, tries: int = 6) -> dict:
    """POST /{model}. Retries 429/503/network errors with the SAME Idempotency-Key."""
    url = f"{base_url(root)}/{model.strip('/')}"
    hdrs = {**auth(root), "Idempotency-Key": key}
    for attempt in range(tries):
        try:
            return http("POST", url, hdrs, args, timeout=60)
        except HttpError as e:
            if e.status == 429:
                wait = retry_after(e)
                print(f"  [429] queue full - waiting {wait:.0f}s (nothing was charged)")
                time.sleep(wait + random.uniform(0, 3))
                continue
            if e.status >= 500:
                time.sleep(min(60, 2 ** attempt) + random.uniform(0, 1))
                continue
            raise
        except NET_ERRORS as e:
            print(f"  [net] {type(e).__name__} on submit - retrying with the same key")
            time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(f"submit to {model} failed after {tries} tries")


def get_status(root: Path, rid: str, status_url: str | None = None) -> dict:
    url = status_url or f"{base_url(root)}/requests/{rid}/status"
    return http("GET", url, auth(root), timeout=30)


def outputs(payload: dict) -> list[tuple[str, str]]:
    """(url, kind) for every artefact in a completed status payload."""
    found: list[tuple[str, str]] = []

    def add(v, kind):
        if isinstance(v, str) and v.startswith("http"):
            found.append((v, kind))
        elif isinstance(v, dict) and isinstance(v.get("url"), str):
            found.append((v["url"], kind))

    for key, kind in (("images", "image"), ("videos", "video"), ("audios", "audio")):
        for item in payload.get(key) or []:
            add(item, kind)
    for key, kind in (("video", "video"), ("image", "image"), ("audio", "audio")):
        add(payload.get(key), kind)
    seen, uniq = set(), []
    for u, k in found:
        if u not in seen:
            seen.add(u)
            uniq.append((u, k))
    return uniq


def parse_usd(reply) -> float | None:
    """The estimate reply's field names are not documented; take the first plausible number."""
    if isinstance(reply, (int, float)):
        return float(reply)
    if isinstance(reply, dict):
        for k, v in reply.items():
            if any(w in k.lower() for w in ("usd", "cost", "price", "amount", "total")):
                n = parse_usd(v)
                if n is not None:
                    return n
        for v in reply.values():
            if isinstance(v, (dict, list)):
                n = parse_usd(v)
                if n is not None:
                    return n
    if isinstance(reply, list):
        for v in reply:
            n = parse_usd(v)
            if n is not None:
                return n
    return None


def estimate(root: Path, model: str, args: dict):
    return http("POST", f"{base_url(root)}/estimate/{model.strip('/')}", auth(root), args, timeout=30)


def upload_file(root: Path, path: Path) -> str:
    ct = UPLOAD_TYPES.get(path.suffix.lower())
    if not ct:
        sys.exit(f"error: {path.suffix} is not an accepted upload type ({', '.join(sorted(UPLOAD_TYPES))})")
    meta = http("POST", f"{base_url(root)}/files/generate-upload-url", auth(root), {"content_type": ct})
    hdrs = {"Content-Type": ct, **(meta.get("upload_headers") or {})}
    # The presigned storage URL must NOT receive the Higgsfield Authorization header.
    http("PUT", meta["upload_url"], hdrs, path.read_bytes(), timeout=300, raw=True)
    return meta["public_url"]


# ---------------------------------------------------------------- job engine
class Engine:
    def __init__(self, jobs_doc: dict, root: Path, args):
        self.doc, self.root, self.args = jobs_doc, root, args
        self.state_dir = root / ".hf-state"
        self.ledger = Ledger(root / "hf-ledger.jsonl")
        self.jobs = {j["id"]: j for j in jobs_doc.get("jobs", [])}
        self.uploads_path = self.state_dir / "uploads.json"

    # --- state
    def spath(self, jid: str) -> Path:
        return self.state_dir / f"{jid}.json"

    def state(self, jid: str) -> dict:
        p = self.spath(jid)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def save(self, jid: str, st: dict) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.spath(jid).write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")

    def reset(self, jid: str) -> None:
        st = self.state(jid)
        self.save(jid, {"attempt": int(st.get("attempt", 0)) + 1, "reset_at": now()})
        print(f"[reset] {jid}: the next --run submits a fresh request")

    # --- planning
    def out_dir(self, job: dict) -> Path:
        return self.root / job.get("out", self.doc.get("out", "outputs"))

    def args_hash(self, job: dict) -> str:
        return stable_key(job["model"], job.get("args", {}))

    def classify(self, job: dict) -> str:
        st = self.state(job["id"])
        if st.get("status") == "completed" and all(Path(f).exists() for f in st.get("files", [])):
            return "changed" if st.get("args_hash") != self.args_hash(job) else "done"
        if st.get("request_id") and st.get("status") not in TERMINAL:
            return "pending"
        if st.get("status") in TERMINAL:
            return st["status"]
        return "new"

    def blockers(self, job: dict) -> list[str]:
        out = []
        if is_placeholder(job.get("model")):
            out.append("model is a placeholder - pick one in the console (references/02-models.md)")

        def walk(v):
            if isinstance(v, dict):
                for x in v.values():
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)
            elif isinstance(v, str):
                if v.startswith("PASTE_"):
                    out.append(f"placeholder value {v}")
                elif v.startswith("@file:") and not (self.root / v[6:]).exists():
                    out.append(f"missing file {v[6:]}")
                elif v.startswith(("@output:", "@url:")):
                    ref = v.split(":", 1)[1]
                    if ref not in self.jobs:
                        out.append(f"unknown job {ref}")
        walk(job.get("args", {}))
        return out

    def price(self, job: dict) -> float | None:
        if isinstance(job.get("price_usd"), (int, float)):
            return float(job["price_usd"])
        p = (self.doc.get("pricing_usd") or {}).get(job["model"])
        if isinstance(p, (int, float)):
            return float(p)
        if isinstance(p, dict):
            if isinstance(p.get("per_job"), (int, float)):
                return float(p["per_job"])
            if isinstance(p.get("per_second"), (int, float)):
                return float(p["per_second"]) * float(job.get("args", {}).get("duration", 5))
        return None

    # --- references
    def resolve(self, v):
        if isinstance(v, dict):
            return {k: self.resolve(x) for k, x in v.items()}
        if isinstance(v, list):
            return [self.resolve(x) for x in v]
        if isinstance(v, str) and v.startswith("@file:"):
            return self.upload_cached(self.root / v[6:])
        if isinstance(v, str) and v.startswith(("@output:", "@url:")):
            kind, ref = v[1:].split(":", 1)
            st = self.state(ref)
            if st.get("status") != "completed":
                raise RuntimeError(f"needs job {ref} to be completed first")
            if kind == "url":
                return st["urls"][0]
            return self.upload_cached(Path(st["files"][0]))
        return v

    def upload_cached(self, path: Path) -> str:
        cache = json.loads(self.uploads_path.read_text(encoding="utf-8")) if self.uploads_path.exists() else {}
        digest = sha256_file(path)
        if digest in cache and not self.args.reupload:
            return cache[digest]["public_url"]
        print(f"  [upload] {path.name}")
        url = upload_file(self.root, path)
        cache[digest] = {"public_url": url, "file": path.name, "uploaded_at": now()}
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
        return url

    # --- execution
    def submit(self, job: dict) -> None:
        jid = job["id"]
        st = self.state(jid)
        attempt = int(st.get("attempt", 0))
        args = self.resolve(job.get("args", {}))
        key = stable_key(jid, job["model"], args, attempt)
        reply = submit_request(self.root, job["model"], args, key)
        rid = reply.get("request_id") or reply.get("id")
        if not rid:
            raise RuntimeError(f"no request_id in reply: {str(reply)[:300]}")
        st = {"request_id": rid, "status": reply.get("status", "queued"), "status_url": reply.get("status_url"),
              "cancel_url": reply.get("cancel_url"), "model": job["model"], "attempt": attempt,
              "idempotency_key": key, "args_hash": self.args_hash(job), "submitted_at": now()}
        self.save(jid, st)
        self.ledger.write(event="submit", job=jid, model=job["model"], request_id=rid, est_usd=self.price(job))
        print(f"  [submit] {jid} -> {rid}")

    def finish(self, job: dict, payload: dict) -> None:
        jid, st = job["id"], self.state(job["id"])
        status = str(payload.get("status", "")).lower()
        st["status"] = status
        if status == "completed":
            arts = outputs(payload)
            files, urls = [], []
            for i, (u, kind) in enumerate(arts):
                ext = Path(urlparse(u).path).suffix or {"image": ".png", "video": ".mp4", "audio": ".mp3"}[kind]
                dest = self.out_dir(job) / (f"{jid}{ext}" if i == 0 else f"{jid}-{i + 1}{ext}")
                download(u, dest)
                if kind == "image":
                    crop_if_needed(dest, job.get("crop_to", self.doc.get("aspect")))
                files.append(str(dest))
                urls.append(u)
            st.update(files=files, urls=urls, kinds=[k for _, k in arts], completed_at=now(),
                      expires_at=payload.get("expires_at"))
            print(f"  [done] {jid}: " + ", ".join(Path(f).name for f in files))
        elif status == "nsfw":
            print(f"  [nsfw] {jid}: rejected by moderation. Rewrite the prompt (references/06-safety-and-consent.md), "
                  f"then --reset {jid}.")
        else:
            print(f"  [{status}] {jid}: {json.dumps(payload)[:300]}  (fix, then --reset {jid})")
        self.save(jid, st)
        self.ledger.write(event="terminal", job=jid, model=job["model"], status=status,
                          request_id=st.get("request_id"))

    def poll_all(self, jobs: list[dict]) -> None:
        pending = {j["id"]: j for j in jobs if self.state(j["id"]).get("request_id")
                   and self.state(j["id"]).get("status") not in TERMINAL}
        t0, last = time.time(), {}
        while pending:
            for jid in list(pending):
                st = self.state(jid)
                try:
                    payload = get_status(self.root, st["request_id"], st.get("status_url"))
                except HttpError as e:
                    if e.status in (429,) or e.status >= 500:
                        continue
                    raise
                except NET_ERRORS as e:  # fresh connection next time; the job keeps running server-side
                    print(f"  [net] {jid}: {type(e).__name__} - will retry")
                    continue
                status = str(payload.get("status", "")).lower()
                if status != last.get(jid):
                    print(f"  [{int(time.time() - t0):4d}s] {jid}: {status}")
                    last[jid] = status
                if status in TERMINAL:
                    self.finish(pending.pop(jid), payload)
                elif status != st.get("status"):
                    st["status"] = status
                    self.save(jid, st)
            if pending:
                if time.time() - t0 > self.args.timeout:
                    print(f"[stop] still running after {self.args.timeout:.0f}s: {', '.join(pending)}. "
                          "Re-run the same command later to resume (no new charge).")
                    return
                time.sleep(self.args.interval)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def crop_if_needed(path: Path, aspect: str | None) -> None:
    """Center-crop an image to the film's aspect (some image models return squares)."""
    if not aspect:
        return
    try:
        from PIL import Image
    except ImportError:
        print("  [warn] Pillow not installed - skipped the aspect check (pip install pillow)")
        return
    aw, ah = (int(x) for x in aspect.split(":"))
    with Image.open(path) as im:
        w, h = im.size
        if abs(w / h - aw / ah) < 0.01:
            return
        tw = round(h * aw / ah)
        if tw <= w:
            box = ((w - tw) // 2, 0, (w - tw) // 2 + tw, h)
        else:
            th = round(w * ah / aw)
            box = (0, (h - th) // 2, w, (h - th) // 2 + th)
        im.save(path.with_name(path.stem + ".orig" + path.suffix))
        im.crop(box).save(path)
    print(f"  [crop] {path.name}: {w}x{h} -> {aspect}")


# ---------------------------------------------------------------- commands
def cmd_batch(doc: dict, root: Path, a) -> int:
    eng = Engine(doc, root, a)
    for jid in a.reset or []:
        if jid not in eng.jobs:
            sys.exit(f"error: unknown job id {jid}")
        eng.reset(jid)
    jobs = list(eng.jobs.values())
    if a.only:
        wanted = set(a.only.split(","))
        jobs = [j for j in jobs if j["id"] in wanted]
    if a.stage is not None:
        jobs = [j for j in jobs if int(j.get("stage", 1)) == a.stage]
    if not jobs:
        sys.exit("error: no jobs selected")

    rows, new, est_total, unknown = [], [], 0.0, 0
    for j in jobs:
        state = eng.classify(j)
        blocks = eng.blockers(j) if state in ("new", "changed") else []
        price = eng.price(j)
        if a.estimate and state == "new" and not blocks:
            try:
                reply = estimate(root, j["model"], j.get("args", {}))
                price = parse_usd(reply)
                print(f"[estimate] {j['id']}: {json.dumps(reply)[:200]}")
            except Exception as e:  # unresolved @refs or a model without estimates
                print(f"[estimate] {j['id']}: unavailable ({str(e)[:120]})")
        if state == "new" and not blocks:
            new.append((j, price))
            if price is None:
                unknown += 1
            else:
                est_total += price
        rows.append((j, state, blocks, price))

    print(f"{'id':<16} {'stage':<5} {'state':<9} {'est USD':<8} model")
    for j, state, blocks, price in rows:
        p = f"{price:.2f}" if price is not None else "?"
        print(f"{j['id']:<16} {j.get('stage', 1)!s:<5} {state:<9} {p:<8} {j['model']}")
        for b in blocks:
            print(f"{'':<16} blocked: {b}")
        if state == "changed":
            print(f"{'':<16} args changed since the last run; --reset {j['id']} to regenerate")
    resumable = [j for j, s, _, _ in rows if s == "pending"]
    print(f"[plan] {len(new)} new submission(s), {len(resumable)} to resume, "
          f"spent so far (ledger estimates): USD {eng.ledger.total_estimated():.2f}")

    if a.max_jobs is not None and len(new) > a.max_jobs:
        print(f"[plan] --max-jobs {a.max_jobs}: only the first {a.max_jobs} new job(s) will be sent")
        new = new[: a.max_jobs]
    est = None if unknown else est_total
    if not new and not resumable:
        print("[plan] nothing to do")
        return 0
    if not new:  # resuming already-paid requests costs nothing more
        if a.dry_run or not a.run:
            print("[plan] dry run - add --run to resume polling and download the results.")
            return 0
    elif not spend_gate("Higgsfield batch", est,
                        f"{len(new)} new job(s){f' ({unknown} without a price)' if unknown else ''}", a):
        return gate_exit(a)
    if est is None and a.max_usd is not None and est_total > a.max_usd:
        print(f"[stop] known prices alone (USD {est_total:.2f}) exceed the cap")
        return 1

    spent, ids_new = 0.0, {j["id"] for j, _ in new}
    for stage in sorted({int(j.get("stage", 1)) for j in jobs}):
        stage_jobs = [j for j in jobs if int(j.get("stage", 1)) == stage]
        for j in stage_jobs:
            if j["id"] not in ids_new:
                continue
            price = dict((x["id"], p) for x, p in new)[j["id"]]
            if a.max_usd is not None and price is not None and spent + price > a.max_usd:
                print(f"[stop] {j['id']} would pass the cap (USD {spent:.2f} + {price:.2f} > {a.max_usd:.2f})")
                continue
            try:
                eng.submit(j)
                spent += price or 0.0
            except (RuntimeError, HttpError) as e:
                print(f"  [error] {j['id']}: {str(e)[:300]}")
        eng.poll_all(stage_jobs)
    print(f"[spend] this run, estimated: USD {spent:.2f}{' + unpriced jobs' if unknown else ''}. "
          f"Check the console balance for the real figure. Ledger: {eng.ledger.path}")
    return 0


def load_args(text: str | None) -> dict:
    if not text:
        return {}
    if text.startswith("@") and Path(text[1:]).exists():
        text = Path(text[1:]).read_text(encoding="utf-8")
    return json.loads(text)


def main(argv: list[str] | None = None) -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def engine_flags(p):
        add_spend_args(p)
        p.add_argument("--estimate", action="store_true", help="price new jobs with the free estimate endpoint")
        p.add_argument("--max-jobs", type=int, default=None, help="hard cap on new submissions")
        p.add_argument("--interval", type=float, default=5.0, help="seconds between poll rounds")
        p.add_argument("--timeout", type=float, default=1800.0, help="stop polling after N seconds (resumable)")
        p.add_argument("--reupload", action="store_true", help="ignore the upload cache")
        p.add_argument("--reset", action="append", metavar="JOB_ID", help="forget a job so it is submitted again")

    b = sub.add_parser("batch", help="plan or run a jobs file")
    b.add_argument("jobs")
    b.add_argument("--only", help="comma-separated job ids")
    b.add_argument("--stage", type=int, default=None)
    engine_flags(b)

    r = sub.add_parser("run", help="one job")
    r.add_argument("model")
    r.add_argument("--args", required=True, help="JSON object, or @file.json")
    r.add_argument("--id", default=None, help="job id (default: derived from the model)")
    r.add_argument("--out", default="outputs")
    r.add_argument("--aspect", default=None, help="crop image outputs to this aspect, e.g. 9:16")
    r.add_argument("--price-usd", type=float, default=None)
    engine_flags(r)

    e = sub.add_parser("estimate", help="price one request (free, needs a key)")
    e.add_argument("model")
    e.add_argument("--args", required=True)

    pr = sub.add_parser("probe", help="read a model's accepted values from validation errors")
    pr.add_argument("model")
    pr.add_argument("--args", default=None, help="JSON with deliberately wrong values")
    pr.add_argument("--submit", action="store_true",
                    help="also submit the bad request and cancel it at once (may bill if it starts)")
    add_spend_args(pr)

    for name in ("status", "cancel", "delete"):
        p = sub.add_parser(name)
        p.add_argument("request_id")
        if name == "delete":
            p.add_argument("--yes", action="store_true", help="confirm deleting the request's files")
    u = sub.add_parser("upload")
    u.add_argument("file")
    u.add_argument("--run", action="store_true", help="actually upload (default: show what would happen)")
    sp = sub.add_parser("spec", help="list models and fields from the public OpenAPI spec")
    sp.add_argument("--url", default=SPEC_URL)

    a = ap.parse_args(argv)
    root = Path.cwd()

    if a.cmd == "batch":
        path = Path(a.jobs).resolve()
        return cmd_batch(json.loads(path.read_text(encoding="utf-8")), path.parent, a)
    if a.cmd == "run":
        jid = a.id or a.model.strip("/").replace("/", "-")
        doc = {"out": a.out, "aspect": a.aspect, "jobs": [{"id": jid, "model": a.model, "args": load_args(a.args),
                                                           **({"price_usd": a.price_usd} if a.price_usd is not None else {})}]}
        a.only, a.stage = None, None
        return cmd_batch(doc, root, a)
    if a.cmd == "estimate":
        print(json.dumps(estimate(root, a.model, load_args(a.args)), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "probe":
        bogus = load_args(a.args) or {"prompt": "probe", "aspect_ratio": "bogus", "resolution": "bogus",
                                      "duration": 999}
        try:
            print(json.dumps(estimate(root, a.model, bogus), indent=2, ensure_ascii=False))
            print("[probe] the estimate endpoint ACCEPTED these values - this model may not validate them.")
        except HttpError as err:
            print(f"[probe] {err.status}: {err.body[:1500]}")
        if a.submit:
            if not spend_gate(f"probe submit {a.model}", None, "1 deliberately broken request, cancelled at once", a):
                return gate_exit(a)
            reply = submit_request(root, a.model, bogus, stable_key("probe", a.model, bogus, now()), tries=1)
            rid = reply.get("request_id")
            print(f"[probe] ACCEPTED as {rid} - cancelling now")
            try:
                print(json.dumps(http("POST", f"{base_url(root)}/requests/{rid}/cancel", auth(root)), indent=2))
            except HttpError as err:
                print(f"[probe] cancel failed ({err.status}); it may already be running and billable: {err.body[:200]}")
            Ledger(root / "hf-ledger.jsonl").write(event="probe", model=a.model, request_id=rid)
        return 0
    if a.cmd == "status":
        print(json.dumps(get_status(root, a.request_id), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "cancel":
        print(json.dumps(http("POST", f"{base_url(root)}/requests/{a.request_id}/cancel", auth(root)), indent=2))
        return 0
    if a.cmd == "delete":
        if not a.yes:
            print("[plan] would delete the request's stored files (billing records stay). Add --yes.")
            return 0
        print(json.dumps(http("DELETE", f"{base_url(root)}/requests/{a.request_id}", auth(root)), indent=2))
        return 0
    if a.cmd == "upload":
        p = Path(a.file)
        if not p.exists():
            sys.exit(f"error: no such file {p}")
        ct = UPLOAD_TYPES.get(p.suffix.lower()) or mimetypes.guess_type(p.name)[0]
        print(f"[plan] upload {p.name} ({p.stat().st_size} bytes, {ct}) to Higgsfield storage")
        if not a.run:
            print("[plan] dry run - add --run to upload.")
            return 0
        print(upload_file(root, p))
        return 0
    if a.cmd == "spec":
        spec = http("GET", a.url, timeout=30)
        for path, ops in sorted((spec.get("paths") or {}).items()):
            for method, op in ops.items():
                if not isinstance(op, dict):
                    continue
                print(f"{method.upper():6} {path}")
                body = (((op.get("requestBody") or {}).get("content") or {}).get("application/json") or {}).get("schema") or {}
                if "$ref" in body:
                    ref = body["$ref"].split("/")[-1]
                    body = ((spec.get("components") or {}).get("schemas") or {}).get(ref, {})
                req = set(body.get("required") or [])
                for f, s in (body.get("properties") or {}).items():
                    extra = f" enum={s['enum']}" if "enum" in s else ""
                    print(f"         {'*' if f in req else ' '} {f}: {s.get('type', '?')}{extra}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
