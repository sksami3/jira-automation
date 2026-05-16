## Jira Automation — Copilot instructions

This repository has two independent subsystems: an ETL that pulls data from Jira and writes a local SQLite DB, and a Dash-based dashboard that reads that DB and serves visualisations.

- ETL entrypoint: `main.py` — runs a multi-step pipeline: field discovery -> fetch issues -> parse -> save -> fetch issue details -> parse changelog/comments/worklogs -> save.
- Dashboard entrypoint: run `python -m dashboard.app` (serves Plotly Dash app at http://127.0.0.1:8050).

Key files and directories
- `config.py` — reads `JIRA_BASE_URL`, `JIRA_PAT`, `PROJECT_KEY`, `BOARD_ID`, `DB_PATH` from environment (supports `.env` via python-dotenv). Note: the code composes Jira URLs with `f"{JIRA_BASE_URL}/rest/{endpoint}"`.
- `field_mapper.py` — builds a map of human field names -> Jira field ids (calls `GET /rest/api/2/field`). Use `build_field_map()`, `save_field_map()` and `load_field_map()`; deleting `field_map.json` forces re-discovery.
- `jira_client.py` — thin HTTP wrapper. Use `get(endpoint, params)` and `get_paginated(endpoint, result_key, params, max_results)` (prints progress while fetching pages).
- `extractors/` — fetch + parse patterns. Functions named `fetch_*` return raw JSON; corresponding `parse_*` return list-of-dicts ready for pandas.DataFrame.
- `loaders/db_loader.py` — single place to persist DataFrames into SQLite. Tables follow a naming convention: `fact_issues`, `dim_sprints`, `dim_users`, `dim_issue_links`, `dim_changelog`, `dim_comments`, `dim_worklogs`.
- `analytics/` and `dashboard/` — read from `jira.db` and implement visualisations and KPIs.

Patterns and conventions for contributors/agents
- ETL step pattern: fetch_raw -> parse_* -> pd.DataFrame(parse_result) -> loaders.save(df, "table_name"). Follow this pattern when adding new extractors or tables.
- Naming: fact_* = core, dim_* = supporting/lookups. Use those prefixes for new tables.
- Field discovery: add any new user-visible field to `FIELDS_WE_NEED` in `field_mapper.py` to print/verify its custom field id during mapping.
- Pagination: always prefer `jira_client.get_paginated` for endpoints that return lists (search, worklogs, issues). It logs progress which is relied on by operators.

Practical workflow (commands)
- Install deps: use `requirements.txt` (pinned). Typical install: `pip install -r requirements.txt`.
- Run full ETL: `python main.py` — outputs step-by-step status and writes DB to `DB_PATH` from `config.py`.
- Re-run detail fetch only: leave `fact_issues` in DB then run `main.py` — it will read keys from DB and fetch issue details based on them.
- Run dashboard: `python -m dashboard.app` and open http://127.0.0.1:8050.

Debugging and small tasks
- To re-build field map: remove `field_map.json` then run `python main.py` to re-run discovery.
- To inspect what will be saved: ETL constructs pandas.DataFrame objects from `parse_*` helpers — check `extractors/*` for the exact dict keys used and SQL-friendly column names.
- If an API call fails, `jira_client.get` uses `response.raise_for_status()` so exceptions bubble up; logs printed by `get_paginated` help locate which endpoint and page failed.

Integration points / external dependencies
- Jira REST API (base: `JIRA_BASE_URL`) — many endpoints are called using the `rest/{endpoint}` pattern; examples: `api/2/field`, search endpoints used by `extractors.issues`.
- SQLite DB at `jira.db` (path=`DB_PATH` in `config.py`) is the single integration point between ETL and Dashboard.
- Credentials: `JIRA_PAT` must be provided via environment variable or `.env` (`.env.example` documents the keys). Do NOT commit secrets.

Quick examples for code injection
- Add a new extractor:
  - create `extractors/mything.py` with `fetch_all_mything()` that calls `jira_client.get_paginated` and `parse_mything(raw)` returning list-of-dicts.
  - wire it into `main.py`: call fetch, parse into DataFrame, then `save(df, "dim_mything")`.
- Add a new dashboard card:
  - read from `jira.db` using pandas (see `dashboard/layout.py` and `analytics/*` for patterns), compute metric, return a Dash component.

What *not* to change without sequential updates
- Changing a field id mapping requires both `field_map.json` update and re-run of ETL so `fact_issues` columns align.
- Renaming DB tables requires updating all analytics and dashboard modules that query them.

If anything here is unclear or missing, tell me which area you want expanded (ETL internals, example extractor, DB schema, or dashboard wiring) and I will update this file.
