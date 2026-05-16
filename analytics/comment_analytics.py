import pandas as pd
import sqlite3
from config import DB_PATH


def load_data(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df


def get_comment_activity_per_person() -> pd.DataFrame:
    """
    Who is commenting the most.
    Shows team engagement and communication.
    """
    return load_data("""
        SELECT
            author_display                          AS person,
            COUNT(*)                                AS total_comments,
            COUNT(DISTINCT issue_key)               AS stories_commented_on,
            MIN(SUBSTR(created, 1, 10))             AS first_comment,
            MAX(SUBSTR(created, 1, 10))             AS last_comment
        FROM dim_comments
        WHERE author_display IS NOT NULL
        GROUP BY author_display
        ORDER BY total_comments DESC
    """)


def get_most_discussed_stories() -> pd.DataFrame:
    """
    Stories with the most comments.
    High comment count indicates confusion, blockers or complexity.
    """
    return load_data("""
        SELECT
            c.issue_key,
            f.summary,
            f.status,
            f.assignee_display,
            f.story_points,
            f.sprint_name,
            COUNT(*)                                AS comment_count
        FROM dim_comments c
        LEFT JOIN fact_issues f ON c.issue_key = f.key
        GROUP BY c.issue_key
        ORDER BY comment_count DESC
        LIMIT 15
    """)


def get_comment_timeline() -> pd.DataFrame:
    """
    Number of comments per day over time.
    Shows team activity and communication patterns.
    """
    return load_data("""
        SELECT
            SUBSTR(created, 1, 10)                  AS comment_date,
            COUNT(*)                                AS comment_count
        FROM dim_comments
        WHERE created IS NOT NULL
        GROUP BY comment_date
        ORDER BY comment_date ASC
    """)


def get_stories_with_no_comments() -> pd.DataFrame:
    """
    Active sprint stories with zero comments.
    These may be forgotten or have unclear progress.
    """
    return load_data("""
        SELECT
            f.key,
            f.summary,
            f.status,
            f.priority,
            f.assignee_display,
            f.story_points,
            CAST(
                JULIANDAY('now') -
                JULIANDAY(SUBSTR(f.created, 1, 19))
            AS INTEGER)                             AS age_days
        FROM fact_issues f
        LEFT JOIN dim_comments c ON f.key = c.issue_key
        WHERE c.issue_key IS NULL
          AND f.sprint_state = 'ACTIVE'
          AND f.status NOT IN ('Done', 'Won''t be done')
        ORDER BY age_days DESC
    """)


def get_stale_stories_vs_comments() -> pd.DataFrame:
    """
    Cross check stale stories against comment activity.
    Stories that are stale AND have no recent comments
    are the strongest risk indicators.
    """
    return load_data("""
        SELECT
            f.key,
            f.summary,
            f.status,
            f.assignee_display,
            f.story_points,
            CAST(
                JULIANDAY('now') -
                JULIANDAY(SUBSTR(f.updated, 1, 19))
            AS INTEGER)                             AS days_stale,
            COUNT(c.comment_id)                     AS total_comments,
            MAX(SUBSTR(c.created, 1, 10))           AS last_comment_date,
            CAST(
                JULIANDAY('now') -
                JULIANDAY(MAX(SUBSTR(c.created, 1, 10)))
            AS INTEGER)                             AS days_since_last_comment
        FROM fact_issues f
        LEFT JOIN dim_comments c ON f.key = c.issue_key
        WHERE f.sprint_state = 'ACTIVE'
          AND f.status NOT IN ('Done', 'Won''t be done')
        GROUP BY f.key
        ORDER BY days_stale DESC
    """)