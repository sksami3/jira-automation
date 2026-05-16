from dash import dcc, html
import dash_bootstrap_components as dbc
from reports.report_page import create_report_layout


def create_layout():
    return dbc.Container([

        # ── Header ────────────────────────────────────────────
        dbc.Row([
            dbc.Col([
                   html.H2("Jira Dashboard",
                        className="text-white mb-0"),
                html.P(id="sprint-info-header",
                       className="text-white-50 mb-0"),
            ], width=8),
            dbc.Col([
                html.Div(id="kpi-cards")
            ], width=4),
        ], className="bg-dark p-4 mb-4 rounded"),

        # ── Tabs ──────────────────────────────────────────────
        dbc.Tabs([

            # Tab 1 — Sprint
            dbc.Tab(label="🏃 Sprint", children=[
                dbc.Row([
                    dbc.Col(dcc.Graph(id="sprint-status-pie"),   width=5),
                    dbc.Col(dcc.Graph(id="sprint-velocity-bar"), width=7),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col([
                        html.H5("📋 Active Sprint Stories",
                                className="mt-3"),
                        html.Div(id="active-sprint-table")
                    ])
                ])
            ]),

            # Tab 2 — Team
            dbc.Tab(label="👥 Team", children=[
                dbc.Row([
                    dbc.Col(dcc.Graph(id="workload-bar"),      width=6),
                    dbc.Col(dcc.Graph(id="time-logged-bar"),   width=6),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col(dcc.Graph(id="logging-delay-bar"),  width=6),
                    dbc.Col(dcc.Graph(id="time-per-issue-bar"), width=6),
                ], className="mt-3"),
            ]),

            # Tab 3 — Story Health
            dbc.Tab(label="🩺 Story Health", children=[
                dbc.Row([
                    dbc.Col(dcc.Graph(id="status-dist-pie"),   width=5),
                    dbc.Col(dcc.Graph(id="priority-dist-bar"), width=4),
                    dbc.Col(dcc.Graph(id="story-age-bar"),     width=3),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col([
                        html.H5("⚠️ Unestimated Stories in Active Sprint",
                                className="mt-3 text-warning"),
                        html.Div(id="unestimated-table")
                    ])
                ])
            ]),

            # Tab 4 — Flow
            dbc.Tab(label="🔄 Flow & Bottlenecks", children=[
                dbc.Row([
                    dbc.Col(dcc.Graph(id="avg-time-status-bar"), width=6),
                    dbc.Col(dcc.Graph(id="cycle-time-hist"),     width=6),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col(dcc.Graph(id="transitions-sankey"),  width=8),
                    dbc.Col([
                        html.H5("🔙 Backwards Transitions",
                                className="mt-3 text-danger"),
                        html.Div(id="backwards-table")
                    ], width=4),
                ], className="mt-3"),
            ]),

            # Tab 5 — Risk
            dbc.Tab(label="🚨 Risk", children=[
                dbc.Row([
                    dbc.Col(dcc.Graph(id="risk-score-bar"), width=6),
                    dbc.Col(dcc.Graph(id="risk-level-pie"), width=6),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col([
                        html.H5("🔴 Risk Register — Active Sprint",
                                className="mt-3"),
                        html.Div(id="risk-table")
                    ])
                ])
            ]),

            # Tab 6 — Comments
            dbc.Tab(label="💬 Comments", children=[
                dbc.Row([
                    dbc.Col(dcc.Graph(id="comment-activity-bar"),  width=6),
                    dbc.Col(dcc.Graph(id="comment-timeline-line"), width=6),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col(dcc.Graph(id="most-discussed-bar"),    width=6),
                    dbc.Col([
                        html.H5("🔇 Stories With No Comments in Active Sprint",
                                className="mt-3 text-warning"),
                        html.Div(id="no-comments-table")
                    ], width=6),
                ], className="mt-3"),
                dbc.Row([
                    dbc.Col([
                        html.H5("🧊 Stale Stories vs Comment Activity",
                                className="mt-3"),
                        html.Div(id="stale-vs-comments-table")
                    ])
                ], className="mt-3"),
            ]),

            # Tab 7 — Reports
            dbc.Tab(label="📄 Reports", children=[
                create_report_layout()
            ]),

        ], className="mt-2"),          # ← closes dbc.Tabs

        # ── Footer ────────────────────────────────────────────
        html.Hr(),
           html.P("🔄 Data from jira.db  |  ORG Team",
               className="text-muted text-center small"),

    ], fluid=True)                     