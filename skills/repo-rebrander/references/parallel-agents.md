# The four parallel agents

Send all four in **one** message with the Agent tool so they run concurrently. Use
`subagent_type: "Explore"` when available (read-only, cheap); otherwise general-purpose. Replace
`<workdir>` with the absolute path of the clone. Ask for paths and line numbers, not essays.

## 1. Architecture and build

```
Read-only analysis of the repository at <workdir>. Do not modify anything.
Report, with file paths:
1. Language, framework, package manager, runtime version constraints (engines, .nvmrc, etc.).
2. Entry points and the top-level folder map (2 levels).
3. Exact commands to install, build, test, lint and run locally (from package.json scripts,
   Makefile, pyproject, README). Note which ones need network or secrets.
4. Environment variables the app reads (from .env.example and code), marking required ones.
5. External services (APIs, databases, auth providers, analytics).
6. Current deploy target and its config files (Vercel, Netlify, Docker, static...).
Return a compact Markdown summary under 60 lines.
```

## 2. Brand inventory

```
Read-only analysis of <workdir>. Find every element of the ORIGINAL brand "<Original>" (also
the org "<org>"). For each, give path:line.
1. The name in any form (title case, lowercase, kebab, camel) in user-visible text: titles,
   headings, footers, meta and Open Graph tags, manifest, locale files, emails, error pages.
2. Logo, wordmark, favicon, apple-touch-icon, OG image and manifest icon files, and where each
   is referenced.
3. Brand colours: CSS variables, Tailwind or theme config, hard-coded hex/rgb/hsl values.
4. Fonts: links, @font-face, font-family declarations, font config.
5. Social links, support emails, domains, "Built by" / "Powered by" lines, analytics IDs.
6. Places where the name is NOT user-visible and must stay (imports, package scopes, env var
   names, storage keys, API paths) - list them separately.
Return two tables: "change" and "leave alone".
```

## 3. Do-not-touch manifest

```
Read-only analysis of <workdir>. List every functional element a visual rebrand must not
change, with path:line:
1. Routes and route paths; navigation logic.
2. API calls (fetch/axios/SDK), endpoints, WebSocket or SSE connections.
3. Auth and session logic; cookie, localStorage, sessionStorage and IndexedDB keys.
4. State management stores and their keys.
5. Forms: actions, methods, field names, validation.
6. Element ids, names, data-testid and classes that scripts or tests query.
7. Env var names, feature flags, background jobs, workers, cron, queues.
8. Database schemas, migrations, ORM models.
Return a "DO NOT TOUCH" list grouped by category, then the test files that cover these paths.
```

## 4. UI surfaces and enhancement opportunities

```
Read-only analysis of <workdir>. Inventory the user interface:
1. Every page or view and its purpose.
2. Styling approach (CSS modules, Tailwind v3 or v4, CSS-in-JS, plain CSS, component library)
   and where the colour and type tokens live.
3. Existing motion, dark/light mode, responsive breakpoints, icon system.
4. Accessibility gaps: contrast, missing focus states, small touch targets, missing alt text,
   missing labels.
5. Quick visual wins that need only CSS or tokens (spacing scale, type scale, hover/focus
   states, radius consistency).
Return a table: surface | current state | suggested change | CSS-only? (yes/no).
```

## After they return

Merge the four outputs into `REBRAND-PLAN.md`. Any item that appears both in "change" (agent 2)
and in "do not touch" (agent 3) is resolved in favour of **do not touch**, and noted.
