import pandas as pd
import sqlite3
from config import DB_PATH


def load_data(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df


def get_risk_flags() -> pd.DataFrame:
    """
    Stories in active sprint with risk indicators.
    """
    df = load_data("""
        SELECT
            f.key,
            f.summary,
            f.status,
            f.priority,
            f.assignee_display,
            f.story_points,
            f.created,
            f.updated,
            COALESCE(
                ROUND(SUM(w.time_spent_seconds)/3600.0, 1),
                0
            )                                           AS hours_logged,
            CAST(
                JULIANDAY('now') - JULIANDAY(SUBSTR(f.created, 1, 19))
            AS INTEGER)                                 AS age_days,
            CAST(
                JULIANDAY('now') - JULIANDAY(SUBSTR(f.updated, 1, 19))
            AS INTEGER)                                 AS days_since_update
        FROM fact_issues f
        LEFT JOIN dim_worklogs w ON f.key = w.issue_key
        WHERE f.sprint_state = 'ACTIVE'
          AND f.status NOT IN ('Done', 'Won''t be done')
        GROUP BY f.key
        ORDER BY f.key
    """)

    if df.empty:
        return df

    # ── Flag risk conditions ───────────────────────────────────
    df["no_estimate"]      = df["story_points"].isna()
    df["no_time_logged"]   = df["hours_logged"] == 0
    df["stale"]            = df["days_since_update"] > 5
    df["old_story"]        = df["age_days"] > 90
    df["high_priority"]    = df["priority"].isin(
                                ["1 – Highest", "2 - High"])

    # ── Risk score (0–5) ──────────────────────────────────────
    df["risk_score"] = (
        df["no_estimate"].astype(int)    +
        df["no_time_logged"].astype(int) +
        df["stale"].astype(int)          +
        df["old_story"].astype(int)      +
        df["high_priority"].astype(int)
    )

    # ── Risk label ────────────────────────────────────────────
    df["risk_level"] = pd.cut(
        df["risk_score"],
        bins   = [-1, 1, 3, 5],
        labels = ["🟢 Low", "🟡 Medium", "🔴 High"]
    )

    return df.sort_values("risk_score", ascending=False)