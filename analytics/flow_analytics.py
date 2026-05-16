import pandas as pd
import sqlite3
from config import DB_PATH


def load_data(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df


def get_avg_time_per_status() -> pd.DataFrame:
    """
    Average hours a story spends in each status.
    Calculated from changelog transitions.
    """
    df = load_data("""
        SELECT
            issue_key,
            from_value      AS status,
            changed_at      AS exited_at,
            LAG(changed_at) OVER (
                PARTITION BY issue_key
                ORDER BY changed_at
            )               AS entered_at
        FROM dim_changelog
        WHERE field_name = 'status'
        ORDER BY issue_key, changed_at
    """)

    if df.empty:
        return df

    df["exited_at"]  = pd.to_datetime(df["exited_at"])
    df["entered_at"] = pd.to_datetime(df["entered_at"])
    df["hours_spent"] = (
        (df["exited_at"] - df["entered_at"])
        .dt.total_seconds() / 3600
    )

    return (
        df.dropna(subset=["hours_spent"])
          .groupby("status")["hours_spent"]
          .agg(["mean", "median", "count"])
          .reset_index()
          .rename(columns={
              "mean"  : "avg_hours",
              "median": "median_hours",
              "count" : "transitions"
          })
          .round(1)
          .sort_values("avg_hours", ascending=False)
    )


def get_status_transitions() -> pd.DataFrame:
    """
    How often each status-to-status transition happens.
    """
    return load_data("""
        SELECT
            from_value      AS from_status,
            to_value        AS to_status,
            COUNT(*)        AS transition_count
        FROM dim_changelog
        WHERE field_name    = 'status'
          AND from_value    IS NOT NULL
          AND to_value      IS NOT NULL
        GROUP BY from_value, to_value
        ORDER BY transition_count DESC
        LIMIT 20
    """)


def get_backwards_transitions() -> pd.DataFrame:
    """
    Stories that moved backwards (e.g. Done → In Progress).
    These are rework indicators.
    """
    return load_data("""
        SELECT
            issue_key,
            from_value      AS from_status,
            to_value        AS to_status,
            changed_at,
            author_display
        FROM dim_changelog
        WHERE field_name = 'status'
          AND (
            (from_value = 'Done'
                AND to_value != 'Done')
            OR
            (from_value = 'In progress'
                AND to_value = 'Backlog')
            OR
            (from_value = 'Selected for Development'
                AND to_value = 'Backlog')
          )
        ORDER BY changed_at DESC
    """)


def get_cycle_time() -> pd.DataFrame:
    """
    Days from 'In progress' start to 'Done' for each issue.
    """
    df = load_data("""
        SELECT
            issue_key,
            to_value        AS status,
            changed_at
        FROM dim_changelog
        WHERE field_name = 'status'
          AND to_value IN ('In progress', 'Done')
        ORDER BY issue_key, changed_at
    """)

    if df.empty:
        return df

    df["changed_at"] = pd.to_datetime(df["changed_at"])

    started = (df[df["status"] == "In progress"]
               .groupby("issue_key")["changed_at"]
               .min()
               .rename("started_at"))

    finished = (df[df["status"] == "Done"]
                .groupby("issue_key")["changed_at"]
                .max()
                .rename("finished_at"))

    cycle = pd.concat([started, finished], axis=1).dropna()
    cycle["cycle_days"] = (
        (cycle["finished_at"] - cycle["started_at"])
        .dt.total_seconds() / 86400
    ).round(1)

    return cycle.reset_index().sort_values("cycle_days", ascending=False)