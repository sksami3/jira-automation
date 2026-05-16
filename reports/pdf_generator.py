import os
import sqlite3
import pandas as pd

from datetime                        import datetime
from reportlab.lib                   import colors
from reportlab.lib.pagesizes         import A4
from reportlab.lib.styles            import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units             import cm
from reportlab.platypus              import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable, Image
)
from reportlab.lib.enums             import TA_CENTER, TA_LEFT, TA_RIGHT

from config import DB_PATH

# ── Optional logo path
# Place a logo image inside the reports/ folder and set LOGO_PATH to it,
# e.g. 'org_logo.png'. If the file is missing the generator will use text.
LOGO_PATH = os.path.join(os.path.dirname(__file__), "org_logo.png")


# ════════════════════════════════════════════════════════════════
# DATA FETCH
# ════════════════════════════════════════════════════════════════

def get_users() -> list:
    """
    Returns list of all users who have logged work.
    """
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql("""
        SELECT DISTINCT author_display
        FROM dim_worklogs
        WHERE author_display IS NOT NULL
        ORDER BY author_display ASC
    """, conn)
    conn.close()
    return df["author_display"].tolist()


def get_monthly_report_data(
    person : str,
    month  : int,
    year   : int
) -> pd.DataFrame:
    """
    Fetch all worklogs for a specific person in a specific month/year.
    Joined with fact_issues for story details.
    """
    month_str = str(month).zfill(2)   # 5 → "05"
    year_str  = str(year)             # 2026 → "2026"
    prefix    = f"{year_str}-{month_str}"   # "2026-05"

    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(f"""
        SELECT
            w.worklog_id,
            w.issue_key,
            f.summary,
            f.status,
            f.priority,
            f.story_points,
            f.sprint_name,
            SUBSTR(w.started, 1, 10)                    AS work_date,
            ROUND(w.time_spent_seconds / 3600.0, 2)     AS hours,
            w.comment
        FROM dim_worklogs w
        LEFT JOIN fact_issues f ON w.issue_key = f.key
        WHERE w.author_display      = '{person}'
          AND SUBSTR(w.started, 1, 7) = '{prefix}'
          AND w.time_spent_seconds IS NOT NULL
          AND w.time_spent_seconds > 0
        ORDER BY w.started ASC
    """, conn)
    conn.close()
    return df


def get_story_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Group by story to get total hours per story.
    """
    return (
        df.groupby(["issue_key", "summary", "status",
                    "story_points", "sprint_name"])
          .agg(
              total_hours  = ("hours",      "sum"),
              log_entries  = ("worklog_id", "count"),
          )
          .reset_index()
          .sort_values("total_hours", ascending=False)
          .round({"total_hours": 2})
    )


# ════════════════════════════════════════════════════════════════
# STYLES
# ════════════════════════════════════════════════════════════════

def get_styles():
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "title",
            fontSize    = 20,
            fontName    = "Helvetica-Bold",
            textColor   = colors.HexColor("#003366"),
            spaceAfter  = 6,
            alignment   = TA_LEFT,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            fontSize    = 12,
            fontName    = "Helvetica",
            textColor   = colors.HexColor("#555555"),
            spaceAfter  = 4,
            alignment   = TA_LEFT,
        ),
        "section": ParagraphStyle(
            "section",
            fontSize    = 13,
            fontName    = "Helvetica-Bold",
            textColor   = colors.HexColor("#003366"),
            spaceBefore = 14,
            spaceAfter  = 6,
        ),
        "body": ParagraphStyle(
            "body",
            fontSize    = 9,
            fontName    = "Helvetica",
            textColor   = colors.black,
            spaceAfter  = 3,
        ),
        "footer": ParagraphStyle(
            "footer",
            fontSize    = 8,
            fontName    = "Helvetica",
            textColor   = colors.grey,
            alignment   = TA_CENTER,
        ),
        "comment": ParagraphStyle(
            "comment",
            fontSize    = 8,
            fontName    = "Helvetica-Oblique",
            textColor   = colors.HexColor("#444444"),
            spaceAfter  = 2,
            leftIndent  = 10,
        ),
    }
    return styles


# ════════════════════════════════════════════════════════════════
# TABLE STYLES
# ════════════════════════════════════════════════════════════════

HEADER_TABLE_STYLE = TableStyle([
    ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#003366")),
    ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
    ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE",      (0, 0), (-1, 0), 9),
    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
    ("TOPPADDING",    (0, 0), (-1, 0), 8),
    ("BACKGROUND",    (0, 1), (-1, -1), colors.HexColor("#F5F5F5")),
    ("ROWBACKGROUNDS",(0, 1), (-1, -1),
        [colors.HexColor("#FFFFFF"), colors.HexColor("#EEF2F7")]),
    ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
    ("FONTSIZE",      (0, 1), (-1, -1), 8),
    ("GRID",          (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
    ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ("TOPPADDING",    (0, 1), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
    ("LEFTPADDING",   (0, 0), (-1, -1), 6),
    ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
])

SUMMARY_CARD_STYLE = TableStyle([
    ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#003366")),
    ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
    ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE",      (0, 0), (-1, 0), 9),
    ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
    ("FONTNAME",      (0, 1), (-1, -1), "Helvetica-Bold"),
    ("FONTSIZE",      (0, 1), (-1, -1), 16),
    ("TEXTCOLOR",     (0, 1), (-1, -1), colors.HexColor("#003366")),
    ("BACKGROUND",    (0, 1), (-1, -1), colors.HexColor("#EEF2F7")),
    ("BOX",           (0, 0), (-1, -1), 1,   colors.HexColor("#003366")),
    ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
    ("TOPPADDING",    (0, 0), (-1, -1), 8),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
])


# ════════════════════════════════════════════════════════════════
# PDF BUILDER
# ════════════════════════════════════════════════════════════════

def generate_pdf(
    person    : str,
    month     : int,
    year      : int,
    output_dir: str = "reports/output"
) -> str:
    """
    Generate a monthly effort report PDF for one person.
    Returns the path to the generated PDF file.
    """
    os.makedirs(output_dir, exist_ok=True)

    # ── Fetch data ────────────────────────────────────────────
    df      = get_monthly_report_data(person, month, year)
    summary = get_story_summary(df)

    month_name  = datetime(year, month, 1).strftime("%B")
    safe_person = person.replace(" ", "_").replace(",", "").replace("(", "").replace(")", "")
    filename    = f"Effort_Report_{safe_person}_{month_name}_{year}.pdf"
    filepath    = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize     = A4,
        leftMargin   = 2   * cm,
        rightMargin  = 2   * cm,
        topMargin    = 2.5 * cm,
        bottomMargin = 2   * cm,
    )

    styles  = get_styles()
    story   = []
    W       = A4[0] - 4 * cm      # usable width

    # ── HEADER ────────────────────────────────────────────────
    # Logo + Title side by side
    header_data = [[]]
    # Try to include an image logo; fall back to text if not available
    if os.path.exists(LOGO_PATH):
        try:
            logo = Image(LOGO_PATH, width=4*cm, height=1.5*cm,
                         kind="proportional")
            header_data[0].append(logo)
        except Exception:
            header_data[0].append(
                Paragraph("ORG", ParagraphStyle(
                    "logo_text",
                    fontSize  = 18,
                    fontName  = "Helvetica-Bold",
                    textColor = colors.HexColor("#003366"),
                ))
            )
    else:
        header_data[0].append(
            Paragraph("ORG", ParagraphStyle(
                "logo_text",
                fontSize  = 18,
                fontName  = "Helvetica-Bold",
                textColor = colors.HexColor("#003366"),
            ))
        )

    header_data[0].append(
        Paragraph(
            f"Monthly Effort Report<br/>"
            f"<font size='11' color='#555555'>"
            f"{month_name} {year}</font>",
            ParagraphStyle(
                "header_title",
                fontSize   = 16,
                fontName   = "Helvetica-Bold",
                textColor  = colors.HexColor("#003366"),
                alignment  = TA_RIGHT,
            )
        )
    )

    header_table = Table(
        header_data,
        colWidths = [W * 0.4, W * 0.6]
    )
    header_table.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (1, 0), (1,  0),  "RIGHT"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
    ]))
    story.append(header_table)
    story.append(HRFlowable(
        width      = "100%",
        thickness  = 2,
        color      = colors.HexColor("#003366"),
        spaceAfter = 12,
    ))

    # ── REPORT INFO ───────────────────────────────────────────
    story.append(Paragraph(person, styles["title"]))
    story.append(Paragraph(
        f"Report Period: {month_name} {year}  |  "
        f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}",
        styles["subtitle"]
    ))
    story.append(Spacer(1, 0.4 * cm))

    # ── SUMMARY CARDS ─────────────────────────────────────────
    if df.empty:
        story.append(Paragraph(
            f"No work logged for {person} in {month_name} {year}.",
            styles["body"]
        ))
    else:
        total_hours   = round(df["hours"].sum(), 1)
        total_stories = df["issue_key"].nunique()
        total_logs    = len(df)
        working_days  = df["work_date"].nunique()

        cards_data = [
            ["Total Hours", "Stories Worked On",
             "Log Entries", "Days Active"],
            [
                f"{total_hours}h",
                str(total_stories),
                str(total_logs),
                str(working_days),
            ]
        ]
        cards_table = Table(
            cards_data,
            colWidths = [W / 4] * 4
        )
        cards_table.setStyle(SUMMARY_CARD_STYLE)
        story.append(cards_table)
        story.append(Spacer(1, 0.5 * cm))

        # ── STORY SUMMARY TABLE ───────────────────────────────
        story.append(Paragraph(
            "Stories Summary", styles["section"]
        ))

        sum_data = [[
            "Issue Key", "Summary", "Sprint",
            "Status", "Story Points", "Hours Logged"
        ]]
        for _, row in summary.iterrows():
            sum_data.append([
                row["issue_key"],
                Paragraph(
                    str(row["summary"])[:80],
                    styles["body"]
                ),
                Paragraph(
                    str(row["sprint_name"] or "")[:30],
                    styles["body"]
                ),
                row["status"],
                str(row["story_points"] or "—"),
                f"{row['total_hours']}h",
            ])

        sum_table = Table(
            sum_data,
            colWidths = [
                W * 0.10,  # issue key
                W * 0.25,  # summary
                W * 0.22,  # sprint
                W * 0.20,  # status
                W * 0.12,  # points
                W * 0.13,  # hours
            ]
        )
        sum_table.setStyle(HEADER_TABLE_STYLE)
        story.append(sum_table)
        story.append(Spacer(1, 0.5 * cm))

        # ── DAILY WORK LOG ────────────────────────────────────
        story.append(Paragraph(
            "Daily Work Log", styles["section"]
        ))

        log_data = [[
            "Date", "Issue Key", "Summary",
            "Hours", "Comment"
        ]]
        for _, row in df.iterrows():
            log_data.append([
                row["work_date"],
                row["issue_key"],
                Paragraph(
                    str(row["summary"])[:50],
                    styles["body"]
                ),
                f"{row['hours']}h",
                Paragraph(
                    str(row["comment"] or "")[:120],
                    styles["comment"]
                ),
            ])

        # Totals row
        log_data.append([
            "TOTAL", "", "",
            f"{round(df['hours'].sum(), 1)}h", ""
        ])

        log_table = Table(
            log_data,
            colWidths = [
                W * 0.12,  # date
                W * 0.12,  # issue key
                W * 0.25,  # summary
                W * 0.08,  # hours
                W * 0.43,  # comment
            ]
        )
        log_table.setStyle(HEADER_TABLE_STYLE)

        # Bold totals row
        log_table.setStyle(TableStyle([
            ("FONTNAME",   (0, -1), (-1, -1), "Helvetica-Bold"),
            ("BACKGROUND", (0, -1), (-1, -1),
             colors.HexColor("#003366")),
            ("TEXTCOLOR",  (0, -1), (-1, -1), colors.white),
        ]))
        story.append(log_table)

    # ── FOOTER ────────────────────────────────────────────────
    story.append(Spacer(1, 0.8 * cm))
    story.append(HRFlowable(
        width     = "100%",
        thickness = 0.5,
        color     = colors.grey,
    ))
    story.append(Paragraph(
        "ORG Team  |  "
        "Generated by Jira Analytics Dashboard  |  "
        "Confidential",
        styles["footer"]
    ))

    doc.build(story)
    print(f"  PDF saved: {filepath}")
    return filepath