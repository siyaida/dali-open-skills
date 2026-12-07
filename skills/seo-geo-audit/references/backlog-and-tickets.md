# Backlog CSV and ticket mapping

The recheck is most useful when every failing check points at the ticket that fixes it. Give the config a
`backlog_csv` and the report shows open tickets in backlog order, the next three you can start, tickets
whose checks all pass now, and failures that no ticket covers yet.

## Columns

Only `id` is required. Column names are case-insensitive; extra columns are ignored, so an export from a
tracker works if you add a `checks` column.

| Column | Example | Meaning |
|---|---|---|
| `id` | `LUM-004` | Ticket id |
| `title` | `Let AI search and AI assistant crawlers in` | Shown next to failures |
| `priority` | `P0` | Sorted by the first number in it (P0 before P1) |
| `phase` | `Week 1 · Plumbing` | Phases sort in the order they first appear in the file |
| `depends_on` | `LUM-001;LUM-005` | Tickets that must be done first |
| `status` | `done` | `done`, `closed`, `shipped`, `fixed`, `resolved`, `complete`, `merged` count as done |
| `checks` | `ai.robots.*;robots.*` | Check ids, globs, or `cat:<category>`, separated by `;` |
| `target_url` | `/blog` | Binds the row to one page (see below) |

Example: `examples/lumora-backlog.csv`.

## How a failing check finds its ticket

1. A row with `target_url` equal to the page wins. With no `checks`, it takes that page's `page.status`
   failure (the page is not built yet). With `checks`, it takes the matching checks on that page only.
2. Otherwise the best match across rows: an exact id (`page.title`) beats a glob (`page.*`), a longer glob
   beats a shorter one, and both beat `cat:head`.
3. Otherwise `ticket_map` in the config, longest pattern first.
4. Otherwise the failure is listed under "Failing checks with no ticket". Add a row or extend `checks`.

## Next up

A ticket is **open** when at least one of its checks fails now. It is **ready** when every ticket in its
`depends_on` is done: marked done in the CSV, or "fixed by checks" (it had failing checks at the baseline
and has none now). A dependency with no checks and no status (a decision, say) stays blocking until someone
marks it done in the CSV. The report names the blocker, so the owner knows which decision holds up the work.

"Next up" is the first three ready tickets in phase, priority, id order.

## Tips

- Decisions belong in the backlog too (domain, primary language, AI training policy, what may be claimed
  publicly). Give them no `checks`; mark them done when decided.
- Keep check patterns broad at first (`entity.*`) and split them when one ticket grows too big.
- The baseline is a snapshot. Re-baseline (`audit --rebaseline`) only when the scope changes (new URLs,
  new languages), never to hide a regression.
