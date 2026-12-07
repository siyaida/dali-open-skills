#!/usr/bin/env python3
"""bridge.py - Apollo.io to Twenty CRM, REST fallback for when the MCP servers are not connected.

Safe by default:
  * `plan` is offline. It maps Apollo JSON to Twenty payloads, applies the market filter and the
    dedupe rules, and prints a preview. Nothing is sent anywhere.
  * Every command that calls a remote API has --dry-run. `apply` writes only with --yes.
  * `apollo-enrich` needs --max-credits and refuses to go past it (or past the config cap).

Commands:
  check-config     validate the config and report which key variables are set (never their values)
  estimate         worst-case Apollo credits for a planned run
  apollo-search    free people search (no emails), market filters injected from the config
  apollo-enrich    bulk people enrichment, 10 per request, credit-capped
  crm-snapshot     read-only export of existing Twenty people and companies, for offline dedupe
  plan             offline: Apollo JSON + snapshot -> plan.json + preview table
  apply            execute plan.json against Twenty REST (re-checks duplicates live before each create)

Python 3.10+, standard library only. Keys come from environment variables (names set in the config),
optionally loaded from a .env file in the working directory.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

VERSION = "2.0.0"
APOLLO_BASE = "https://api.apollo.io/api/v1"
# Credit costs from docs.apollo.io, verified 2026-12-07. Plans differ: check your usage page.
CREDITS = {"person_enrich": 1, "mobile_phone": 8, "company_enrich": 1, "company_search_page": 1, "people_search": 0}
TWENTY_WRITE_PAUSE = 0.65  # seconds; Twenty allows about 100 requests per minute per workspace


class BridgeError(Exception):
    pass


# ---------------------------------------------------------------- config and secrets
def load_dotenv(path: str = ".env") -> None:
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if m and m.group(1) not in os.environ:
                os.environ[m.group(1)] = m.group(2).strip("'\"")


def load_config(path: str | None) -> dict:
    candidates = [path] if path else ["bridge.config.json",
                                      os.path.expanduser("~/.config/twenty-apollo-bridge/bridge.config.json")]
    for c in candidates:
        if c and os.path.isfile(c):
            with open(c, encoding="utf-8") as fh:
                cfg = json.load(fh)
            cfg["_path"] = c
            return cfg
    raise BridgeError("no config found: copy bridge.config.example.json to bridge.config.json (or pass --config)")


def secret(cfg: dict, section: str) -> str:
    name = cfg.get(section, {}).get("apiKeyEnv") or {"apollo": "APOLLO_API_KEY", "twenty": "TWENTY_API_KEY"}[section]
    val = os.environ.get(name, "").strip()
    if not val:
        raise BridgeError(f"environment variable {name} is not set ({section} API key)")
    return val


# ---------------------------------------------------------------- normalization
def norm_domain(value: str | None) -> str:
    if not value:
        return ""
    v = value.strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)
    v = v.split("/")[0].split("?")[0].split("#")[0].split(":")[0].lstrip("@").rstrip(".")
    return v[4:] if v.startswith("www.") else v


def norm_linkedin(value: str | None) -> str:
    if not value:
        return ""
    v = re.sub(r"^[a-z]+://", "", value.strip().lower())
    v = v.split("?")[0].split("#")[0].rstrip("/")
    v = re.sub(r"^([a-z]{2,3}\.)?(www\.)?linkedin\.com", "linkedin.com", v)
    return v


def norm_email(value: str | None) -> str:
    return (value or "").strip().lower()


def norm_name(value: str | None) -> str:
    v = unicodedata.normalize("NFKD", value or "")
    v = "".join(ch for ch in v if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", v).strip().casefold()


def dig(obj, *path, default=None):
    for p in path:
        if isinstance(obj, dict):
            obj = obj.get(p)
        else:
            return default
    return default if obj is None else obj


# ---------------------------------------------------------------- HTTP
def http(method: str, url: str, headers: dict, body=None, query=None, dry_run: bool = False, label: str = ""):
    if query:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(query, doseq=True)
    if dry_run:
        shown = json.dumps(body, ensure_ascii=False)[:500] if body is not None else ""
        print(f"DRY-RUN {method} {url} {shown}")
        return None
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8") or "null")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 2:
                wait = int(exc.headers.get("Retry-After") or 30)
                print(f"429 rate limited on {label or url}; waiting {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            detail = exc.read().decode("utf-8", "replace")[:400]
            raise BridgeError(f"{method} {label or url} -> HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise BridgeError(f"{method} {label or url} -> network error: {exc.reason}") from exc
    raise BridgeError(f"{method} {label or url} -> gave up after retries")


def apollo_headers(cfg: dict) -> dict:
    return {"x-api-key": secret(cfg, "apollo"), "Content-Type": "application/json",
            "Cache-Control": "no-cache", "Accept": "application/json"}


def twenty_headers(cfg: dict) -> dict:
    return {"Authorization": f"Bearer {secret(cfg, 'twenty')}", "Content-Type": "application/json",
            "Accept": "application/json"}


def twenty_rest(cfg: dict) -> str:
    base = dig(cfg, "twenty", "baseUrl", default="").rstrip("/")
    if not base:
        raise BridgeError("twenty.baseUrl missing in config")
    return base + "/rest"


def records_in(payload) -> list:
    """Twenty REST list responses wrap records; find the first list of dicts."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("data", "records", "edges"):
            if key in payload:
                found = records_in(payload[key])
                if found:
                    return [e.get("node", e) if isinstance(e, dict) else e for e in found]
        for v in payload.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
    return []


def first_id(payload) -> str | None:
    if isinstance(payload, dict):
        if isinstance(payload.get("id"), str):
            return payload["id"]
        for v in payload.values():
            got = first_id(v)
            if got:
                return got
    return None


# ---------------------------------------------------------------- market
def market_verdict(person: dict, cfg: dict) -> tuple[str, str]:
    """Return ('in'|'out'|'unknown', reason)."""
    m = cfg.get("market") or {}
    countries = {c.casefold() for c in m.get("countries", [])}
    if not countries:
        return "in", "no market configured"
    pc = (person.get("country") or "").casefold()
    oc = (dig(person, "organization", "country", default="") or "").casefold()
    mode = m.get("matchOn", "either")
    known = [c for c in (pc, oc) if c]
    if not known:
        return "unknown", "no person or company country in the data"
    p_in, o_in = pc in countries, oc in countries
    ok = {"person": p_in, "organization": o_in, "both": p_in and o_in}.get(mode, p_in or o_in)
    if ok and m.get("cities"):
        allowed = set()
        for city in m["cities"]:
            allowed.add(city.casefold())
            allowed.update(a.casefold() for a in (m.get("cityAliases") or {}).get(city, []))
        cities = {(person.get("city") or "").casefold(), (dig(person, "organization", "city", default="") or "").casefold()}
        ok = bool(cities & allowed)
        if not ok:
            return "out", f"city not in {sorted(m['cities'])}"
    if ok:
        return "in", "in market"
    return "out", f"country person={pc or '-'} company={oc or '-'} not in {sorted(countries)}"


# ---------------------------------------------------------------- mapping
def segment_for(org: dict, cfg: dict) -> str | None:
    segs = dig(cfg, "mapping", "segments", default={}) or {}
    text = " ".join(str(org.get(k) or "") for k in ("name", "industry", "primary_domain", "keywords")).casefold()
    for seg, words in segs.items():
        if any(re.search(r"\b" + re.escape(w.casefold()) + r"\b", text) for w in words):
            return seg
    return None


def company_payload(org: dict, cfg: dict) -> dict:
    p: dict = {"name": org.get("name") or norm_domain(org.get("primary_domain") or org.get("website_url"))}
    dom = norm_domain(org.get("primary_domain") or org.get("domain") or org.get("website_url"))
    if dom:
        p["domainName"] = {"primaryLinkUrl": f"https://{dom}"}
    if org.get("linkedin_url"):
        p["linkedinLink"] = {"primaryLinkUrl": org["linkedin_url"]}
    addr = {k: v for k, v in {
        "addressStreet1": org.get("street_address"), "addressCity": org.get("city"),
        "addressState": org.get("state"), "addressPostcode": org.get("postal_code"),
        "addressCountry": org.get("country")}.items() if v}
    if addr:
        p["address"] = addr
    if isinstance(org.get("estimated_num_employees"), int):
        p["employees"] = org["estimated_num_employees"]
    if isinstance(org.get("annual_revenue"), (int, float)) and org["annual_revenue"] > 0:
        p["annualRevenue"] = {"amountMicros": int(round(org["annual_revenue"] * 1_000_000)),
                              "currencyCode": dig(cfg, "mapping", "revenueCurrency", default="USD")}
    seg_field = dig(cfg, "mapping", "segmentField")
    seg = segment_for(org, cfg) if seg_field else None
    if seg_field and seg:
        p[seg_field] = seg
    p.update(dig(cfg, "mapping", "companyDefaults", default={}) or {})
    return p


def person_payload(person: dict, cfg: dict) -> dict:
    p: dict = {"name": {"firstName": person.get("first_name") or "", "lastName": person.get("last_name") or ""}}
    email = norm_email(person.get("email"))
    if email:
        p["emails"] = {"primaryEmail": email}
    if person.get("title"):
        p["jobTitle"] = person["title"]
    if person.get("linkedin_url"):
        p["linkedinLink"] = {"primaryLinkUrl": person["linkedin_url"]}
    if person.get("city"):
        p["city"] = person["city"]
    if dig(cfg, "mapping", "mapPhones"):
        nums = [n.get("sanitized_number") for n in person.get("phone_numbers") or [] if n.get("sanitized_number")]
        if nums:
            p["phones"] = {"primaryPhoneNumber": nums[0]}
    p.update(dig(cfg, "mapping", "personDefaults", default={}) or {})
    return p


def is_empty(v) -> bool:
    if v in (None, "", [], {}):
        return True
    if isinstance(v, dict):
        return all(is_empty(x) for x in v.values())
    return False


def fill_empty_only(new: dict, existing: dict) -> dict:
    """Keep only fields that are empty in the CRM record. Never overwrite, never write empties."""
    out: dict = {}
    for k, v in new.items():
        if is_empty(v):
            continue
        cur = existing.get(k)
        if isinstance(v, dict) and isinstance(cur, dict):
            sub = fill_empty_only(v, cur)
            if sub:
                out[k] = {**cur, **sub}
        elif is_empty(cur):
            out[k] = v
    return out


# ---------------------------------------------------------------- input readers
def apollo_people(payload) -> list[dict]:
    if isinstance(payload, list):
        return [p for p in payload if isinstance(p, dict)]
    if isinstance(payload, dict):
        if isinstance(payload.get("person"), dict):
            return [payload["person"]]
        for key in ("matches", "people", "contacts"):
            if isinstance(payload.get(key), list):
                return [p for p in payload[key] if isinstance(p, dict)]
    return []


# ---------------------------------------------------------------- commands
def cmd_check_config(cfg: dict, args) -> int:
    problems = []
    if not dig(cfg, "twenty", "baseUrl"):
        problems.append("twenty.baseUrl is missing")
    if not dig(cfg, "market", "countries"):
        problems.append("market.countries is empty: every run would be global. Set at least one country.")
    if dig(cfg, "market", "matchOn", default="either") not in ("either", "person", "organization", "both"):
        problems.append("market.matchOn must be either | person | organization | both")
    for section in ("apollo", "twenty"):
        name = dig(cfg, section, "apiKeyEnv", default=section.upper() + "_API_KEY")
        print(f"{section} key variable {name}: {'set' if os.environ.get(name) else 'NOT SET'}")
    print(f"config: {cfg['_path']}")
    print(f"market: {dig(cfg, 'market', 'name', default='-')} {dig(cfg, 'market', 'countries', default=[])} "
          f"match on {dig(cfg, 'market', 'matchOn', default='either')}")
    print(f"credit cap per run: {dig(cfg, 'apollo', 'maxCreditsPerRun', default='not set')}")
    for p in problems:
        print("PROBLEM: " + p)
    return 1 if problems else 0


def cmd_estimate(cfg: dict, args) -> int:
    people = args.people * (CREDITS["person_enrich"] + (CREDITS["mobile_phone"] if args.mobile else 0))
    companies = args.companies * CREDITS["company_enrich"]
    pages = args.company_search_pages * CREDITS["company_search_page"]
    total = people + companies + pages
    print(f"people enrichment   : {args.people} x {1 + (8 if args.mobile else 0)} = {people}")
    print(f"company enrichment  : {args.companies} x 1 = {companies}")
    print(f"company search pages: {args.company_search_pages} x 1 = {pages}")
    print(f"people search       : 0 (free, returns no emails)")
    print(f"WORST CASE TOTAL    : {total} credits (charged only when data is returned)")
    cap = dig(cfg, "apollo", "maxCreditsPerRun")
    if cap is not None and total > cap:
        print(f"over the config cap of {cap}: ask the user before running")
        return 1
    return 0


def cmd_apollo_search(cfg: dict, args) -> int:
    m = cfg.get("market") or {}
    q: dict = {"page": args.page, "per_page": args.per_page}
    if args.titles:
        q["person_titles[]"] = args.titles
    if args.seniorities:
        q["person_seniorities[]"] = args.seniorities
    if args.keywords:
        q["q_keywords"] = args.keywords
    if args.domains:
        q["q_organization_domains_list[]"] = [norm_domain(d) for d in args.domains]
    if args.employees:
        q["organization_num_employees_ranges[]"] = args.employees
    locs = args.location or (m.get("cities") or m.get("countries") or [])
    if locs and not args.global_search:
        # Apollo ANDs these two filters. "either" cannot be expressed in one search, so it filters on
        # company HQ and the post-enrich check (market_verdict) handles the rest.
        match_on = dig(cfg, "market", "matchOn", default="either")
        if match_on in ("person", "both"):
            q["person_locations[]"] = locs
        if match_on in ("organization", "either", "both"):
            q["organization_locations[]"] = locs
    if not locs and not args.global_search:
        raise BridgeError("no market locations: set market.countries in the config, or pass --global-search explicitly")
    res = http("POST", f"{APOLLO_BASE}/mixed_people/api_search", apollo_headers(cfg) if not args.dry_run else {},
               query=q, dry_run=args.dry_run, label="apollo people search")
    if res is None:
        return 0
    people = res.get("people") or []
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)
    print(f"{len(people)} people (page {args.page}); total reported: {dig(res, 'pagination', 'total_entries', default='?')}")
    print(f"saved to {args.out}. Search returns no emails; enrich only the rows the user picks.")
    return 0


def cmd_apollo_enrich(cfg: dict, args) -> int:
    with open(args.inp, encoding="utf-8") as fh:
        rows = apollo_people(json.load(fh))
    # Filter before enrich: never spend credits on rows already known to be out of market.
    out_ids = set()
    if not args.include_out_of_market:
        out_ids = {r.get("id") for r in rows if market_verdict(r, cfg)[0] == "out"}
        if out_ids:
            print(f"skipping {len(out_ids)} out-of-market row(s) before enrichment")
    ids = [x for x in (args.ids or [r["id"] for r in rows if r.get("id")]) if x not in out_ids]
    if args.first:
        ids = ids[: args.first]
    ids = list(dict.fromkeys(ids))
    worst = len(ids) * CREDITS["person_enrich"]
    cap = min(args.max_credits, dig(cfg, "apollo", "maxCreditsPerRun", default=args.max_credits))
    print(f"{len(ids)} people to enrich -> worst case {worst} credits (cap {cap})")
    if worst > cap:
        raise BridgeError(f"refusing: {worst} credits would exceed the cap of {cap}. Narrow the list or raise --max-credits with the user's OK.")
    query = {"reveal_personal_emails": "true"} if dig(cfg, "apollo", "revealPersonalEmails") else None
    matches: list = []
    headers = apollo_headers(cfg) if not args.dry_run else {}
    for i in range(0, len(ids), 10):
        batch = [{"id": x} for x in ids[i:i + 10]]
        res = http("POST", f"{APOLLO_BASE}/people/bulk_match", headers, body={"details": batch}, query=query,
                   dry_run=args.dry_run, label=f"apollo bulk_match {i // 10 + 1}")
        if res:
            matches.extend(m for m in res.get("matches") or [] if m)
    if args.dry_run:
        return 0
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump({"matches": matches, "requested": len(ids)}, fh, indent=2, ensure_ascii=False)
    print(f"{len(matches)} matched of {len(ids)}; saved to {args.out}. Check credits used on the Apollo usage page.")
    return 0


def cmd_crm_snapshot(cfg: dict, args) -> int:
    base = twenty_rest(cfg)
    headers = twenty_headers(cfg) if not args.dry_run else {}
    snap: dict = {"takenAt": dt.datetime.now(dt.timezone.utc).isoformat(), "companies": [], "people": []}
    for obj in ("companies", "people"):
        cursor = None
        for _ in range(500):
            q = {"limit": 200, "depth": 0}
            if cursor:
                q["starting_after"] = cursor
            res = http("GET", f"{base}/{obj}", headers, query=q, dry_run=args.dry_run, label=f"twenty {obj}")
            if res is None:
                break
            snap[obj].extend(records_in(res))
            info = res.get("pageInfo") or dig(res, "data", "pageInfo") or {}
            if not info.get("hasNextPage"):
                break
            cursor = info.get("endCursor")
            time.sleep(TWENTY_WRITE_PAUSE)
    if args.dry_run:
        return 0
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(snap, fh, ensure_ascii=False)
    print(f"snapshot: {len(snap['companies'])} companies, {len(snap['people'])} people -> {args.out}")
    return 0


def build_indexes(snap: dict) -> dict:
    idx: dict = {"domain": {}, "co_linkedin": {}, "co_name": {}, "email": {}, "p_linkedin": {}, "name_domain": {},
                 "company_domain_by_id": {}, "person": {}, "company": {}}
    for c in snap.get("companies", []):
        cid = c.get("id")
        idx["company"][cid] = c
        d = norm_domain(dig(c, "domainName", "primaryLinkUrl"))
        if d:
            idx["domain"].setdefault(d, cid)
            idx["company_domain_by_id"][cid] = d
        li = norm_linkedin(dig(c, "linkedinLink", "primaryLinkUrl"))
        if li:
            idx["co_linkedin"].setdefault(li, cid)
        if c.get("name"):
            idx["co_name"].setdefault(norm_name(c["name"]), cid)
    for p in snap.get("people", []):
        pid = p.get("id")
        idx["person"][pid] = p
        emails = [dig(p, "emails", "primaryEmail")] + list(dig(p, "emails", "additionalEmails", default=[]) or [])
        for e in emails:
            if norm_email(e):
                idx["email"].setdefault(norm_email(e), pid)
        li = norm_linkedin(dig(p, "linkedinLink", "primaryLinkUrl"))
        if li:
            idx["p_linkedin"].setdefault(li, pid)
        full = norm_name(f"{dig(p, 'name', 'firstName', default='')} {dig(p, 'name', 'lastName', default='')}")
        dom = idx["company_domain_by_id"].get(p.get("companyId"))
        if full and dom:
            idx["name_domain"].setdefault((full, dom), pid)
    return idx


def cmd_plan(cfg: dict, args) -> int:
    with open(args.inp, encoding="utf-8") as fh:
        people = apollo_people(json.load(fh))
    snap = {}
    if args.crm:
        with open(args.crm, encoding="utf-8") as fh:
            snap = json.load(fh)
    idx = build_indexes(snap)
    on_match = dig(cfg, "dedupe", "onMatch", default="fill-empty")
    companies: dict[str, dict] = {}
    rows: list[dict] = []
    seen: set = set()

    for person in people:
        name = f"{person.get('first_name') or ''} {person.get('last_name') or ''}".strip() or person.get("name") or "?"
        org = person.get("organization") or {}
        email, li = norm_email(person.get("email")), norm_linkedin(person.get("linkedin_url"))
        dom = norm_domain(org.get("primary_domain") or org.get("website_url") or person.get("organization_domain"))
        row = {"name": name, "email": email or None, "company": org.get("name"), "companyKey": dom or None,
               "apolloId": person.get("id")}
        keys = {k for k in (person.get("id") and f"id:{person['id']}", email and f"email:{email}", li and f"li:{li}") if k}
        if keys & seen:
            rows.append({**row, "action": "skip", "reason": "duplicate in this input"})
            continue
        seen |= keys

        verdict, why = market_verdict(person, cfg)
        if verdict == "out" and not args.include_out_of_market:
            rows.append({**row, "action": "drop", "reason": f"out of market: {why}"})
            continue
        if verdict == "unknown" and dig(cfg, "market", "unknownCountry", default="hold") == "hold":
            rows.append({**row, "action": "hold", "reason": why})
            continue
        if not email and not li:
            rows.append({**row, "action": "hold", "reason": "no email or LinkedIn: no stable identity, enrich first"})
            continue

        # company
        if dom:
            if dom not in companies:
                cid = idx["domain"].get(dom) or idx["co_linkedin"].get(norm_linkedin(org.get("linkedin_url")))
                if cid:
                    companies[dom] = {"key": dom, "action": "existing", "id": cid, "name": org.get("name")}
                else:
                    by_name = idx["co_name"].get(norm_name(org.get("name")))
                    if by_name and dig(cfg, "dedupe", "neverMatchCompaniesByNameOnly", default=True):
                        companies[dom] = {"key": dom, "action": "hold", "id": None, "name": org.get("name"),
                                          "reason": f"a CRM company with the same name but another domain exists ({by_name}); review"}
                    else:
                        companies[dom] = {"key": dom, "action": "create", "id": None, "name": org.get("name"),
                                          "payload": company_payload(org, cfg)}
        else:
            row["warning"] = "no employer domain: person will not be linked to a company"
        if dom and companies[dom]["action"] == "hold":
            rows.append({**row, "action": "hold", "reason": "employer company is on hold for review"})
            continue

        # person
        new = person_payload(person, cfg)
        pid = (email and idx["email"].get(email)) or (li and idx["p_linkedin"].get(li)) \
            or idx["name_domain"].get((norm_name(name), dom))
        if pid:
            if on_match == "skip":
                rows.append({**row, "action": "skip", "id": pid, "reason": "already in CRM (onMatch=skip)"})
                continue
            existing = idx["person"].get(pid, {})
            patch = fill_empty_only(new, existing)
            if dom and not existing.get("companyId"):
                patch["companyKey"] = dom
            if not patch:
                rows.append({**row, "action": "skip", "id": pid, "reason": "already in CRM, nothing new to fill"})
            else:
                rows.append({**row, "action": "update", "id": pid, "payload": patch,
                             "reason": "matched by " + ("email" if email and idx["email"].get(email) else "LinkedIn or name+domain")})
            continue
        if dom:
            new["companyKey"] = dom
        rows.append({**row, "action": "create", "payload": new, "reason": "new"})

    plan = {"generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(), "crmSnapshot": args.crm or None,
            "market": cfg.get("market"), "companies": list(companies.values()), "people": rows}
    summary: dict = {}
    for r in rows:
        summary[f"people_{r['action']}"] = summary.get(f"people_{r['action']}", 0) + 1
    for c in companies.values():
        summary[f"companies_{c['action']}"] = summary.get(f"companies_{c['action']}", 0) + 1
    plan["summary"] = summary
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2, ensure_ascii=False)
    preview(plan)
    print(f"\nplan saved to {args.out}. Nothing was written. Show this preview to the user before `apply --yes`.")
    if not args.crm:
        print("note: no --crm snapshot given, so CRM duplicates were not checked offline (apply re-checks live).")
    return 0


def preview(plan: dict) -> None:
    print("COMPANIES")
    for c in plan["companies"]:
        extra = c.get("id") or c.get("reason") or ""
        print(f"  {c['action']:<9} {c['key']:<32} {c.get('name') or '':<28} {extra}")
    print("PEOPLE")
    for r in plan["people"]:
        print(f"  {r['action']:<7} {r['name'][:26]:<26} {(r.get('email') or '-')[:34]:<34} {(r.get('companyKey') or '-')[:24]:<24} {r.get('reason', '')}"
              + (f"  [{r['warning']}]" if r.get("warning") else ""))
    print("SUMMARY " + ", ".join(f"{k}={v}" for k, v in sorted(plan["summary"].items())))


def live_company(base: str, headers: dict, dom: str) -> str | None:
    res = http("GET", f"{base}/companies", headers, query={"filter": f'domainName.primaryLinkUrl[ilike]:"%{dom}%"', "limit": 20},
               label="twenty company lookup")
    for c in records_in(res):
        if norm_domain(dig(c, "domainName", "primaryLinkUrl")) == dom:
            return c.get("id")
    return None


def live_person(base: str, headers: dict, email: str | None) -> str | None:
    if not email:
        return None
    res = http("GET", f"{base}/people", headers, query={"filter": f'emails.primaryEmail[eq]:"{email}"', "limit": 5},
               label="twenty person lookup")
    recs = records_in(res)
    return recs[0].get("id") if recs else None


def cmd_apply(cfg: dict, args) -> int:
    with open(args.plan, encoding="utf-8") as fh:
        plan = json.load(fh)
    preview(plan)
    if not args.yes:
        print("\nPREVIEW ONLY. Re-run with --yes after the user approves this exact plan.")
        return 0
    base, headers = twenty_rest(cfg), twenty_headers(cfg)
    company_ids: dict[str, str] = {}
    log: list[dict] = []
    for c in plan["companies"]:
        if c["action"] == "existing":
            company_ids[c["key"]] = c["id"]
            continue
        if c["action"] != "create":
            continue
        found = live_company(base, headers, c["key"])
        if found:
            company_ids[c["key"]] = found
            log.append({"company": c["key"], "result": "existed at apply time", "id": found})
            continue
        res = http("POST", f"{base}/companies", headers, body=c["payload"], label=f"create company {c['key']}")
        cid = first_id(res)
        company_ids[c["key"]] = cid
        log.append({"company": c["key"], "result": "created", "id": cid})
        time.sleep(TWENTY_WRITE_PAUSE)
    for r in plan["people"]:
        if r["action"] not in ("create", "update"):
            continue
        payload = dict(r.get("payload") or {})
        key = payload.pop("companyKey", None)
        if key and company_ids.get(key):
            payload["companyId"] = company_ids[key]
        try:
            if r["action"] == "create":
                found = live_person(base, headers, r.get("email"))
                if found:
                    log.append({"person": r["name"], "result": "existed at apply time, skipped", "id": found})
                    continue
                res = http("POST", f"{base}/people", headers, body=payload, label=f"create person {r['name']}")
                log.append({"person": r["name"], "result": "created", "id": first_id(res)})
            else:
                http("PATCH", f"{base}/people/{r['id']}", headers, body=payload, label=f"update person {r['name']}")
                log.append({"person": r["name"], "result": "updated", "id": r["id"]})
        except BridgeError as exc:
            log.append({"person": r["name"], "result": "ERROR", "error": str(exc)})
        time.sleep(TWENTY_WRITE_PAUSE)
    out = args.plan.rsplit(".", 1)[0] + ".applied.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"appliedAt": dt.datetime.now(dt.timezone.utc).isoformat(), "log": log}, fh, indent=2, ensure_ascii=False)
    errors = sum(1 for x in log if x.get("result") == "ERROR")
    print(f"done: {len(log)} operations, {errors} errors. Log: {out}")
    return 1 if errors else 0


# ---------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bridge.py", description="Apollo.io to Twenty CRM, REST fallback with a dry-run preview before any write.",
                                epilog="Typical: apollo-search -> (user picks) -> apollo-enrich -> crm-snapshot -> plan -> (user approves) -> apply --yes")
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--config", help="path to bridge.config.json")
    p.add_argument("--env-file", default=".env", help="optional KEY=VALUE file with the API keys (default .env)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check-config", help="validate config, show which key variables are set")

    e = sub.add_parser("estimate", help="worst-case Apollo credits")
    e.add_argument("--people", type=int, default=0)
    e.add_argument("--companies", type=int, default=0)
    e.add_argument("--company-search-pages", type=int, default=0)
    e.add_argument("--mobile", action="store_true", help="include mobile phone reveal (8 extra credits each)")

    s = sub.add_parser("apollo-search", help="free people search, market filters injected")
    s.add_argument("--titles", nargs="*")
    s.add_argument("--seniorities", nargs="*", help="e.g. owner founder c_suite vp director manager")
    s.add_argument("--keywords")
    s.add_argument("--domains", nargs="*")
    s.add_argument("--employees", nargs="*", help='ranges like "11,50" "51,200"')
    s.add_argument("--location", nargs="*", help="override the market locations for this search")
    s.add_argument("--global-search", action="store_true", help="explicitly search without any location filter")
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--per-page", type=int, default=25)
    s.add_argument("--out", default="apollo-search.json")
    s.add_argument("--dry-run", action="store_true")

    n = sub.add_parser("apollo-enrich", help="bulk people enrichment (credits), 10 per request")
    n.add_argument("--in", dest="inp", required=True, help="search JSON (or any JSON with people/matches)")
    n.add_argument("--ids", nargs="*", help="only these Apollo person IDs")
    n.add_argument("--first", type=int, help="only the first N rows")
    n.add_argument("--max-credits", type=int, required=True, help="hard cap agreed with the user")
    n.add_argument("--include-out-of-market", action="store_true", help="only when the user explicitly expands the market")
    n.add_argument("--out", default="apollo-enriched.json")
    n.add_argument("--dry-run", action="store_true")

    c = sub.add_parser("crm-snapshot", help="read-only export of Twenty people and companies")
    c.add_argument("--out", default="crm-snapshot.json")
    c.add_argument("--dry-run", action="store_true")

    pl = sub.add_parser("plan", help="offline: build plan.json and print the preview")
    pl.add_argument("--in", dest="inp", required=True, help="Apollo enrichment JSON")
    pl.add_argument("--crm", help="crm-snapshot.json for offline dedupe")
    pl.add_argument("--out", default="plan.json")
    pl.add_argument("--include-out-of-market", action="store_true", help="only when the user explicitly expands the market")

    a = sub.add_parser("apply", help="write the plan to Twenty (preview unless --yes)")
    a.add_argument("--plan", required=True)
    a.add_argument("--yes", action="store_true", help="the user approved this exact preview")
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    try:
        load_dotenv(args.env_file)
        cfg = load_config(args.config)
        return {
            "check-config": cmd_check_config, "estimate": cmd_estimate, "apollo-search": cmd_apollo_search,
            "apollo-enrich": cmd_apollo_enrich, "crm-snapshot": cmd_crm_snapshot, "plan": cmd_plan, "apply": cmd_apply,
        }[args.cmd](cfg, args)
    except (BridgeError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
