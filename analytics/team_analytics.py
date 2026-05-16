import pandas as pd
import sqlite3
from config import DB_PATH


def load_data(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df


def get_workload_per_person() -> pd.DataFrame:
    """
    Story points and story count assigned per person
    in the active sprint.
    """
    return load_data("""
        SELECT
            assignee_display                            AS person,
            COUNT(*)                                    AS total_stories,
            SUM(story_points)                           AS total_points,
            SUM(CASE WHEN status = 'Done'
                THEN 1 ELSE 0 END)                      AS completed_stories,
            SUM(CASE WHEN status = 'Done'
                THEN story_points ELSE 0 END)           AS completed_points,
            SUM(CASE WHEN status = 'In progress'
                THEN 1 ELSE 0 END)                      AS in_progress_stories
        FROM fact_issues
        WHERE sprint_state  = 'ACTIVE'
          AND assignee_display IS NOT NULL
        GROUP BY assignee_display
        ORDER BY total_points DESC
    """)


def get_time_logged_per_person() -> pd.DataFrame:
    """
    Total time logged per person from worklogs.
    """
    return load_data("""
        SELECT
            author_display                              AS person,
            COUNT(*)                                    AS log_entries,
            SUM(time_spent_seconds)                     AS total_seconds,
            ROUND(SUM(time_spent_seconds) / 3600.0, 1) AS total_hours,
            MIN(started)                                AS first_log,
            MAX(started)                                AS last_log
        FROM dim_worklogs
        GROUP BY author_display
        ORDER BY total_hours DESC
    """)


def get_logging_delay() -> pd.DataFrame:
    """
    Average delay between work done (started) and logged (created).
    Uses SUBSTR to strip timezone suffix before JULIANDAY calculation.
    """
    return load_data("""
        SELECT
            author_display                              AS person,
            COUNT(*)                                    AS log_entries,
            ROUND(AVG(
                JULIANDAY(SUBSTR(created, 1, 19)) -
                JULIANDAY(SUBSTR(started, 1, 19))
            ), 1)                                       AS avg_delay_days,
            ROUND(MAX(
                JULIANDAY(SUBSTR(created, 1, 19)) -
                JULIANDAY(SUBSTR(started, 1, 19))
            ), 1)                                       AS max_delay_days
        FROM dim_worklogs
        WHERE started IS NOT NULL
          AND created IS NOT NULL
        GROUP BY author_display
        ORDER BY avg_delay_days DESC
    """)


def get_time_per_issue() -> pd.DataFrame:
    """
    Time logged per issue with person breakdown.
    """
    return load_data("""
        SELECT
            w.issue_key,
            f.summary,
            f.status,
            f.assignee_display,
            f.story_points,
            COUNT(w.worklog_id)                         AS log_entries,
            ROUND(SUM(w.time_spent_seconds)/3600.0, 1)  AS total_hours
        FROM dim_worklogs w
        LEFT JOIN fact_issues f ON w.issue_key = f.key
        GROUP BY w.issue_key
        ORDER BY total_hours DESC
    """)