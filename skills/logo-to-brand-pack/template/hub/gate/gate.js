// Two-level gate for the delivery hub (a Netlify Edge Function).
//
//   level 1  view code      watch, read, browse. No file can be fetched as a file.
//   level 2  download code  everything in level 1, plus /downloads/ (the files themselves).
//
// The codes are never deployed. build.py reads HUB_VIEW_CODE and HUB_DOWNLOAD_CODE from the
// environment at build time and writes ../gate-config.js with salted PBKDF2-SHA256 hashes only. That
// file sits outside the edge-functions folder (so it is not taken for a function) and outside the
// publish folder (so it is never served). Cookies are HMACs keyed by the hashes, so changing a code
// signs out everyone who used it.
//
// Netlify gives an edge function 50 ms of CPU per request. One PBKDF2 at the default 20,000
// iterations costs a few milliseconds, and it runs only on a sign-in attempt.
//
// Everything is behind level 1 except /_gate/* (the two sign-in pages and the stylesheet, scripts and
// raster logos they need). Without a view hash the site fails closed (503). Without a download hash
// the downloads stay locked for everyone.

import CFG from "../gate-config.js";

const VIEW_COOKIE = "hub_pass";
const DL_COOKIE = "hub_dl";
const MAX_AGE = 60 * 60 * 24 * 30; // 30 days
const enc = new TextEncoder();

// File types only ever served from /downloads/ (a second guard, in case a build puts one elsewhere).
const LOCKED_EXT = /\.(pdf|zip|mov|srt|blend|psd|ai|eps)$/i;
// Pictures and video outside /downloads/ are served to a page element only (<img>, <video>, <track>,
// CSS). Opened on their own (address bar, new tab) or requested by a script (fetch, XHR) they are
// refused. A browser too old to say what the request is for (no Sec-Fetch-Dest) is let through.
const MEDIA_EXT = /\.(mp4|webm|m4v|png|jpe?g|webp|avif|gif|svg)$/i;
const AS_ELEMENT = new Set(["image", "video", "audio", "track", "style"]);

const hexToBytes = (hex) => new Uint8Array(hex.match(/../g).map((h) => parseInt(h, 16)));
const toHex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
const b64url = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function hashCode(code) {
  const key = await crypto.subtle.importKey("raw", enc.encode(code), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", hash: "SHA-256", salt: hexToBytes(CFG.salt), iterations: CFG.iterations }, key, 256);
  return toHex(bits);
}

async function hmac(keyText, message) {
  const key = await crypto.subtle.importKey("raw", enc.encode(keyText), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(await crypto.subtle.sign("HMAC", key, enc.encode(message)));
}

// Cookie values, computed once per isolate.
const SIGS = (async () => ({
  view: CFG.view ? await hmac(CFG.view, "hub-view-v1") : "",
  dl: CFG.download ? await hmac(CFG.download, "hub-dl-v1") : "",
}))();

function sameString(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function readCookie(request, name) {
  const raw = request.headers.get("cookie") || "";
  for (const part of raw.split(";")) {
    const i = part.indexOf("=");
    if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return "";
}

// Only same-site paths, never back into the gate itself.
function safeNext(next, fallback = "/") {
  if (typeof next !== "string") return fallback;
  if (!next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\") || next.startsWith("/_gate")) return fallback;
  return next;
}

function redirect(location, cookies = []) {
  const headers = new Headers({ Location: location, "Cache-Control": "no-store" });
  for (const c of cookies) headers.append("Set-Cookie", c);
  return new Response(null, { status: 303, headers });
}

function refuse(status, message) {
  return new Response(message, { status, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } });
}

const cookie = (name, value, maxAge) => `${name}=${value}; Path=/; Max-Age=${maxAge}; HttpOnly; Secure; SameSite=Lax`;
const normalise = (s) => String(s || "").trim().toLowerCase();
const slow = () => new Promise((resolve) => setTimeout(resolve, 800)); // slows down guessing

async function formFields(request) {
  try {
    const form = await request.formData();
    return { given: normalise(form.get("code")), next: form.get("next") };
  } catch {
    return { given: "", next: null };
  }
}

export default async (request) => {
  const url = new URL(request.url);
  const path = url.pathname;
  if (!CFG.view || !CFG.salt) return refuse(503, "This site is not configured yet.");

  const sigs = await SIGS;
  const dlEnabled = Boolean(CFG.download);
  const canDownload = dlEnabled && sameString(readCookie(request, DL_COOKIE), sigs.dl);
  const signedIn = canDownload || sameString(readCookie(request, VIEW_COOKIE), sigs.view);
  const viewCookie = () => cookie(VIEW_COOKIE, sigs.view, MAX_AGE);
  const bothCookies = () => [viewCookie(), cookie(DL_COOKIE, sigs.dl, MAX_AGE)];

  // ── sign in (either code works here; the download code opens both levels) ──
  if (path === "/_gate/login") {
    if (request.method !== "POST") return redirect("/_gate/");
    const { given, next } = await formFields(request);
    const to = safeNext(next);
    if (given) {
      const h = await hashCode(given);
      if (sameString(h, CFG.view)) return redirect(to, [viewCookie()]);
      if (dlEnabled && sameString(h, CFG.download)) return redirect(to, bothCookies());
    }
    await slow();
    return redirect("/_gate/?e=1&next=" + encodeURIComponent(to));
  }

  // ── unlock the downloads (the download code only) ──
  if (path === "/_gate/unlock") {
    if (request.method !== "POST") return redirect("/_gate/downloads/");
    const { given, next } = await formFields(request);
    const to = safeNext(next, "/downloads/");
    if (given && dlEnabled && sameString(await hashCode(given), CFG.download)) return redirect(to, bothCookies());
    await slow();
    return redirect("/_gate/downloads/?e=1&next=" + encodeURIComponent(to));
  }

  if (path === "/_gate/logout") {
    return redirect("/_gate/", [cookie(VIEW_COOKIE, "", 0), cookie(DL_COOKIE, "", 0)]);
  }

  if (path === "/_gate" || path.startsWith("/_gate/")) {
    const page = path.replace(/index\.html$/, "").replace(/\/$/, "");
    if (page === "/_gate" && signedIn) return redirect(safeNext(url.searchParams.get("next")));
    if (page === "/_gate/downloads") {
      if (canDownload) return redirect(safeNext(url.searchParams.get("next"), "/downloads/"));
      if (!signedIn) return redirect("/_gate/?next=" + encodeURIComponent("/downloads/"));
    }
    return; // public gate assets
  }

  const wantsPage = request.method === "GET" && (request.headers.get("accept") || "").includes("text/html");

  if (!signedIn) {
    if (wantsPage) return redirect("/_gate/?next=" + encodeURIComponent(path + url.search));
    return refuse(401, "Access code required.");
  }

  // ── level 2: the files ──
  const inDownloads = path === "/downloads" || path.startsWith("/downloads/");
  if (inDownloads || LOCKED_EXT.test(path)) {
    if (canDownload && inDownloads) return; // continue to the static file
    if (wantsPage) return redirect("/_gate/downloads/?next=" + encodeURIComponent(inDownloads ? path : "/downloads/"));
    return refuse(403, CFG.refuse403 || "Download code required.");
  }

  // ── level 1: pictures and video play inside the pages only ──
  const dest = request.headers.get("sec-fetch-dest");
  if (dest && MEDIA_EXT.test(path) && !AS_ELEMENT.has(dest)) {
    if (dest === "document") return redirect("/");
    return refuse(403, "This file plays inside the portal only.");
  }

  return; // continue to the static file
};
