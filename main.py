import sqlite3
import pandas as pd

from field_mapper       import build_field_map, save_field_map, load_field_map
from jira_client        import get_paginated
from extractors.issues  import (
    fetch_all_issues,
    parse_issues,
    parse_sprints,
    parse_users,
    parse_issue_links,
)
from extractors.issue_details import (
    fetch_all_issue_details,
    parse_changelog,
    parse_comments,
    parse_worklogs,
)
from loaders.db_loader  import save
from config             import PROJECT_KEY, DB_PATH


def get_all_keys_from_db() -> list:
    """Read issue keys already saved in fact_issues table."""
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql("SELECT key FROM fact_issues ORDER BY key", conn)
    conn.close()
    return df["key"].tolist()


def run():
    print("=" * 60)
    print("Jira ETL — Full Pipeline")
    print("=" * 60)

    # ════════════════════════════════════════════════════════════
    # STEP 0 — Field discovery
    # ════════════════════════════════════════════════════════════
    try:
        # Use cached field map if it exists
        field_map = load_field_map()
        print("\n[Step 0] Loaded field map from cache ✅")
    except FileNotFoundError:
        field_map = build_field_map()
        save_field_map(field_map)

    # ════════════════════════════════════════════════════════════
    # STEP 1 — Fetch all stories (search API)
    # ════════════════════════════════════════════════════════════
    issues_raw, field_map = fetch_all_issues(field_map)
    print(f"\n  Total stories fetched: {len(issues_raw)}")

    # Parse Step 1 tables
    print("\n[Step 1] Parsing tables...")
    issues_df  = pd.DataFrame(parse_issues(issues_raw, field_map))
    sprints_df = pd.DataFrame(parse_sprints(issues_raw, field_map))
    users_df   = pd.DataFrame(parse_users(issues_raw))
    links_df   = pd.DataFrame(parse_issue_links(issues_raw))

    # Save Step 1 tables
    print("\n[Step 1] Saving to database...")
    save(issues_df,  "fact_issues")
    save(sprints_df, "dim_sprints")
    save(users_df,   "dim_users")
    save(links_df,   "dim_issue_links")

    # ════════════════════════════════════════════════════════════
    # STEP 2 — Fetch individual issue details + changelog
    # ════════════════════════════════════════════════════════════
    keys         = get_all_keys_from_db()
    details_raw  = fetch_all_issue_details(keys)

    # Parse Step 2 tables
    print("\n[Step 2] Parsing detail tables...")
    changelog_df = pd.DataFrame(parse_changelog(details_raw))
    comments_df  = pd.DataFrame(parse_comments(details_raw))
    worklogs_df  = pd.DataFrame(parse_worklogs(details_raw))

    # Save Step 2 tables
    print("\n[Step 2] Saving to database...")
    save(changelog_df, "dim_changelog")
    save(comments_df,  "dim_comments")
    save(worklogs_df,  "dim_worklogs")

    # ════════════════════════════════════════════════════════════
    # FINAL SUMMARY
    # ════════════════════════════════════════════════════════════
    print("\n" + "=" * 60)
    print(" Final Summary")
    print("=" * 60)
    print(f"  fact_issues      : {len(issues_df):>5} rows")
    print(f"  dim_sprints      : {len(sprints_df):>5} rows")
    print(f"  dim_users        : {len(users_df):>5} rows")
    print(f"  dim_issue_links  : {len(links_df):>5} rows")
    print(f"  dim_changelog    : {len(changelog_df):>5} rows")
    print(f"  dim_comments     : {len(comments_df):>5} rows")
    print(f"  dim_worklogs     : {len(worklogs_df):>5} rows")

    # Show active sprint
    if not sprints_df.empty:
        active = sprints_df[sprints_df["state"] == "ACTIVE"]
        if not active.empty:
            row = active.iloc[0]
            print(f"\n Active Sprint : {row['name']}")
            print(f"   Ends          : {row['end_date']}")
            print(f"   Goal          : {row['goal']}")

    print(f"\n Done! DB saved → {DB_PATH}")


if __name__ == "__main__":
    run()