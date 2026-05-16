import time
from jira_client import get
from config import PROJECT_KEY

# ── Fetch single issue with changelog ─────────────────────────────
def fetch_issue_detail(key: str, retries: int = 3) -> dict:
    """
    Fetch full detail for one issue including changelog,
    comments and worklogs.
    Retries up to 3 times on failure.
    """
    for attempt in range(retries):
        try:
            return get(
                f"api/2/issue/{key}",
                params={
                    "expand": "changelog",
                    "fields": (
                        "summary,status,comment,worklog,"
                        "assignee,reporter,created,updated"
                    )
                }
            )
        except Exception as e:
            wait = 2 ** attempt  # exponential backoff: 1s, 2s, 4s
            print(f"  ⚠️  [{key}] attempt {attempt+1} failed: {e} "
                  f"— retrying in {wait}s...")
            time.sleep(wait)
    print(f"  ❌ [{key}] all retries failed — skipping")
    return {}


# ── Fetch all issue details ────────────────────────────────────────
def fetch_all_issue_details(keys: list) -> list:
    """
    Loop through all issue keys and fetch full detail.
    Adds a small delay to avoid hammering the API.
    """
    results   = []
    total     = len(keys)

    print(f"\n[Step 2] Fetching details for {total} issues...")
    for i, key in enumerate(keys, 1):
        detail = fetch_issue_detail(key)
        if detail:
            results.append(detail)

        # Progress indicator every 10 issues
        if i % 10 == 0 or i == total:
            print(f"  → {i}/{total} done ({key})")

        # Be polite to the API — 100ms between requests
        time.sleep(0.1)

    print(f"\n  ✅ Successfully fetched: {len(results)}/{total}")
    return results


# ── Table 5: dim_changelog ─────────────────────────────────────────
def parse_changelog(issues: list) -> list:
    """
    Extract every field change from changelog.histories.
    One row per changed field per history entry.
    """
    rows = []
    for issue in issues:
        key        = issue.get("key")
        histories  = issue.get("changelog", {}).get("histories", [])

        for history in histories:
            author     = history.get("author", {})
            changed_at = history.get("created")

            for item in history.get("items", []):
                rows.append({
                    "history_id"      : history.get("id"),
                    "issue_key"       : key,
                    "changed_at"      : changed_at,
                    "author_username" : author.get("name"),
                    "author_display"  : author.get("displayName"),
                    "author_email"    : author.get("emailAddress"),
                    "field_name"      : item.get("field"),
                    "field_type"      : item.get("fieldtype"),
                    "from_id"         : item.get("from"),
                    "from_value"      : item.get("fromString"),
                    "to_id"           : item.get("to"),
                    "to_value"        : item.get("toString"),
                })
    return rows


# ── Table 6: dim_comments ──────────────────────────────────────────
def parse_comments(issues: list) -> list:
    """
    Extract all comments from each issue.
    One row per comment.
    """
    rows = []
    for issue in issues:
        key      = issue.get("key")
        comments = (
            issue.get("fields", {})
                 .get("comment", {})
                 .get("comments", [])
        )

        for comment in comments:
            author  = comment.get("author",        {})
            updater = comment.get("updateAuthor",  {})
            rows.append({
                "comment_id"        : comment.get("id"),
                "issue_key"         : key,
                "author_username"   : author.get("name"),
                "author_display"    : author.get("displayName"),
                "author_email"      : author.get("emailAddress"),
                "updater_username"  : updater.get("name"),
                "updater_display"   : updater.get("displayName"),
                "body"              : comment.get("body"),
                "created"           : comment.get("created"),
                "updated"           : comment.get("updated"),
            })
    return rows


# ── Table 7: dim_worklogs ──────────────────────────────────────────
def parse_worklogs(issues: list) -> list:
    """
    Extract all worklog entries from each issue.
    One row per worklog entry.
    """
    rows = []
    for issue in issues:
        key      = issue.get("key")
        worklogs = (
            issue.get("fields", {})
                 .get("worklog", {})
                 .get("worklogs", [])
        )

        for log in worklogs:
            author = log.get("author", {})
            rows.append({
                "worklog_id"         : log.get("id"),
                "issue_key"          : key,
                "author_username"    : author.get("name"),
                "author_display"     : author.get("displayName"),
                "author_email"       : author.get("emailAddress"),
                "time_spent_seconds" : log.get("timeSpentSeconds"),
                "time_spent_display" : log.get("timeSpent"),
                "started"            : log.get("started"),
                "created"            : log.get("created"),
                "updated"            : log.get("updated"),
                "comment"            : log.get("comment"),
            })
    return rows