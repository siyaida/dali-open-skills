# PostHog MCP server (optional)

Gives agents read and write access to a PostHog project: insights, flags, experiments, surveys,
errors, AI observability data, docs search. Useful for the roadmap writer (what exists already) and
for live QA (did the test event land). Verified against posthog.com/docs/model-context-protocol
(2026-12-07).

## Install in Claude Code

Pick one:

```bash
# OAuth in the browser (recommended): routes to US or EU from your account
claude mcp add --transport http posthog https://mcp.posthog.com/mcp -s user

# PostHog's wizard (detects your client)
npx @posthog/wizard mcp add

# PostHog's Claude Code plugin
claude plugin install posthog
```

Without OAuth, create a personal API key with the **MCP Server** preset, scoped to one project, and
pass it as a header (keep it in your shell environment, not in the repo):

```bash
claude mcp add --transport http posthog "https://mcp.posthog.com/mcp?resources=none" \
  --header "Authorization: Bearer $POSTHOG_MCP_KEY"
```

There is one endpoint for both regions.

## Rules inside this skill

- Reading project state (existing flags, event definitions, error groups, recent events) is fine
  during scan and QA.
- **Creating or changing anything** (flags, surveys, experiments, dashboards, actions) needs an
  explicit yes from the user, per item. The default output of this skill is code and docs, not
  PostHog resources.
- After creating a survey, read it back and confirm its conditions (G38).
- The MCP server does not replace the reverse proxy or SDK checks; it sees what arrived, not why
  something did not.
