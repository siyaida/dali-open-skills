# Report schemas

Every agent writes exactly one JSON report into `.liberator/waveN/`. The orchestrator checks them
with `python "${CLAUDE_SKILL_DIR}/scripts/liberator.py" validate --repo SIBLING --wave N` before
the next wave. The validator checks the envelope and the required `data` keys listed here; extra
keys are allowed.

## Envelope (all reports)

```json
{
  "schema_version": "2",
  "agent": "liberator-structure-mapper",
  "wave": 1,
  "status": "ok",
  "started_at": "2026-12-07T10:00:00Z",
  "finished_at": "2026-12-07T10:03:10Z",
  "needs_decision": [],
  "data": {}
}
```

- `status`: `ok` | `partial` | `failed`. Anything but `ok` is shown to the user before continuing.
- `needs_decision`: questions the agent could not settle (unknown dependency, business rule,
  conflicting owner). Each item: `{"topic": "...", "detail": "...", "options": ["..."]}`.
- Secrets never appear in reports: at most the first 6 characters and the length.

## Wave 1 (read-only)

| File | Agent | Required `data` keys |
|---|---|---|
| `structure_report.json` | liberator-structure-mapper | `layout` (`root` or `app-nested`), `ecosystems`, `entrypoints`, `api_routes`, `tests`, `infra_files`, `package_manager` |
| `deps_report.json` | liberator-dependency-auditor | `dependencies`, `summary` |
| `fingerprints_report.json` | liberator-fingerprint-scanner | `hits`, `summary`, `integrations_used` |
| `env_report.json` | liberator-env-auditor | `env_vars`, `hardcoded_secrets`, `hardcoded_secrets_present`, `committed_env_files` |
| `todos_report.json` | liberator-completeness-auditor | `items`, `coverage` |

Shapes of the list items:

```json
{"api_routes": [{"method": "GET", "path": "/api/health", "file": "backend/server.py", "line": 32, "auth": false}]}
{"dependencies": [{"name": "emergentintegrations", "version": "0.2.2", "manifest": "backend/requirements.txt",
  "ecosystem": "pypi", "classification": "emergent-proprietary", "imported": true, "reason": "..."}]}
{"hits": [{"pattern": "emergentintegrations", "file": "backend/server.py", "line": 12, "snippet": "...",
  "category": "llm | payments | auth | hardcoded-path | env-var | host | cors | platform-file | other",
  "severity": "blocker | high | medium | low"}],
 "integrations_used": ["llm.chat", "llm.openai.image_generation", "payments.stripe.checkout", "emergent-google-auth"]}
{"env_vars": [{"name": "MONGO_URL", "read_at": [{"file": "backend/server.py", "line": 20}],
  "declared_in": ["backend/.env"], "classification": "emergent-issued | standard | custom | secret",
  "required_for": "backend | frontend | both"}],
 "hardcoded_secrets": [{"file": "backend/.env", "line": 3, "pattern_name": "openai_key", "preview": "sk-pro", "length": 164}],
 "committed_env_files": ["backend/.env", "frontend/.env"]}
{"items": [{"file": "backend/server.py", "line": 210, "kind": "todo | fixme | not_implemented | empty_body | placeholder_return | stub_route",
  "context": "create_invoice", "difficulty": "trivial | moderate | hard | needs_spec", "note": "..."}],
 "coverage": {"test_files_found": 1, "test_files_paths": ["backend_test.py"], "tests_need_network": true}}
```

`deps_report.dependencies[].classification`: `emergent-proprietary` | `cloud-only` |
`local-safe` | `unused` (pinned but never imported) | `unknown`.

## Ownership map (written by the orchestrator before wave 2)

`liberator.py plan-ownership` writes `.liberator/ownership.json`:

```json
{"schema_version": "2",
 "owners": {"backend/requirements.txt": "liberator-dependency-replacer",
            "backend/server.py": "liberator-dependency-replacer",
            "backend/.env": "liberator-config-normalizer",
            "backend/routes/invoices.py": "liberator-finish-worker"},
 "new_file_roots": {"liberator-stub-builder": ["backend/selfhost/", "frontend/src/selfhost/", "backend/tests/test_selfhost_"],
                    "liberator-config-normalizer": [".env.example", ".env.production.example", "frontend/.env.example", ".gitignore"],
                    "liberator-dependency-replacer": ["backend/tests/test_deps_"],
                    "liberator-finish-worker": ["backend/tests/test_finish_"]}}
```

## Wave 2 (write, by ownership)

| File | Agent | Required `data` keys |
|---|---|---|
| `replacements_report.json` | liberator-dependency-replacer | `changes`, `files_edited`, `model_ids_found`, `install_dry_run_passed` |
| `stubs_report.json` | liberator-stub-builder | `stubs`, `files_created` |
| `config_report.json` | liberator-config-normalizer | `env_vars`, `files_edited`, `files_untracked`, `leaked_secrets_found` |
| `completed_report.json` | liberator-finish-worker | `mode`, `items_completed`, `items_skipped_needs_spec`, `items_skipped_conflict`, `files_edited` |

`files_edited` and `files_created` must list every path the agent touched; the ownership check
compares them with `git status`.

## Wave 3

| File | Agent | Required `data` keys |
|---|---|---|
| `test_report.json` | liberator-test-runner | `phase`, `result`, `iterations`, `backend_tests`, `frontend_build`, `fixes` |
| `boot_report.json` | liberator-test-runner | `phase`, `result`, `routes_tested`, `log_clean`, `skipped_routes` |
| `docker_report.json` | liberator-artifact-builder (role docker) | `files_written`, `compose_config_valid` |
| `docs_report.json` | liberator-artifact-builder (role docs) | `files_written` |
| `seed_report.json` | liberator-artifact-builder (role seed) | `files_written`, `collections` |
| `deploy_report.json` | liberator-artifact-builder (role deploy) | `files_written`, `replace_me_count`, `leaked_secrets_warning` |

`result`: `passed` | `failed`. `routes_tested[]`: `{"method", "path", "status_code", "ok", "note"}`;
a 500 is never `ok`. `skipped_routes[]` lists routes that would call a paid provider or need a
real login, with the reason.

## Gate rules

1. Wave N+1 starts only when every wave-N report exists, parses, has the envelope, has its
   required keys, and has `status: ok` (or the user accepted the `partial` / `failed` item).
2. Any `needs_decision` item is shown to the user before the next wave.
3. After wave 2, `liberator.py ownership` must report no conflicts.
