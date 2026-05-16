import pandas as pd
import sqlite3
from config import DB_PATH


def load_data(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df


def get_unestimated_stories() -> pd.DataFrame:
    """
    Stories with no story points in active sprint.
    """
    return load_data("""
        SELECT
            key,
            summary,
            status,
            priority,
            assignee_display,
            created,
            updated
        FROM fact_issues
        WHERE story_points IS NULL
          AND sprint_state  = 'ACTIVE'
        ORDER BY
            CASE priority
                WHEN '1 – Highest' THEN 1
                WHEN '2 - High'    THEN 2
                WHEN '3 - Medium'  THEN 3
                WHEN '4 - Low'     THEN 4
                WHEN '5 - Lowest'  THEN 5
                ELSE 6
            END
    """)


def get_story_age() -> pd.DataFrame:
    """
    Days each story has been sitting open.
    Uses SUBSTR to strip timezone suffix before JULIANDAY calculation.
    """
    return load_data("""
        SELECT
            key,
            summary,
            status,
            priority,
            assignee_display,
            sprint_name,
            SUBSTR(created, 1, 10)                      AS created_date,
            CAST(
                JULIANDAY('now') -
                JULIANDAY(SUBSTR(created, 1, 19))
            AS INTEGER)                                  AS age_days
        FROM fact_issues
        WHERE status NOT IN ('Done', 'Won''t be done')
          AND created IS NOT NULL
        ORDER BY age_days DESC
        LIMIT 30
    """)


def get_status_distribution() -> pd.DataFrame:
    """
    Overall status distribution across all stories.
    """
    return load_data("""
        SELECT
            status,
            COUNT(*)                                    AS count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*))
                OVER(), 1)                              AS percentage
        FROM fact_issues
        GROUP BY status
        ORDER BY count DESC
    """)


def get_priority_distribution() -> pd.DataFrame:
    """
    Priority breakdown in active sprint.
    """
    return load_data("""
        SELECT
            priority,
            COUNT(*)                                    AS count
        FROM fact_issues
        WHERE sprint_state = 'ACTIVE'
        GROUP BY priority
        ORDER BY
            CASE priority
                WHEN '1 – Highest' THEN 1
                WHEN '2 - High'    THEN 2
                WHEN '3 - Medium'  THEN 3
                WHEN '4 - Low'     THEN 4
                WHEN '5 - Lowest'  THEN 5
                ELSE 6
            END
    """)