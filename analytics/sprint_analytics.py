import pandas as pd
import sqlite3
from config import DB_PATH


def load_data(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df


def get_sprint_velocity() -> pd.DataFrame:
    """
    Story points completed per sprint (CLOSED sprints only).
    """
    return load_data("""
        SELECT
            sprint_name,
            sprint_id,
            COUNT(*)                                    AS total_stories,
            SUM(CASE WHEN status = 'Done'
                THEN 1 ELSE 0 END)                      AS completed_stories,
            SUM(story_points)                           AS committed_points,
            SUM(CASE WHEN status = 'Done'
                THEN story_points ELSE 0 END)           AS completed_points
        FROM fact_issues
        WHERE sprint_state = 'CLOSED'
    AND sprint_name  LIKE '%Sprint%'
          AND sprint_name  IS NOT NULL
        GROUP BY sprint_id, sprint_name
        ORDER BY sprint_id ASC
    """)


def get_active_sprint_stories() -> pd.DataFrame:
    """
    All stories in the current active sprint.
    """
    return load_data("""
        SELECT
            key,
            summary,
            status,
            priority,
            assignee_display,
            story_points,
            epic_link,
            created,
            updated
        FROM fact_issues
        WHERE sprint_state = 'ACTIVE'
        ORDER BY
            CASE status
                WHEN 'Done'             THEN 1
                WHEN 'In progress'      THEN 2
                WHEN 'Selected for Development' THEN 3
                WHEN 'Backlog'          THEN 4
                ELSE 5
            END
    """)


def get_active_sprint_summary() -> pd.DataFrame:
    """
    Status breakdown of active sprint stories.
    """
    return load_data("""
        SELECT
            status,
            COUNT(*)            AS story_count,
            SUM(story_points)   AS total_points
        FROM fact_issues
        WHERE sprint_state = 'ACTIVE'
        GROUP BY status
        ORDER BY story_count DESC
    """)


def get_sprint_info() -> dict:
    """
    Returns active sprint metadata.
    """
    df = load_data("""
        SELECT name, start_date, end_date, goal
        FROM dim_sprints
        WHERE state = 'ACTIVE'
        LIMIT 1
    """)
    if df.empty:
        return {}
    return df.iloc[0].to_dict()