# Jira Analytics Dashboard - Documentation

## Project Information

**Project:** Jira Automation  
**Team:** ORG  
**Database:** `jira.db` (SQLite)  
**Created By:** Samiur Rahman
**Dashboard:** Plotly Dash (runs at `http://127.0.0.1:8050`)

---

# TABLE OF CONTENTS

1. Project Overview  
2. Project Structure  
3. How to Run  
4. Database Tables  
5. Dashboard Tabs  
6. Risk Scoring  
7. Flow Analysis  
8. Time Tracking  
9. Useful SQL Queries  
10. Dependencies and Configuration  

---

# 1. PROJECT OVERVIEW

The Jira Analytics Dashboard is a locally hosted web application that extracts data from the ORG Jira instance, stores it in a local SQLite database, and visualizes it through an interactive dashboard.

The tool is designed to help the team monitor sprint progress, team workload, story health, delivery flow, and risk across all active and historical sprints.

The system is split into two independent parts:

- The ETL Pipeline reads data from Jira REST API and writes it to `jira.db`.
- The Dashboard reads from `jira.db` and serves an interactive web application.

---

# 2. PROJECT STRUCTURE

```text
jira_etl/
 .env
 .gitignore
 requirements.txt
 config.py
 field_mapper.py
 jira_client.py
 main.py

 parsers/
    __init__.py
    sprint_parser.py

 extractors/
    __init__.py
    issues.py
    issue_details.py

 loaders/
    __init__.py
    db_loader.py

 analytics/
    __init__.py
    sprint_analytics.py
    team_analytics.py
    story_health.py
    flow_analytics.py
    risk_dashboard.py

 dashboard/
    __init__.py
    app.py
    layout.py

 jira.db
 field_map.json
```

---

# 3. HOW TO RUN

## Step 1 - Run the ETL

```bash
python main.py
```

## Step 2 - Run the Dashboard

```bash
python -m dashboard.app
```

## Step 3 - Open Browser

```text
http://127.0.0.1:8050
```

---

# Repository hygiene

Before committing or pushing the repository, remove any generated or binary artifacts (PDF reports, local logos, the local SQLite DB) so sensitive or large files are not accidentally committed.

Recommended local cleanup commands (run from repo root):

PowerShell (Windows):
```powershell
# remove generated PDFs
Remove-Item -Path .\reports\output\*.pdf -Force -ErrorAction SilentlyContinue
# remove common logos
Remove-Item -Path .\reports\org_logo.png -Force -ErrorAction SilentlyContinue
Remove-Item -Path .\reports\*logo*.png -Force -ErrorAction SilentlyContinue
# remove local DB (if you keep a local copy)
Remove-Item -Path .\jira.db -Force -ErrorAction SilentlyContinue
```

Bash (macOS / Linux / Git Bash):
```bash
# remove generated PDFs
rm -f reports/output/*.pdf
# remove common logos
rm -f reports/org_logo.png
rm -f reports/*logo*.png
# remove local DB
rm -f jira.db
```

Notes:
- The repository already includes `.gitignore` entries for `jira.db` and `reports/output/` to prevent accidental commits. Double-check `.gitignore` before committing.
- If you prefer an automated cleanup helper, I can add a small cross-platform Python script (e.g. `scripts/clean_reports.py`) or a git pre-commit hook to run these checks.


# 4. DATABASE TABLES

## Table Overview

| Table | Type | Description |
|---|---|---|
| fact_issues | Fact | Core story data |
| dim_sprints | Dimension | Sprint metadata |
| dim_users | Dimension | Team members |
| dim_issue_links | Dimension | Issue relationships |
| dim_changelog | Dimension | Field change history |
| dim_comments | Dimension | Issue comments |
| dim_worklogs | Dimension | Time tracking logs |

---

# 5. DASHBOARD TABS

## Sprint Tab

- KPI cards
- Sprint velocity
- Active sprint stories
- Status distribution

## Team Tab

- Workload analysis
- Hours logged
- Logging delay analysis
- Time spent per issue

## Story Health Tab

- Story status overview
- Priority distribution
- Oldest stories
- Missing estimates

## Flow and Bottlenecks Tab

- Cycle time analysis
- Status transition flow
- Sankey visualization
- Rework indicators

## Risk Tab

- Risk scoring
- Risk distribution
- Risk register table

---

# 6. RISK SCORING

Each open story in the active sprint receives a risk score from 0 to 5.

## Risk Conditions

| Condition | Trigger |
|---|---|
| No estimate | `story_points IS NULL` |
| No time logged | `hours_logged = 0` |
| Stale story | `days_since_update > 5` |
| Old story | `age_days > 90` |
| High priority | Priority = Highest or High |

## Risk Levels

| Score | Level |
|---|---|
| 0-1 | Low |
| 2-3 | Medium |
| 4-5 | High |

---

# 7. FLOW ANALYSIS

## Cycle Time Formula

```text
cycle_days = (finished_at - started_at) / 86400
```

Cycle time measures how long a story takes from entering In Progress until reaching Done.

## Backwards Transitions

Examples:

- Done → In Progress
- In Progress → Backlog
- Selected for Development → Backlog

These transitions indicate rework or process instability.

---

# 8. TIME TRACKING

## Important Timestamps

| Column | Meaning |
|---|---|
| started | When work was actually done |
| created | When worklog was created |
| updated | When worklog was edited |

## Logging Delay Formula

```sql
delay_days = JULIANDAY(created) - JULIANDAY(started)
```

## Time Conversion

```text
1 hour = 3600 seconds
1 working day = 28800 seconds
```

---

# 9. USEFUL SQL QUERIES

## Active Sprint Stories Without Estimate

```sql
SELECT key, summary, status, assignee_display
FROM fact_issues
WHERE sprint_state = 'ACTIVE'
  AND story_points IS NULL
  AND status NOT IN ('Done', 'Won''t be done')
ORDER BY priority;
```

## Sprint Velocity

```sql
SELECT
    sprint_name,
    COUNT(*) AS total_stories,
    SUM(story_points) AS committed,
    SUM(CASE WHEN status = 'Done'
        THEN story_points ELSE 0 END) AS completed
FROM fact_issues
WHERE sprint_state = 'CLOSED'
   AND sprint_name LIKE '%Sprint%'
GROUP BY sprint_name
ORDER BY sprint_id;
```

## Cycle Time Per Story

```sql
SELECT
    issue_key,
    MIN(CASE WHEN to_value = 'In progress'
        THEN changed_at END) AS started_at,
    MAX(CASE WHEN to_value = 'Done'
        THEN changed_at END) AS finished_at
FROM dim_changelog
WHERE field_name = 'status'
GROUP BY issue_key
HAVING started_at IS NOT NULL
   AND finished_at IS NOT NULL;
```

## Total Hours Logged Per Person

```sql
SELECT
    author_display,
    COUNT(*) AS log_entries,
    ROUND(SUM(time_spent_seconds) / 3600.0, 1) AS total_hours
FROM dim_worklogs
GROUP BY author_display
ORDER BY total_hours DESC;
```

## Status Transition Frequency

```sql
SELECT
    from_value AS from_status,
    to_value AS to_status,
    COUNT(*) AS times
FROM dim_changelog
WHERE field_name = 'status'
GROUP BY from_value, to_value
ORDER BY times DESC;
```

---

# 10. DEPENDENCIES AND CONFIGURATION

## Required Packages

```text
dash==2.16.0
dash-bootstrap-components==1.5.0
plotly==5.20.0
pandas==2.2.0
requests==2.31.0
python-dotenv==1.0.0
```

## Install Dependencies

```bash
pip install dash dash-bootstrap-components plotly pandas requests python-dotenv
```

## Configuration

Configuration values are read from environment variables. For local development you can copy `.env.example` to `.env` and fill in values.

Default keys (you can override by setting the corresponding env var):

```python
# JIRA_BASE_URL defaults to https://jira.devops.org.com
# JIRA_PAT must be set (no default)
# PROJECT_KEY defaults to PROJECT
# BOARD_ID defaults to 2503
# DB_PATH defaults to jira.db

JIRA_BASE_URL = os.getenv("JIRA_BASE_URL", "https://jira.devops.org.com")
JIRA_PAT = os.getenv("JIRA_PAT")
# PROJECT_KEY = os.getenv("PROJECT_KEY", "PROJECT")
BOARD_ID = int(os.getenv("BOARD_ID", "2503"))
# DB_PATH = os.getenv("DB_PATH", "jira.db")
```

Environment file

1. Copy the example file:

```text
cp .env.example .env
```

2. Edit `.env` and set `JIRA_PAT` (and any overrides you need).

Security note: do not commit your `.env` file. This repository includes a `.env.example` to document variables; `.env` is ignored by `.gitignore`.


---

# Detailed explaination

# SPRINT TAB

## KPI Cards (the three numbers at the top)

These are not graphs but three simple numbers that give you a quick health check of the sprint at a glance.

The first card shows how many stories are done out of the total. For example 8 out of 20 means 8 stories have been completed so far in this sprint.

The second card shows the sprint completion percentage. This is just the first number converted to a percentage. If 8 out of 20 are done then the sprint is 40 percent complete.

The third card shows how many stories in the sprint have no story point estimate. This is a warning indicator. If a story has no estimate the team does not know how big it is and it cannot be counted in velocity.

## Active Sprint Stories by Status - Pie Chart

This is a donut shaped pie chart. Each slice represents a status like Done, In Progress, Backlog or Selected for Development. The bigger the slice the more stories are in that status.

### What to look for

You want the Done slice to be as large as possible by the end of the sprint. If most stories are still in Backlog near the end of the sprint that is a warning sign that the team will not finish everything.

## Sprint Velocity - Committed vs Completed Bar Chart

This chart shows every past closed sprint on the horizontal axis and story points on the vertical axis. For each sprint there are two bars side by side.

The blue bar is how many story points the team planned to complete at the start of the sprint. This is called committed points.

The green bar is how many story points the team actually completed by the end of the sprint. This is called completed points.

### What to look for

Ideally the green bar should be close to or equal to the blue bar. If the green bar is consistently much shorter than the blue bar it means the team is over-committing and not finishing what they planned.

Over time this chart shows whether the team is improving at estimating and delivering.

## Active Sprint Stories Table

This is not a chart but a table showing every story in the current sprint with columns for the issue key, title, status, priority, who it is assigned to and how many story points it has.

You can click on any column header to sort the table. You can also type in the filter boxes to search for specific stories.

This is useful when you want to quickly find all stories assigned to one person or all stories that are still in progress.

---

# TEAM TAB

## Story Points per Person - Bar Chart

This chart shows each team member on the horizontal axis and story points on the vertical axis. There are two overlapping bars for each person.

The blue bar shows the total story points assigned to that person in the active sprint.

The green bar shows how many of those points they have already completed.

### What to look for

If someone has a very large blue bar compared to others they may be overloaded.

If someone has a large blue bar but their green bar is very small it means they have a lot assigned but have not finished much yet.

This could mean they are working on complex stories or they may be blocked.

## Total Hours Logged per Person - Bar Chart

This chart shows how many total hours each person has logged across all their worklogs in the database.

The taller the bar the more hours that person has recorded.

### What to look for

This gives you a picture of actual effort regardless of story points.

Someone might have few story points but many hours logged which could mean the work is taking longer than expected.

Someone with zero or very few hours logged may not be tracking their time at all.

## Average Logging Delay per Person - Bar Chart

This chart shows how many days on average each person waits before logging their work in Jira.

The horizontal axis shows each person and the vertical axis shows days of delay.

For example if someone always logs their work the next morning their bar will show 1 day.

If someone logs their work a week later their bar will show 7 days.

### What to look for

A delay of zero or one day is healthy and means the person logs work promptly.

A delay of three or more days is a warning because it means the worklog comments are written from memory and may not accurately reflect what actually happened.

A very high delay means the time tracking data for that person is unreliable.

## Top 15 Issues by Hours Logged - Bar Chart

This chart shows the fifteen stories that have had the most hours logged against them.

The horizontal axis shows the issue key and the vertical axis shows total hours.

### What to look for

Stories with very high hours logged compared to their story point estimate are taking longer than expected.

This can highlight underestimated stories or stories where unexpected complexity or bugs were discovered during development.

Hovering over a bar shows the story title, assignee and story points for more context.

---

# STORY HEALTH TAB

## All Stories by Status - Pie Chart

This is a donut pie chart showing every single story in the database regardless of sprint, split by their current status.

### What to look for

This gives you the big picture of the entire project.

A healthy project should have a large Done slice growing over time.

A large Backlog slice is normal but if In Progress is also very large it may mean too many things are being worked on at the same time.

## Active Sprint Priority Breakdown - Bar Chart

This chart shows how many stories in the active sprint fall into each priority level.

The priorities range from 1 Highest at the top down to 5 Lowest.

Each bar is a different color with red for highest priority and lighter colors for lower priorities.

### What to look for

If most stories in the sprint are high or highest priority it means the sprint is packed with urgent work and there is less room for error.

If there are many highest priority stories it is worth checking whether all of them are truly critical or if some have been over-prioritized.

## Top 15 Oldest Open Stories - Horizontal Bar Chart

This chart shows the fifteen stories that have been open the longest.

The vertical axis shows the issue key and the horizontal axis shows the number of days since the story was created.

The bars are colored from lighter to darker red with darker meaning older.

### What to look for

Stories older than ninety days that are still not done are a concern.

They may have been forgotten, repeatedly deprioritized or blocked by something external.

Stories older than six months with no recent activity should probably be reviewed and either prioritized or closed.

## Unestimated Stories Table

This table lists every open story in the active sprint that has no story point estimate.

Columns include the issue key, title, status, priority and assignee.

### What to look for

Every story in this table is a planning gap.

Before or during a sprint these stories should be estimated in a refinement session.

Without estimates the team cannot accurately plan sprint capacity or measure velocity.

---

# FLOW AND BOTTLENECKS TAB

## Average and Median Hours per Status - Bar Chart

This chart shows every status on the horizontal axis and hours on the vertical axis.

For each status there are two bars.

The blue bar is the average hours stories spend in that status and the red bar is the median.

### Understanding Average vs Median

Imagine ten stories spend two hours each in a status and one story spends one hundred hours.

The average would be inflated to around eleven hours but the median would correctly show two hours.

The median gives you the typical experience and the average shows you if outliers are pulling the number up.

### What to look for

Any status where the average is much higher than the median has outlier stories causing delays there.

This is where the bottleneck is.

For example if stories spend an average of forty hours in Selected for Development it means something is slowing them down before they are picked up for active work.

## Cycle Time Distribution - Histogram

This chart shows how long it takes stories to go from In Progress to Done, measured in days.

The horizontal axis is days and the vertical axis is how many stories took that long.

The chart looks like a mountain shape.

The yellow dashed line shows the median cycle time.

Half of all stories complete faster than this line and half take longer.

### What to look for

A narrow mountain shape centered on a low number of days means the team is consistently fast and predictable.

A wide spread or a long tail stretching to the right means some stories take much longer than others.

Those outliers in the long tail are worth investigating.

Was the story blocked?

Was it poorly estimated?

Was it reassigned multiple times?

## Status Transition Flow - Sankey Diagram

This is a flow diagram that looks like ribbons or streams flowing from left to right.

Each ribbon represents stories moving from one status to another.

The thicker the ribbon the more stories made that transition.

For example a thick ribbon from Backlog to In Progress means many stories moved directly from Backlog to In Progress.

A thin ribbon from Done back to In Progress means a small number of stories were reopened after being marked complete.

### What to look for

The normal healthy flow goes from left to right following the expected sequence.

Any ribbons flowing backwards from right to left represent rework.

A thick backwards ribbon is a sign of a systemic problem such as stories being marked done before they are properly tested.

## Backwards Transitions Table

This table lists every specific instance where a story moved backwards to an earlier status.

Columns show the issue key, what status it moved from, what status it moved to, when it happened and who made the change.

### What to look for

A small number of backwards transitions is normal in any project.

But if the same story appears multiple times it suggests the story has unclear acceptance criteria or recurring problems.

If the same person repeatedly moves stories backwards it may indicate a misunderstanding of when a story should be marked done.

---

# RISK TAB

## Risk Score per Story - Bar Chart

This chart shows every open story in the active sprint on the horizontal axis and its risk score from zero to five on the vertical axis.

The bars are colored green for low risk, yellow for medium risk and red for high risk.

Each story gets points added to its score based on five conditions:

- No estimate
- No time logged
- Not updated recently
- Very old story
- High priority

The more conditions that are true the higher the score and the more attention that story needs.

### What to look for

Any red bar means the story has four or five risk conditions true at the same time.

These stories are at serious risk of not being completed in the sprint and need immediate discussion with the assignee or team lead.

Hovering over a bar shows the full details of the story including title, assignee, hours logged and days since last update.

## Risk Distribution - Pie Chart

This is a simple donut pie chart showing what proportion of active sprint stories fall into each risk level.

- Green = Low risk
- Yellow = Medium risk
- Red = High risk

### What to look for

In a healthy sprint most of the pie should be green.

If a large portion is red or yellow the sprint has significant delivery risk and the team should have a conversation about which stories to focus on and which ones to move to the next sprint before it is too late.

## Risk Register Table

This is the most detailed table in the entire dashboard.

It shows every open story in the active sprint with the following information:

- Issue key
- Title
- Status
- Priority
- Assignee
- Story points
- Hours logged
- Age in days
- Days since last update
- Risk score
- Risk level

This table is sortable and filterable.

You can sort by risk score to see the most at-risk stories first.

You can filter by assignee to see the risk profile of a specific team member.

You can filter by status to see all In Progress stories and check if any of them have not been touched recently.

### What to look for

Start with the red stories and work downward.

For each red story ask three questions:

1. Does it have an estimate?
2. Has anyone worked on it recently?
3. Is there a reason it has been open for so long?

The answers will guide the conversation in the next sprint review or daily standup.

# COMMENTS TAB

## Comment Activity per Person — Grouped Bar Chart

This chart shows every team member on the horizontal axis.

For each person there are two bars side by side.

The blue bar shows the total number of comments that person has posted across all stories.

The green bar shows how many different stories that person has commented on.

### What to look for

A person with a high blue bar but low green bar is commenting a lot but only on a few stories.

This usually means they are deeply involved in a small number of complex issues.

A person with a high green bar is spreading their communication across many stories which is typical for a team lead or scrum master.

A person with very low or zero bars may not be engaging in Jira at all and could be communicating only through Teams or email.

---

## Comment Activity Over Time — Line Chart

This chart shows dates on the horizontal axis and the number of comments posted on each day on the vertical axis.

Each dot is one day and the line connects them to show the trend over time.

### What to look for

Peaks in the line are busy days where the team was very active in Jira.

These often line up with sprint start days, sprint review days or days when a major bug or blocker was discovered.

Flat periods with zero comments usually mean weekends or public holidays.

A sudden drop to zero near the end of the chart may mean the ETL has not been refreshed recently and `python main.py` needs to be run again.

---

## Top 15 Most Discussed Stories — Horizontal Bar Chart

This chart shows the fifteen stories that have received the most comments.

The longer the bar the more comments that story has.

Each bar is labeled with the issue key and the beginning of the story title.

Hovering over a bar shows the full title, assignee, current status and story points.

### What to look for

Stories with very high comment counts are worth investigating.

High comments can mean the story was complex and needed a lot of back and forth discussion.

It can also mean the story was unclear and the team needed many clarifications.

It can also mean the story was blocked and people were giving status updates through comments instead of updating the Jira fields.

A story with only 2 story points but 20 comments is a strong signal that something unusual happened with that story.

---

## Stories With No Comments in Active Sprint — Table

This table lists every open story in the active sprint that has received zero comments since it was created.

Columns show:

- Issue key
- Story title
- Current status
- Priority
- Assignee
- Story points
- Age in days

### What to look for

A story with no comments is not automatically a problem.

Simple and well understood stories may not need any discussion.

However a story that is old, high priority and still has no comments is a concern.

It may mean nobody has looked at it recently or the assignee is making progress but not communicating through Jira at all.

This table is most powerful when used alongside the Risk tab.

If the same story appears in both the risk register and this table it needs immediate follow up.

If the table shows the message:

```text
All active sprint stories have at least one comment
```

### Created By: Samiur Rahman
