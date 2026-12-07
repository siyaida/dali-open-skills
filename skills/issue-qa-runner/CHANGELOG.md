# Changelog

## 2.0.0 — 2026-12-07

- Renamed from a company-specific QA runner to `issue-qa-runner`; works with any app and with both
  **GitLab and GitHub** issues (self-hosted GitLab and GitHub Enterprise Server included).
- New `scripts/qa_tracker.py` (Python, stdlib only, replaces the bash `record-result.sh`): `whoami`,
  `fetch`, `show`, `ensure-labels`, `record`, `sweep`, all with `--help` and `--dry-run` on writes.
- Fixed the label recipe: the old fix (one `add_labels` form field per label) is collapsed to the last
  value by the server, so result or severity could silently go missing. Now one JSON comma-joined
  string, then a re-read and per-label retry.
- Bot detection now uses the tracker's own `bot`/`type` field plus name patterns and a configurable
  list, instead of a hard-coded bot name; added `--expect-user`.
- Re-verified Claude in Chrome tools: `file_upload` now exists and accepts files the session may read
  (10 MB per call); the old "uploads are broken" rule became "tool first, user drag as fallback".
- New `scripts/make_fixtures.py`: tender/proposal pair with planted gaps, real PNG, corrupt .docx,
  bidi text, harmless .exe-named file, empty and large files.
- Added `test-result:blocked`, retest flips that drop stale severity, and close conventions as an
  explicit choice (fails closed vs fails open as bugs).
- Removed the tester handle, hosts, project paths, tenant names, app-specific endpoints and the chat
  workspace; progress is now an optional generic webhook.
