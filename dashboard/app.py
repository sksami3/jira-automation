import sys
import os
sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
))

import pandas as pd
import plotly.express       as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from reports.report_page import register_report_callbacks

from dash         import Dash, Input, Output, dash_table, html
from dashboard.layout import create_layout

from analytics.sprint_analytics import (
    get_sprint_velocity,
    get_active_sprint_stories,
    get_active_sprint_summary,
    get_sprint_info,
)
from analytics.team_analytics import (
    get_workload_per_person,
    get_time_logged_per_person,
    get_logging_delay,
    get_time_per_issue,
)
from analytics.story_health import (
    get_unestimated_stories,
    get_story_age,
    get_status_distribution,
    get_priority_distribution,
)
from analytics.flow_analytics import (
    get_avg_time_per_status,
    get_status_transitions,
    get_backwards_transitions,
    get_cycle_time,
)
from analytics.risk_dashboard import get_risk_flags

from analytics.comment_analytics import (
    get_comment_activity_per_person,
    get_most_discussed_stories,
    get_comment_timeline,
    get_stories_with_no_comments,
    get_stale_stories_vs_comments,
)

# ── App init ──────────────────────────────────────────────────────
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    title="Jira Dashboard"
)
app.layout = create_layout()
register_report_callbacks(app)


# ════════════════════════════════════════════════════════════════
# HELPER — reusable table builder
# ════════════════════════════════════════════════════════════════
def make_table(df: pd.DataFrame, id: str) -> dash_table.DataTable:
    return dash_table.DataTable(
        id        = id,
        columns   = [{"name": c.replace("_", " ").title(),
                      "id": c} for c in df.columns],
        data      = df.to_dict("records"),
        page_size = 15,
        sort_action   = "native",
        filter_action = "native",
        style_table   = {"overflowX": "auto"},
        style_header  = {
            "backgroundColor": "#2c2c2c",
            "color"          : "white",
            "fontWeight"     : "bold",
        },
        style_data = {
            "backgroundColor": "#1e1e1e",
            "color"          : "white",
        },
        style_data_conditional = [
            {
                "if"             : {"row_index": "odd"},
                "backgroundColor": "#252525",
            }
        ],
    )


# ════════════════════════════════════════════════════════════════
# CALLBACKS — Tab 1: Sprint
# ════════════════════════════════════════════════════════════════
@app.callback(
    Output("sprint-info-header", "children"),
    Input("sprint-info-header",  "id")
)
def update_sprint_header(_):
    info = get_sprint_info()
    if not info:
        return "No active sprint found"
    return (f"Active: {info.get('name')}  |  "
            f"Ends: {str(info.get('end_date', ''))[:10]}  |  "
            f"Goal: {str(info.get('goal', ''))[:80]}")


@app.callback(
    Output("sprint-status-pie", "figure"),
    Input("sprint-status-pie",  "id")
)
def sprint_status_pie(_):
    df = get_active_sprint_summary()
    if df.empty:
        return go.Figure()
    fig = px.pie(
        df,
        names  = "status",
        values = "story_count",
        title  = "Active Sprint — Stories by Status",
        hole   = 0.4,
        color_discrete_sequence=px.colors.qualitative.Set3,
    )
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
    return fig


@app.callback(
    Output("sprint-velocity-bar", "figure"),
    Input("sprint-velocity-bar",  "id")
)
def sprint_velocity_bar(_):
    df = get_sprint_velocity()
    if df.empty:
        return go.Figure()

    # Shorten sprint names for readability
    # Shorten sprint names by removing the word 'Sprint' and keeping a short identifier
    df["sprint_short"] = df["sprint_name"].str.replace(" Sprint ", " ", regex=False)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name = "Committed Points",
        x    = df["sprint_short"],
        y    = df["committed_points"],
        marker_color = "#636EFA",
    ))
    fig.add_trace(go.Bar(
        name = "Completed Points",
        x    = df["sprint_short"],
        y    = df["completed_points"],
        marker_color = "#00CC96",
    ))
    fig.update_layout(
        title        = "Sprint Velocity — Committed vs Completed",
        barmode      = "group",
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Sprint",
        yaxis_title  = "Story Points",
    )
    return fig


@app.callback(
    Output("active-sprint-table", "children"),
    Input("active-sprint-table",  "id")
)
def active_sprint_table(_):
    df = get_active_sprint_stories()[[
        "key", "summary", "status",
        "priority", "assignee_display", "story_points"
    ]]
    return make_table(df, "sprint-stories-dt")


# ════════════════════════════════════════════════════════════════
# CALLBACKS — Tab 2: Team
# ════════════════════════════════════════════════════════════════
@app.callback(
    Output("workload-bar", "figure"),
    Input("workload-bar",  "id")
)
def workload_bar(_):
    df = get_workload_per_person()
    if df.empty:
        return go.Figure()
    fig = px.bar(
        df,
        x            = "person",
        y            = ["completed_points", "total_points"],
        title        = "Active Sprint — Story Points per Person",
        labels       = {"value": "Points", "variable": "Type"},
        barmode      = "overlay",
        color_discrete_map={
            "total_points"    : "#636EFA",
            "completed_points": "#00CC96",
        },
    )
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "",
    )
    return fig


@app.callback(
    Output("time-logged-bar", "figure"),
    Input("time-logged-bar",  "id")
)
def time_logged_bar(_):
    df = get_time_logged_per_person()
    if df.empty:
        return go.Figure()
    fig = px.bar(
        df,
        x     = "person",
        y     = "total_hours",
        title = "Total Hours Logged per Person",
        color = "total_hours",
        color_continuous_scale = "Teal",
        text  = "total_hours",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "",
        yaxis_title  = "Hours",
        showlegend   = False,
    )
    return fig


@app.callback(
    Output("logging-delay-bar", "figure"),
    Input("logging-delay-bar",  "id")
)
def logging_delay_bar(_):
    df = get_logging_delay()
    if df.empty:
        return go.Figure()
    fig = px.bar(
        df,
        x     = "person",
        y     = "avg_delay_days",
        title = "Avg Logging Delay (days) — Started vs Created",
        color = "avg_delay_days",
        color_continuous_scale = "Reds",
        text  = "avg_delay_days",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "",
        yaxis_title  = "Days",
        showlegend   = False,
    )
    return fig


@app.callback(
    Output("time-per-issue-bar", "figure"),
    Input("time-per-issue-bar",  "id")
)
def time_per_issue_bar(_):
    df = get_time_per_issue().head(15)
    if df.empty:
        return go.Figure()

    df["label"] = df["issue_key"] + " - " + df["summary"].str[:35]

    fig = px.bar(
        df,
        x          = "total_hours",
        y          = "label",
        orientation= "h",
        title      = "Top 15 Issues by Hours Logged",
        color      = "total_hours",
        hover_data = {
            "issue_key"       : True,
            "summary"         : True,
            "assignee_display": True,
            "story_points"    : True,
            "total_hours"     : True,
            "label"           : False,
        },
        color_continuous_scale = "Blues",
        text       = "total_hours",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Hours Logged",
        yaxis_title  = "",
        yaxis        = {"categoryorder": "total ascending"},
        showlegend   = False,
        height       = 500,
        margin       = {"l": 300},
    )
    return fig


# ════════════════════════════════════════════════════════════════
# CALLBACKS — Tab 3: Story Health
# ════════════════════════════════════════════════════════════════
@app.callback(
    Output("status-dist-pie", "figure"),
    Input("status-dist-pie",  "id")
)
def status_dist_pie(_):
    df = get_status_distribution()
    if df.empty:
        return go.Figure()
    fig = px.pie(
        df,
        names  = "status",
        values = "count",
        title  = "All Stories — Status Distribution",
        hole   = 0.4,
        color_discrete_sequence = px.colors.qualitative.Pastel,
    )
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
    return fig


@app.callback(
    Output("priority-dist-bar", "figure"),
    Input("priority-dist-bar",  "id")
)
def priority_dist_bar(_):
    df = get_priority_distribution()
    if df.empty:
        return go.Figure()
    fig = px.bar(
        df,        x     = "priority",
        y     = "count",
        title = "Active Sprint — Priority Breakdown",
        color = "priority",
        color_discrete_map = {
            "1 – Highest": "#FF4444",
            "2 - High"   : "#FF8C00",
            "3 - Medium" : "#FFD700",
            "4 - Low"    : "#90EE90",
            "5 - Lowest" : "#87CEEB",
        },
        text  = "count",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "",
        yaxis_title  = "Count",
        showlegend   = False,
    )
    return fig


@app.callback(
    Output("story-age-bar", "figure"),
    Input("story-age-bar",  "id")
)
def story_age_bar(_):
    df = get_story_age().head(15)
    if df.empty:
        return go.Figure()
    fig = px.bar(
        df,
        x          = "age_days",
        y          = "key",
        orientation= "h",
        title      = "Top 15 Oldest Open Stories (days)",
        color      = "age_days",
        hover_data = ["summary", "status", "assignee_display"],
        color_continuous_scale = "Reds",
    )
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Age (days)",
        yaxis_title  = "",
        showlegend   = False,
    )
    return fig


@app.callback(
    Output("unestimated-table", "children"),
    Input("unestimated-table",  "id")
)
def unestimated_table(_):
    df = get_unestimated_stories()[[
        "key", "summary", "status",
        "priority", "assignee_display"
    ]]
    return make_table(df, "unestimated-dt")


# ════════════════════════════════════════════════════════════════
# CALLBACKS — Tab 4: Flow & Bottlenecks
# ════════════════════════════════════════════════════════════════
@app.callback(
    Output("avg-time-status-bar", "figure"),
    Input("avg-time-status-bar",  "id")
)
def avg_time_status_bar(_):
    df = get_avg_time_per_status()
    if df.empty:
        return go.Figure()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name         = "Avg Hours",
        x            = df["status"],
        y            = df["avg_hours"],
        marker_color = "#636EFA",
        text         = df["avg_hours"],
        textposition = "outside",
    ))
    fig.add_trace(go.Bar(
        name         = "Median Hours",
        x            = df["status"],
        y            = df["median_hours"],
        marker_color = "#EF553B",
        text         = df["median_hours"],
        textposition = "outside",
    ))
    fig.update_layout(
        title        = "Avg & Median Hours per Status",
        barmode      = "group",
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Status",
        yaxis_title  = "Hours",
    )
    return fig


@app.callback(
    Output("cycle-time-hist", "figure"),
    Input("cycle-time-hist",  "id")
)
def cycle_time_hist(_):
    df = get_cycle_time()
    if df.empty:
        return go.Figure()
    fig = px.histogram(
        df,
        x          = "cycle_days",
        nbins      = 20,
        title      = "Cycle Time Distribution (In Progress → Done)",
        labels     = {"cycle_days": "Days"},
        color_discrete_sequence = ["#00CC96"],
    )
    fig.add_vline(
        x           = df["cycle_days"].median(),
        line_dash   = "dash",
        line_color  = "yellow",
        annotation_text  = f"Median: {df['cycle_days'].median():.1f}d",
        annotation_position = "top right",
    )
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Cycle Time (days)",
        yaxis_title  = "Number of Stories",
    )
    return fig


@app.callback(
    Output("transitions-sankey", "figure"),
    Input("transitions-sankey",  "id")
)
def transitions_sankey(_):
    df = get_status_transitions()
    if df.empty:
        return go.Figure()

    # Build unique node list
    all_statuses = list(set(
        df["from_status"].tolist() + df["to_status"].tolist()
    ))
    node_map = {s: i for i, s in enumerate(all_statuses)}

    fig = go.Figure(go.Sankey(
        node = dict(
            label = all_statuses,
            color = "#636EFA",
            pad   = 15,
            thickness = 20,
        ),
        link = dict(
            source = df["from_status"].map(node_map).tolist(),
            target = df["to_status"].map(node_map).tolist(),
            value  = df["transition_count"].tolist(),
            color  = "rgba(99,110,250,0.3)",
        )
    ))
    fig.update_layout(
        title        = "Status Transition Flow",
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        font_size    = 11,
    )
    return fig


@app.callback(
    Output("backwards-table", "children"),
    Input("backwards-table",  "id")
)
def backwards_table(_):
    df = get_backwards_transitions()[[
        "issue_key", "from_status",
        "to_status", "changed_at", "author_display"
    ]]
    return make_table(df, "backwards-dt")


# ════════════════════════════════════════════════════════════════
# CALLBACKS — Tab 5: Risk
# ════════════════════════════════════════════════════════════════
@app.callback(
    Output("risk-score-bar", "figure"),
    Input("risk-score-bar",  "id")
)
def risk_score_bar(_):
    df = get_risk_flags()
    if df.empty:
        return go.Figure()

    color_map = {
        "🔴 High"  : "#FF4444",
        "🟡 Medium": "#FFD700",
        "🟢 Low"   : "#00CC96",
    }

    fig = px.bar(
        df,
        x          = "key",
        y          = "risk_score",
        color      = "risk_level",
        title      = "Risk Score per Story — Active Sprint",
        hover_data = ["summary", "assignee_display",
                      "story_points", "days_since_update"],
        color_discrete_map = color_map,
        text       = "risk_score",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "",
        yaxis_title  = "Risk Score (0-5)",
        legend_title = "Risk Level",
    )
    return fig


@app.callback(
    Output("risk-level-pie", "figure"),
    Input("risk-level-pie",  "id")
)
def risk_level_pie(_):
    df = get_risk_flags()
    if df.empty:
        return go.Figure()

    risk_counts = (df.groupby("risk_level")
                     .size()
                     .reset_index(name="count"))

    color_map = {
        "🔴 High"  : "#FF4444",
        "🟡 Medium": "#FFD700",
        "🟢 Low"   : "#00CC96",
    }

    fig = px.pie(
        risk_counts,
        names  = "risk_level",
        values = "count",
        title  = "Risk Distribution — Active Sprint",
        hole   = 0.4,
        color  = "risk_level",
        color_discrete_map = color_map,
    )
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
    )
    return fig


@app.callback(
    Output("risk-table", "children"),
    Input("risk-table",  "id")
)
def risk_table(_):
    df = get_risk_flags()[[
        "key", "summary", "status", "priority",
        "assignee_display", "story_points",
        "hours_logged", "age_days",
        "days_since_update", "risk_score", "risk_level"
    ]]
    return make_table(df, "risk-dt")


# ════════════════════════════════════════════════════════════════
# KPI CARDS
# ════════════════════════════════════════════════════════════════
@app.callback(
    Output("kpi-cards", "children"),
    Input("kpi-cards",  "id")
)
def kpi_cards(_):
    from analytics.sprint_analytics import get_active_sprint_summary
    import sqlite3
    from config import DB_PATH

    df  = get_active_sprint_summary()

    conn  = sqlite3.connect(DB_PATH)
    total = pd.read_sql(
        "SELECT COUNT(*) AS c FROM fact_issues "
        "WHERE sprint_state='ACTIVE'", conn
    ).iloc[0]["c"]
    done  = pd.read_sql(
        "SELECT COUNT(*) AS c FROM fact_issues "
        "WHERE sprint_state='ACTIVE' AND status='Done'", conn
    ).iloc[0]["c"]
    no_sp = pd.read_sql(
        "SELECT COUNT(*) AS c FROM fact_issues "
        "WHERE sprint_state='ACTIVE' AND story_points IS NULL "
        "AND status NOT IN ('Done','Won''t be done')", conn
    ).iloc[0]["c"]
    conn.close()

    pct = round(done / total * 100) if total > 0 else 0

    return dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4(f"{done}/{total}", className="text-success mb-0"),
                html.Small("Stories Done", className="text-muted"),
            ])
        ], color="dark", outline=True), width=4),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4(f"{pct}%", className="text-info mb-0"),
                html.Small("Sprint Complete", className="text-muted"),
            ])
        ], color="dark", outline=True), width=4),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H4(f"{no_sp}", className="text-warning mb-0"),
                html.Small("No Estimate ⚠️", className="text-muted"),
            ])
        ], color="dark", outline=True), width=4),
    ])

# ════════════════════════════════════════════════════════════════
# CALLBACKS — Tab 6: Comments
# ════════════════════════════════════════════════════════════════

@app.callback(
    Output("comment-activity-bar", "figure"),
    Input("comment-activity-bar",  "id")
)
def comment_activity_bar(_):
    df = get_comment_activity_per_person()
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name         = "Total Comments",
        x            = df["person"],
        y            = df["total_comments"],
        marker_color = "#636EFA",
        text         = df["total_comments"],
        textposition = "outside",
    ))
    fig.add_trace(go.Bar(
        name         = "Stories Commented On",
        x            = df["person"],
        y            = df["stories_commented_on"],
        marker_color = "#00CC96",
        text         = df["stories_commented_on"],
        textposition = "outside",
    ))
    fig.update_layout(
        title        = "Comment Activity per Person",
        barmode      = "group",
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "",
        yaxis_title  = "Count",
    )
    return fig


@app.callback(
    Output("comment-timeline-line", "figure"),
    Input("comment-timeline-line",  "id")
)
def comment_timeline_line(_):
    df = get_comment_timeline()
    if df.empty:
        return go.Figure()

    df["comment_date"] = pd.to_datetime(df["comment_date"])

    fig = px.line(
        df,
        x      = "comment_date",
        y      = "comment_count",
        title  = "Comment Activity Over Time",
        labels = {
            "comment_date" : "Date",
            "comment_count": "Comments",
        },
        markers = True,
    )
    fig.update_traces(line_color="#636EFA")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Date",
        yaxis_title  = "Number of Comments",
    )
    return fig


@app.callback(
    Output("most-discussed-bar", "figure"),
    Input("most-discussed-bar",  "id")
)
def most_discussed_bar(_):
    df = get_most_discussed_stories()
    if df.empty:
        return go.Figure()

    df["label"] = df["issue_key"] + " - " + df["summary"].str[:35]

    fig = px.bar(
        df,
        x          = "comment_count",
        y          = "label",
        orientation= "h",
        title      = "Top 15 Most Discussed Stories",
        color      = "comment_count",
        hover_data = {
            "issue_key"       : True,
            "summary"         : True,
            "assignee_display": True,
            "status"          : True,
            "story_points"    : True,
            "comment_count"   : True,
            "label"           : False,
        },
        color_continuous_scale = "Blues",
        text       = "comment_count",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template     = "plotly_dark",
        paper_bgcolor= "rgba(0,0,0,0)",
        xaxis_title  = "Number of Comments",
        yaxis_title  = "",
        yaxis        = {"categoryorder": "total ascending"},
        showlegend   = False,
        height       = 500,
        margin       = {"l": 300},
    )
    return fig


@app.callback(
    Output("no-comments-table", "children"),
    Input("no-comments-table",  "id")
)
def no_comments_table(_):
    df = get_stories_with_no_comments()[[
        "key", "summary", "status",
        "priority", "assignee_display",
        "story_points", "age_days"
    ]]
    if df.empty:
        return html.P(
            "All active sprint stories have at least one comment.",
            className="text-success mt-2"
        )
    return make_table(df, "no-comments-dt")


@app.callback(
    Output("stale-vs-comments-table", "children"),
    Input("stale-vs-comments-table",  "id")
)
def stale_vs_comments_table(_):
    df = get_stale_stories_vs_comments()[[
        "key", "summary", "status",
        "assignee_display", "story_points",
        "days_stale", "total_comments",
        "last_comment_date", "days_since_last_comment"
    ]]
    if df.empty:
        return html.P(
            "No stale stories found.",
            className="text-success mt-2"
        )
    return make_table(df, "stale-comments-dt")

# ════════════════════════════════════════════════════════════════
# ENTRY POINT
# ════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=True, port=8050)