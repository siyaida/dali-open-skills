// Offline test of a built hub gate, before anything is deployed.
//
//   node tools/test_gate.mjs [path/to/_deploy]
//
// Runs the edge function from _deploy/netlify/ in Node (18+) against about twenty requests: anonymous,
// view level, download level, wrong codes, forged cookies, open redirects, media opened on its own.
// It reads HUB_VIEW_CODE and HUB_DOWNLOAD_CODE from the environment or 09-hub/.env (the values build.py
// hashed) and never prints them. It also checks that no published file holds a code or the gate config.
// Exit 0 when every check passes, 1 otherwise.

import { cpSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const deploy = resolve(process.argv[2] || join(here, "..", "_deploy"));
if (process.argv.includes("--help") || process.argv.includes("-h")) {
  console.log("usage: node tools/test_gate.mjs [path/to/_deploy]   (reads HUB_VIEW_CODE, HUB_DOWNLOAD_CODE)");
  process.exit(0);
}
const gateFile = join(deploy, "netlify", "edge-functions", "gate.js");
const cfgFile = join(deploy, "netlify", "gate-config.js");
if (!existsSync(gateFile) || !existsSync(cfgFile)) {
  console.error(`error: no built gate in ${deploy} (run python build.py first)`);
  process.exit(2);
}

// Codes: environment first, then 09-hub/.env.
const envFile = join(deploy, "..", ".env");
const dotenv = {};
if (existsSync(envFile)) {
  for (const line of readFileSync(envFile, "utf8").split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z_]+)\s*=\s*(.*)\s*$/);
    if (m) dotenv[m[1]] = m[2].replace(/^["']|["']$/g, "");
  }
}
const VIEW = (process.env.HUB_VIEW_CODE || dotenv.HUB_VIEW_CODE || "").trim();
const DL = (process.env.HUB_DOWNLOAD_CODE || dotenv.HUB_DOWNLOAD_CODE || "").trim();
if (!VIEW) {
  console.error("error: set HUB_VIEW_CODE (the same value build.py used)");
  process.exit(2);
}

// Load the gate as ES modules from a scratch copy, so Node needs no package.json.
const tmp = mkdtempSync(join(tmpdir(), "hub-gate-"));
writeFileSync(join(tmp, "gate.mjs"), readFileSync(gateFile, "utf8").replace('"../gate-config.js"', '"./gate-config.mjs"'));
cpSync(cfgFile, join(tmp, "gate-config.mjs"));
const gate = (await import(pathToFileURL(join(tmp, "gate.mjs")).href)).default;

const BASE = "https://hub.example";
let passed = 0, failed = 0;
const ok = (name, cond, detail = "") => {
  if (cond) passed++; else failed++;
  console.log(`${cond ? "PASS" : "FAIL"}  ${name}${cond || !detail ? "" : "  (" + detail + ")"}`);
};
const page = { accept: "text/html,application/xhtml+xml" };
async function req(path, { method = "GET", headers = {}, form = null, cookie = "" } = {}) {
  const h = new Headers(headers);
  if (cookie) h.set("cookie", cookie);
  const init = { method, headers: h };
  if (form) init.body = new URLSearchParams(form);
  return gate(new Request(BASE + path, init), {});
}
const status = (r) => (r === undefined ? "pass-through" : r.status);
const where = (r) => (r && r.headers.get("location")) || "";
const cookiesOf = (r) => (r ? r.headers.getSetCookie() : []).map((c) => c.split(";")[0]).join("; ");

// ── anonymous ──
let r = await req("/", { headers: page });
ok("anonymous page is sent to the sign-in page", status(r) === 303 && where(r).startsWith("/_gate/?next="), `${status(r)} ${where(r)}`);
r = await req("/media/film/x-brand-film-en.mp4");
ok("anonymous file request is refused", status(r) === 401, String(status(r)));
r = await req("/_gate/");
ok("sign-in page is public", status(r) === "pass-through", String(status(r)));
r = await req("/_gate/assets/hub.css");
ok("sign-in assets are public", status(r) === "pass-through", String(status(r)));
r = await req("/downloads/", { headers: page });
ok("anonymous downloads page goes to sign-in", status(r) === 303 && where(r).startsWith("/_gate/"), `${status(r)} ${where(r)}`);
r = await req("/", { headers: page, cookie: "hub_pass=forged; hub_dl=forged" });
ok("forged cookies are ignored", status(r) === 303, String(status(r)));

// ── sign in ──
r = await req("/_gate/login", { method: "POST", form: { code: "not-the-code", next: "/" } });
ok("wrong code is refused (after a delay)", status(r) === 303 && where(r).startsWith("/_gate/?e=1"), where(r));
r = await req("/_gate/login", { method: "POST", form: { code: VIEW.toUpperCase(), next: "//evil.example/x" } });
const viewCookie = cookiesOf(r);
ok("view code works in any letter case", status(r) === 303 && viewCookie.includes("hub_pass="), String(status(r)));
ok("an off-site next= falls back to /", where(r) === "/", where(r));
ok("view sign-in gives no download cookie", !viewCookie.includes("hub_dl="));

// ── view level ──
r = await req("/", { headers: page, cookie: viewCookie });
ok("view level opens the hub", status(r) === "pass-through", String(status(r)));
r = await req("/downloads/", { headers: page, cookie: viewCookie });
ok("view level is sent to the download-code page", status(r) === 303 && where(r).startsWith("/_gate/downloads/"), where(r));
r = await req("/downloads/files/profile/x.pdf", { cookie: viewCookie });
ok("view level cannot fetch a hand-over file", status(r) === 403, String(status(r)));
r = await req("/website/stray.pdf", { cookie: viewCookie });
ok("a PDF outside /downloads/ is refused", status(r) === 403, String(status(r)));
r = await req("/media/ai/view/a.webp", { cookie: viewCookie, headers: { "sec-fetch-dest": "image" } });
ok("a picture loads inside a page", status(r) === "pass-through", String(status(r)));
r = await req("/media/ai/view/a.webp", { cookie: viewCookie, headers: { "sec-fetch-dest": "document", ...page } });
ok("a picture opened on its own goes back to the hub", status(r) === 303 && where(r) === "/", `${status(r)} ${where(r)}`);
r = await req("/media/film/a.mp4", { cookie: viewCookie, headers: { "sec-fetch-dest": "empty" } });
ok("a script cannot fetch a video", status(r) === 403, String(status(r)));
r = await req("/_gate/unlock", { method: "POST", form: { code: VIEW, next: "/downloads/" }, cookie: viewCookie });
ok("the view code does not unlock downloads", status(r) === 303 && where(r).includes("e=1"), where(r));

// ── download level ──
if (DL) {
  r = await req("/_gate/unlock", { method: "POST", form: { code: DL, next: "/downloads/" }, cookie: viewCookie });
  const both = cookiesOf(r);
  ok("download code unlocks downloads", status(r) === 303 && where(r) === "/downloads/" && both.includes("hub_dl="), where(r));
  r = await req("/downloads/files/profile/x.pdf", { cookie: both });
  ok("download level fetches a hand-over file", status(r) === "pass-through", String(status(r)));
  r = await req("/_gate/login", { method: "POST", form: { code: DL, next: "/" } });
  ok("the download code also signs in", status(r) === 303 && cookiesOf(r).includes("hub_dl="), String(status(r)));
} else {
  r = await req("/_gate/unlock", { method: "POST", form: { code: "anything-at-all", next: "/downloads/" }, cookie: viewCookie });
  ok("without a download code, downloads stay locked", status(r) === 303 && where(r).includes("e=1"), where(r));
  console.log("note  HUB_DOWNLOAD_CODE not set: download-level checks skipped");
}

r = await req("/_gate/logout");
ok("sign-out clears both cookies", status(r) === 303 && r.headers.getSetCookie().every((c) => c.includes("Max-Age=0")), String(status(r)));

// ── what is published ──
const pub = join(deploy, "public");
const lower = [VIEW, DL].filter(Boolean).map((c) => c.toLowerCase());
let leaks = [];
(function walk(dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) { walk(p); continue; }
    if (name === "gate-config.js" || name === ".env" || name === ".gate-salt") leaks.push(p);
    if (/\.(html|css|js|json|md|txt|vtt|svg)$/i.test(name)) {
      const t = readFileSync(p, "utf8").toLowerCase();
      if (lower.some((c) => t.includes(c))) leaks.push(p);
    }
  }
})(pub);
ok("no code, salt or gate config in public/", leaks.length === 0, leaks.slice(0, 3).join(", "));
const cfgText = readFileSync(cfgFile, "utf8").toLowerCase();
ok("the gate config holds hashes, not the codes", !lower.some((c) => cfgText.includes(c)));

rmSync(tmp, { recursive: true, force: true });
console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
