# Security, edge-case and RTL packs: the JavaScript-driven playbook

Most "security and edge" cases can be run by you, without the user and without typing a password,
through `javascript_tool`. Distilled from a 21-case security/edge/RTL pack on a bilingual (Arabic and
English) web app, and from budget and entitlement retests on a multi-tenant SaaS.

## Access control and privilege escalation (usually S1 when broken)

1. Confirm the current role first. Look for the user object the app keeps client-side
   (`Object.keys(localStorage)`, then e.g. `JSON.parse(localStorage.getItem('user'))?.role`) or call
   the app's "me" endpoint. Do not assume you are a non-admin; verify.
2. As the non-admin, `navigate` straight to **every** admin route you can find (menu links, the JS
   bundle's route table, `/admin`, `/settings/...`, database or export tools).
   PASS = an access-denied page or a redirect, no admin data in the page or in network responses.
   FAIL = the panel renders, even partly.
3. Guards are often inconsistent: one run found `/admin` blocked while a sibling database-admin route
   with an Export button was fully open. One guarded route proves nothing about its siblings.
4. Check the API too: replay one admin API call from the non-admin tab (`fetch` with credentials).
   A UI guard over an open API is still a FAIL.

## Brute force and rate limiting (at the API, never in the password field)

1. **Find the login endpoint and payload.** POST to likely paths (`/api/auth/login`, `/api/login`,
   `/auth/login`) with an obviously wrong password and read the bodies. `401 Invalid credentials` is
   the real one; `400 username and password required` tells you the field names; `401 Authentication
   required` means a protected route, not the login.
2. **Hammer it** with 12-15 wrong attempts against a **test account** and log status and
   `Retry-After` for each:
   ```js
   const out = [];
   for (let i = 1; i <= 15; i++) {
     const r = await fetch('/api/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json'},
       body: JSON.stringify({username: 'qa-lockout@fieldnote.example', password: 'wrong-' + i})});
     out.push(`${i}:${r.status}:${r.headers.get('retry-after') ?? '-'}`);
   }
   out.join(' ')
   ```
   PASS = `401` turns into `429` with a `Retry-After` header (one run: 429 by attempt 12,
   `Retry-After` about 7.5 minutes). FAIL = 15 straight 401s.
3. **Run this case last.** It locks the account or the IP for the retry window, which blocks every
   later case from the same browser.

## Network loss: simulate it in the page, never toggle Wi-Fi

Cutting the real network also cuts your own connection to the browser.
```js
window.__origFetch = window.fetch; window.fetch = () => Promise.reject(new TypeError('Failed to fetch'));
window.__origSend = XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.send = function () { setTimeout(() => { try { this.dispatchEvent(new Event('error')) } catch (e) {} }, 10) };
try { Object.defineProperty(navigator, 'onLine', {get: () => false, configurable: true}) } catch (e) {}
window.dispatchEvent(new Event('offline')); 'offline simulated'
```
Trigger the action (send, save, submit). PASS = a clear error and no infinite spinner or crash.
Restore, then retry to prove recovery:
```js
window.fetch = window.__origFetch; XMLHttpRequest.prototype.send = window.__origSend;
Object.defineProperty(navigator, 'onLine', {get: () => true, configurable: true});
window.dispatchEvent(new Event('online')); 'online restored'
```
One toast per failed retry (toast spam) is a UX finding worth an S4.

## Session expiry and logout

- Find where auth lives (`localStorage` keys such as `token` or `authToken`; httpOnly cookies are not
  readable, which is good). Remove it, then `navigate` to a protected route. PASS = redirect to login
  and no protected data in the page or network.
- Multi-tab logout: open a second tab on the same app, log out in the first via the UI, then try a
  protected action in the second. PASS = the second tab is gated too.

## Responsive layout: `resize_window` does not change the viewport

`resize_window` resizes the OS window, but `window.innerWidth` stays the same, so it cannot prove a
breakpoint. Either ask the user to drag their window to about 375 px wide (screenshots then reflect
it), or read the layout from the page:
```js
JSON.stringify({w: innerWidth, mobile: matchMedia('(max-width: 768px)').matches,
  sidebarLeft: document.querySelector('aside, nav')?.getBoundingClientRect().left,
  overflowing: [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).length})
```
A `find` for a hamburger can miss an icon-only button; confirm visually. Check the app shell and any
marketing sections (cards clip first).

## Upload edge cases

- **Wrong type** (`.exe`, `.zip`, `.mp4`; see `make_fixtures.py`): a dropzone that says "all file types
  supported" often stores anything. Storing an executable is a real finding (S2 malware-storage risk),
  not a pass. Confirm an allow-list on the client **and** the server (replay the upload with `fetch`
  and a `FormData` if needed).
- **Oversized**: see the renderer-freeze note in browser-gotchas.md.
- **Empty states** want a fresh account; the non-admin test user is often empty, which is ideal.

## RTL and localization

- **Missing switcher.** If the app is Arabic-only or dark-only, steps like "switch to English" cannot be
  performed, but the current state can still be verified. Keys such as `i18nextLng` or a theme key in
  `localStorage` show the plumbing exists. Record "no language switcher" as its own finding and ask the
  user how to score the dependent cases.
- **Bidirectional text:** enter `عقد Contract 2026 اتفاقية` in search, chat and form fields. PASS =
  Arabic runs right-to-left and English left-to-right, inline, without reordering, both in the input and
  in the saved or echoed view.
- **Numbers, dates, currency:** check what the app's locale promises (Arabic-Indic or Western digits,
  `ر.س` after the amount, DD/MM/YYYY). A native date input still showing `mm/dd/yyyy` against the
  app's own date setting is a minor finding. Check currency on real data (an invoice), not an empty form.
- **Bilingual PDF:** switch to Arabic, export, read the newest PDF; translated sections must be Arabic.

## Usage gates (budget, quota, entitlement): check metering first

- A budget or quota gate fires only if usage is counted. Before calling a gate broken: run one real
  action, then read the usage counter (admin dashboard, tenant usage page, or the authoritative
  endpoint). If it still reads `$0` or `0` after real activity, the root cause is **metering**, and the
  gate cases are downstream of it. Say so instead of failing each gate separately.
- **Metering can be split.** One run found tenant counters correct (13 completed analyses, USD 4.01
  used) while the admin console's usage views showed zero for "all time, all companies". That is a real
  S2 finding, and a case like "usage views are consistent" is only vacuously consistent (both zero):
  score it as a finding, not a pass. Count-based limits (seats, analyses) were tracked separately and
  enforced fine even while money metering was broken.
- **Control plane vs instance.** On multi-tenant platforms an override can live in two places: billing
  or package settings (control plane) and the tenant's runtime configuration (what the running gate
  reads). The exact key and location matter. If a gate ignores your override, you are probably in the
  wrong place or using the wrong key: ask the developer rather than guessing.
- **Propagation.** A saved runtime override may need a restart or cache refresh to reach the running
  instance. If the gate does not fire, report what you observed and ask for propagation to be confirmed
  before declaring the developer's triage wrong.

## Entitlement gates (limit reached, upgrade prompt)

To hit a limit, lower the plan or add seats (each invitation may consume a seat immediately; use
`@fieldnote.example` addresses). Then:
- The over-limit action should return **403** and show the app's upgrade prompt naming the dimension
  and the counts (e.g. "6/5 users"). Verify nothing was consumed: the counter did not move and the list
  length is unchanged.
- The prompt's "upgrade" or "contact us" button should route to the upgrade page pre-scoped to that
  dimension. One flow often satisfies both "the gate blocks" and "the prompt routes correctly".
- Revert the plan change and any seats you added, then verify after a reload.
- Setup gates can hide behind each other (an upload area disabled until onboarding data exists). If a
  case needs real activity and every path is gated, mark it blocked and say why; do not fake it.

## Email-delivery cases ("email failure is not fatal")

Do not judge by the toast colour. Capture the API response: patch `window.fetch` to clone and log the
response body (an XHR hook misses `fetch` calls). If the body says the email was sent, SMTP is healthy
on the running backend, so a "break SMTP first" precondition has not taken effect (it may need a
redeploy). Mark the case **blocked** with that evidence instead of passing or failing it.
