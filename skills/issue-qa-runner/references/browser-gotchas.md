# Claude in Chrome: what works, what bites

Observed on real QA runs against React single-page apps (a multi-tenant SaaS with an admin console,
and a bilingual legal-tech app), re-checked against the Claude Code docs on 2026-12-07.

## The tools (as of 2026-12-07)

`tabs_context_mcp`, `tabs_create_mcp`, `tabs_close_mcp`, `navigate`, `computer` (click, type, key,
scroll, screenshot), `read_page`, `find`, `get_page_text`, `form_input`, `javascript_tool`,
`read_network_requests`, `read_console_messages`, `browser_batch`, `resize_window`, `gif_creator`,
`file_upload`, `upload_image`, plus `list_connected_browsers` / `select_browser` / `switch_browser`
when several browsers are connected. Names change between extension releases: run `/mcp`, pick
`claude-in-chrome`, then **View tools** to see yours. Start Claude Code with `claude --chrome`
(or turn it on by default in `/chrome`); `/chrome` also reconnects a dropped extension.

## Sessions and tabs

- **Tab group gone mid-run** ("No tab group exists", "No tab available"): call `tabs_context_mcp`
  with `createIfEmpty: true` and re-`navigate`. The app login survives in cookies; no re-login needed.
- **Extension idle** ("Receiving end does not exist", tools silently failing after a pause): ask the
  user to run `/chrome` and pick "Reconnect extension".
- **A JavaScript `alert`/`confirm` blocks every browser event.** If tools stop responding, ask the user
  to dismiss the dialog.
- **Tenant subdomains expire faster than the admin console.** A tenant tab can bounce to `/login`
  minutes after the user logged in. Check with a quick `get_page_text` before acting; never log in for
  the user.

## Reading the page

- **Text first.** `get_page_text`, `read_page` (filter to interactive elements) and `find` are fast and
  reliable. Screenshots depend on the app: on one app they timed out (30 s) and froze the session, on
  another they were instant. Try one; fall back to text if it hangs.
- **`browser_batch`** runs several tool calls in one round trip and stops at the first error. Use it
  for predictable sequences (navigate, click, type, read).
- **Prove writes with the network, not the toast.** After Save, `read_network_requests` should show the
  PUT/POST and its status; then read the value back from the app's own API. A green toast with no
  request behind it is a failed save.
- **Do not reload right after clicking Save.** It aborts the in-flight write. Wait until the request
  appears in `read_network_requests`, then reload to verify.

## React-controlled inputs and stubborn widgets

Two failure modes stack on many admin consoles:
1. A `computer` click on a `ref` reports success but does nothing (no request fires), and `type`
   keystrokes sometimes never reach a focused textarea.
2. `form_input` or a plain `.value = ...` changes the DOM but **not React's state**, so Save sends the
   old value (you see a GET refetch, never a PUT).

What works: set the value through the browser's input pipeline and click through the DOM.
```js
const ta = document.querySelector('textarea');            // or the specific input
ta.focus(); ta.setSelectionRange(0, ta.value.length);      // email inputs: document.execCommand('selectAll')
document.execCommand('insertText', false, '{"max_users":7}');   // fires beforeinput/input: React updates
[...document.querySelectorAll('button')].find(b => /save/i.test(b.textContent)).click();
```
Then confirm the request in `read_network_requests`. Saving `{}` to clear an override needs the same
method. `insertText` also sidesteps JSON editors that auto-close braces and quotes.

- **Radix-style comboboxes and tabs** often ignore a bare `.click()`. Open the combobox with `.click()`
  and then click the `[role=option]`. For a stubborn tab, dispatch `pointerdown`, `mousedown`,
  `pointerup`, `mouseup`, `click` with `clientX/Y` from `getBoundingClientRect()`, then check
  `data-state="active"`.
- **Coordinates drift when the page scrolls.** If you must click by coordinates, take a fresh
  screenshot first and confirm the new panel rendered before acting.

## `javascript_tool` quirks

- Write **top-level `await`** and end with the expression you want back
  (`const r = await fetch('/api/me').then(r => r.json()); JSON.stringify(r)`). An `async` IIFE returns
  `{}` because the un-awaited promise serializes empty.
- Returning cookie or query-string data can come back as `[BLOCKED: Cookie/query string data]`. Read
  the URL from the tool result instead of `location.search`.
- **Cookie-auth APIs are replayable** from the page (`fetch` with `credentials: 'include'`). APIs that
  use an in-memory bearer token are not; drive their UI instead.
- **Find the authoritative read endpoint early.** Open the usage or plan page with
  `read_network_requests` running and note the JSON endpoint behind it (often something like
  `/api/.../context` or `/api/.../usage`). Re-read it after every override to watch the field flip; a
  stale client cache can show the old value until the session refreshes.

## Uploads (observed 2026-12-07)

- `file_upload` takes absolute paths and a file-input `ref`. It uploads only files the session is
  allowed to read (folders shared with the session, its outputs, attachments), **10 MB total per
  call**, and refuses credential-looking names (`.env`, `.pem`, `.key`, anything under `.ssh`) and
  files with multiple hard links. Never click the file input itself: that opens a native picker you
  cannot see.
- Earlier extension builds rejected host paths entirely. If `file_upload` is missing from your tool
  list or refuses the path, fall back to the user: name the exact file and the exact dropzone ("drop
  `proposal-fn-2026-014.txt` into the right-hand *Proposal* slot"), prepare the form for them (right
  tab active, stale files cleared), and wait for "dropped".
- Size-limit tests (50 MB and up) always need the user's drag-and-drop.
- **Very large files (around 200 MB) can freeze the renderer** for 30 s while the browser reads them
  on the main thread; the app may then save nothing or show a generic error. Recover with `navigate` +
  `get_page_text`. The freeze and the vague error are part of the finding.
- `upload_image` only uploads a screenshot you just took; it cannot upload files from disk.

## PDFs, bilingual and RTL checks

- Exported PDFs land in the user's Downloads folder. Find the newest one (`ls -t ~/Downloads/*.pdf |
  head -1` on macOS/Linux, `Get-ChildItem ~/Downloads/*.pdf | Sort LastWriteTime | Select -Last 1` in
  PowerShell) and open it with the Read tool, which extracts the text.
- After switching to Arabic, verify translated sections on screen **and** in the exported PDF.
  Technical tokens (ISO/IEC 27001, ITIL 4, P1/P2, Windows/macOS) staying left-to-right inside
  right-to-left text is correct, not a bug.
- An AI "thinking feed" or progress log on a processing page is strong evidence ("Analyzed chunk 1/43
  ... merging" proves chunked processing). Read it with `get_page_text`.

## Seeding data

- To test pagination, ask the user to submit N items, or submit through the UI yourself if no
  password is involved. A submitted item usually appears in the list immediately.
- Use reserved addresses (`qa+1@fieldnote.example`, any `@example.com`) for invitations so no real
  inbox receives mail. Each invitation may consume a seat at once.
