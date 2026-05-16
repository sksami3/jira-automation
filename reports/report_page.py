import os
import sys
sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
))

import base64
from datetime import datetime

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html, Input, Output, State, callback

from reports.pdf_generator import get_users, generate_pdf

# ── Month options ─────────────────────────────────────────────
MONTHS = [
    {"label": "January",   "value": 1},
    {"label": "February",  "value": 2},
    {"label": "March",     "value": 3},
    {"label": "April",     "value": 4},
    {"label": "May",       "value": 5},
    {"label": "June",      "value": 6},
    {"label": "July",      "value": 7},
    {"label": "August",    "value": 8},
    {"label": "September", "value": 9},
    {"label": "October",   "value": 10},
    {"label": "November",  "value": 11},
    {"label": "December",  "value": 12},
]

YEARS = [
    {"label": str(y), "value": y}
    for y in range(2024, datetime.now().year + 1)
]


def create_report_layout():
    users = get_users()

    return dbc.Container([

        # ── Header ────────────────────────────────────────────
        dbc.Row([
            dbc.Col([
                html.H3("📄 Monthly Effort Report",
                        className="text-white mb-0"),
                html.P(
                    "Generate a PDF report showing "
                    "hours logged per story for a team member.",
                    className="text-white-50 mb-0 small"
                ),
            ])
        ], className="bg-dark p-4 mb-4 rounded"),

        # ── Controls ──────────────────────────────────────────
        dbc.Card([
            dbc.CardBody([
                dbc.Row([

                    # Person selector
                    dbc.Col([
                        html.Label("👤 Select Person",
                                   className="text-white fw-bold mb-1"),
                        dcc.Dropdown(
                            id           = "report-person-dropdown",
                            options      = [
                                {"label": u, "value": u}
                                for u in users
                            ],
                            placeholder  = "Select a team member...",
                            clearable    = True,
                            searchable   = True,
                            style        = {"color": "#000"},
                        ),
                    ], width=5),

                    # Month selector
                    dbc.Col([
                        html.Label("📅 Month",
                                   className="text-white fw-bold mb-1"),
                        dcc.Dropdown(
                            id        = "report-month-dropdown",
                            options   = MONTHS,
                            value     = datetime.now().month,
                            clearable = False,
                            style     = {"color": "#000"},
                        ),
                    ], width=3),

                    # Year selector
                    dbc.Col([
                        html.Label("📅 Year",
                                   className="text-white fw-bold mb-1"),
                        dcc.Dropdown(
                            id        = "report-year-dropdown",
                            options   = YEARS,
                            value     = datetime.now().year,
                            clearable = False,
                            style     = {"color": "#000"},
                        ),
                    ], width=2),

                    # Generate button
                    dbc.Col([
                        html.Label("\u00a0",
                                   className="text-white fw-bold mb-1 d-block"),
                        dbc.Button(
                            "⬇ Generate PDF",
                            id        = "generate-report-btn",
                            color     = "primary",
                            className = "w-100",
                            n_clicks  = 0,
                        ),
                    ], width=2),

                ], className="align-items-end"),
            ])
        ], color="dark", className="mb-4"),

        # ── Status message ────────────────────────────────────
        html.Div(id="report-status", className="mb-3"),

        # ── Download component ────────────────────────────────
        dcc.Download(id="report-download"),

        # ── Preview panel ─────────────────────────────────────
        dbc.Card([
            dbc.CardBody([
                html.H5("Preview",
                        className="text-white mb-3"),
                html.Div(
                    id        = "report-preview",
                    className = "text-white-50 text-center p-4",
                    children  = [
                        html.P("Select a person, month and year "
                               "then click Generate PDF.")
                    ]
                ),
            ])
        ], color="dark"),

    ], fluid=True)


# ════════════════════════════════════════════════════════════════
# CALLBACK
# ════════════════════════════════════════════════════════════════

def register_report_callbacks(app):

    @app.callback(
        Output("report-download", "data"),
        Output("report-status",   "children"),
        Output("report-preview",  "children"),
        Input("generate-report-btn", "n_clicks"),
        State("report-person-dropdown", "value"),
        State("report-month-dropdown",  "value"),
        State("report-year-dropdown",   "value"),
        prevent_initial_call = True,
    )
    def generate_report(n_clicks, person, month, year):
        # ── Validation ────────────────────────────────────────
        if not person:
            return (
                dash.no_update,
                dbc.Alert(
                    "⚠️ Please select a team member.",
                    color       = "warning",
                    dismissable = True,
                ),
                dash.no_update,
            )

        if not month or not year:
            return (
                dash.no_update,
                dbc.Alert(
                    "⚠️ Please select a month and year.",
                    color       = "warning",
                    dismissable = True,
                ),
                dash.no_update,
            )

        try:
            # ── Generate PDF ──────────────────────────────────
            filepath = generate_pdf(
                person = person,
                month  = int(month),
                year   = int(year),
            )

            month_name = datetime(int(year), int(month), 1
                                  ).strftime("%B")

            # ── Success status ────────────────────────────────
            status = dbc.Alert(
                [
                    html.Strong("✅ Report generated! "),
                    f"{person} — {month_name} {year}",
                ],
                color       = "success",
                dismissable = True,
            )

            # ── Preview summary ───────────────────────────────
            from reports.pdf_generator import (
                get_monthly_report_data,
                get_story_summary,
            )
            df      = get_monthly_report_data(person, month, year)
            summary = get_story_summary(df)

            if df.empty:
                preview = dbc.Alert(
                    f"No work logged for {person} "
                    f"in {month_name} {year}.",
                    color = "warning",
                )
            else:
                total_hours   = round(df["hours"].sum(), 1)
                total_stories = df["issue_key"].nunique()
                working_days  = df["work_date"].nunique()

                preview = html.Div([

                    # KPI mini cards
                    dbc.Row([
                        dbc.Col(dbc.Card([
                            dbc.CardBody([
                                html.H4(f"{total_hours}h",
                                        className="text-success mb-0"),
                                html.Small("Total Hours",
                                           className="text-muted"),
                            ])
                        ], color="dark", outline=True)),

                        dbc.Col(dbc.Card([
                            dbc.CardBody([
                                html.H4(str(total_stories),
                                        className="text-info mb-0"),
                                html.Small("Stories",
                                           className="text-muted"),
                            ])
                        ], color="dark", outline=True)),

                        dbc.Col(dbc.Card([
                            dbc.CardBody([
                                html.H4(str(working_days),
                                        className="text-warning mb-0"),
                                html.Small("Days Active",
                                           className="text-muted"),
                            ])
                        ], color="dark", outline=True)),
                    ], className="mb-3"),

                    # Story breakdown table
                    html.H6("Stories Worked On",
                            className="text-white mt-3 mb-2"),
                    dbc.Table([
                        html.Thead(html.Tr([
                            html.Th("Issue Key"),
                            html.Th("Summary"),
                            html.Th("Status"),
                            html.Th("Story Points"),
                            html.Th("Hours"),
                        ])),
                        html.Tbody([
                            html.Tr([
                                html.Td(row["issue_key"]),
                                html.Td(str(row["summary"])[:60]),
                                html.Td(row["status"]),
                                html.Td(str(row["story_points"] or "—")),
                                html.Td(f"{row['total_hours']}h"),
                            ])
                            for _, row in summary.iterrows()
                        ])
                    ], striped=True, bordered=True,    # ← dark=True removed
                       size="sm", className="text-white"),
                ])

            # ── Trigger download ──────────────────────────────
            return (
                dcc.send_file(filepath),
                status,
                preview,
            )

        except Exception as e:
            return (
                dash.no_update,
                dbc.Alert(
                    f"❌ Error generating report: {str(e)}",
                    color       = "danger",
                    dismissable = True,
                ),
                dash.no_update,
            )