# Twenty CRM: MCP, REST and GraphQL (verified 2026-12-07)

Sources: docs.twenty.com (Developers → API, Developers → MCP, User guide → AI → MCP). Latest
release at the time of writing: v2.68 (December 2026). Twenty moves fast; when a tool or field name
here does not match your workspace, trust the workspace (schema discovery, API Playground).

## MCP server (built in)

| | |
|---|---|
| Endpoint | `https://<your-workspace-url>/mcp` (cloud, e.g. `https://lumora.twenty.com/mcp`) or `https://<your-domain>/mcp` (self-hosted; `SERVER_URL` must match the public URL) |
| Transport | Streamable HTTP; MCP protocol `2026-07-28`, older revisions back to `2024-11-05` |
| Auth | **OAuth** (recommended: dynamic client registration, browser login, no secret in config) or **API key** as `Authorization: Bearer <key>` |
| Config snippet | Twenty → **Settings → AI → MCP** (choose OAuth or API key; the snippet has your URL) |
| API keys | **Settings → Developers → API → Create API key** (name, role, expiry; shown once) |
| Permissions | OAuth: the user's role. API key: the role assigned to the key (Settings → Members → Roles) |

### Modes and tools

- **Default** `/mcp` (about a hundred tools): record tools that take the object as an argument:
  `find_records`, `search_records` (across all readable objects), `create_records`, `update_record`,
  `update_records`, `upsert_records`, `merge_records`, `delete_records`, `group_records`; discovery:
  `get_workspace_schema`, `list_object_metadata_names`, `get_field_metadata`; metadata tools such as
  `get_object_metadata`, `create_field_metadata`; plus `list_skills`, `load_skills`,
  `search_help_center`, and workflow, view, dashboard and webhook tools depending on your role.
- **Meta** `/mcp?mode=meta`: only `learn_tools` and `execute_tool`, which reach every tool;
  `get_tool_catalog` browses by category. Per-object names follow a grammar:
  `find_many_{objects}`, `find_one_{object}`, `create_one_{object}`, `create_many_{objects}`,
  `update_one_{object}`, `upsert_many_{objects}`, `delete_one_{object}` (e.g. `find_many_people`,
  `create_one_company`). A wrong name comes back from `learn_tools` under `notFound` with close
  matches.
- **Direct** `/mcp?mode=direct`: one tool per object and operation (several hundred tools).

Rules that held on real runs:
- Call `learn_tools` (meta) or read the schema before the first `execute_tool` of a kind.
- Pass `select` (explicit fields, or `["*"]`) on find tools; filters are top-level arguments, not
  wrapped in a `filter` object, in the per-object tools.
- Use `upsert_*` when every row carries different values; batch writes up to 200 records.
- `merge_records` fixes duplicates after the fact. It is a write: preview and confirm.
- Deletes are soft (recoverable) but never bulk-delete without showing the exact filter first.
- Raw JSON-RPC callers: the useful data sits in `result.content[0].text` (a JSON string).

## REST and GraphQL

| | Cloud | Self-hosted |
|---|---|---|
| Core REST | `https://api.twenty.com/rest/` | `https://<domain>/rest/` |
| Core GraphQL | `https://api.twenty.com/graphql/` | `https://<domain>/graphql/` |
| Metadata REST / GraphQL | `/rest/metadata/` · `/metadata/` | same paths |

- Auth: `Authorization: Bearer <API key>`.
- **Limits:** 100 requests per minute per workspace (and at most 100 per second); `429` beyond that.
  Self-hosted instances can change it with `API_RATE_LIMITING_*` variables. Batch create and upsert:
  200 records per request. Lists: 60 per page by default, `limit` up to 200.
- **Pagination:** pass `pageInfo.endCursor` as `starting_after` (and `startCursor` as `ending_before`).
- **Batch and upsert:** `POST /rest/batch/{objects}` with an array; `?upsert=true` to upsert.
- **Depth:** `depth=0` returns join columns (`companyId`); one-to-many relations need `depth=1` and
  only expand fields listed in `fields`.
- **Filters:** `filter=field[comparator]:value`, comma = AND, plus `and()`, `or()`, `not()`.
  Comparators include `eq`, `neq`, `in`, `is`, `gt`, `gte`, `lt`, `lte`, `like`, `ilike`,
  `startsWith`, `containsAny`. Examples: `emails.primaryEmail[eq]:"lena.vogt@alpenrand.example"`,
  `domainName.primaryLinkUrl[ilike]:"%alpenrand.example%"`.
  There is no static API reference: open **Settings → Developers → API → Playground** (REST or
  GraphQL, Core or Metadata) to see the exact schema of your workspace, custom fields included.
- Write calls used by `bridge.py`: `POST /rest/companies`, `POST /rest/people`,
  `PATCH /rest/people/{id}`; reads: `GET /rest/companies|people?filter=...&limit=...`.

## Custom fields

- Create them through the MCP `create_field_metadata` tool (or the UI). One run saw the metadata API
  return `Forbidden resource` for an API key whose role lacked data-model permission.
- Prefer TEXT fields for Apollo-derived extras (segment, source, Apollo ID). A SELECT field with
  values the UI does not know has broken views before.
- Record which custom fields you use in `bridge.config.json` (`mapping.segmentField`,
  `mapping.companyDefaults`, `mapping.personDefaults`).
