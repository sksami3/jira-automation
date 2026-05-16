from jira_client import get_paginated
from parsers.sprint_parser import parse_sprint_list, get_latest_sprint
from config import PROJECT_KEY

def fetch_all_issues(field_map: dict):
    """
    Fetch all project stories.
    Field IDs are resolved dynamically from field_map  never hardcoded.
    """
    # ── Resolve field IDs by name (safe!) ─────────────────────────
    F_RANK            = field_map.get("Rank")
    F_EPIC_LINK       = field_map.get("Epic Link")
    F_EPIC_NAME       = field_map.get("Epic Name")
    F_SPRINT          = field_map.get("Sprint")
    F_STORY_POINTS    = field_map.get("Story Points")
    F_ORIG_SP         = field_map.get("Original story points")
    F_TEAM            = field_map.get("Team")
    F_TSHIRT          = field_map.get("T-shirt size")
    F_PROGRESS        = field_map.get("Progress (WBSGantt)")
    F_MILESTONE       = field_map.get("Milestone (WBSGantt)")
    F_DEFECT_STAGE    = field_map.get("Defect Finding Stage")
    F_PARENT_LINK     = field_map.get("Parent Link")

    fields_to_fetch = ",".join(filter(None, [
        # Standard fields
        "summary", "status", "priority", "assignee", "reporter",
        "created", "updated", "duedate", "timespent", "resolution",
        "resolutiondate", "issuelinks", "subtasks", "labels",
        # Dynamic custom fields
        F_RANK, F_EPIC_LINK, F_EPIC_NAME, F_SPRINT,
        F_STORY_POINTS, F_ORIG_SP, F_TEAM, F_TSHIRT,
        F_PROGRESS, F_MILESTONE, F_DEFECT_STAGE, F_PARENT_LINK,
    ]))

    print(f"\n[Step 1] Fetching all stories for project {PROJECT_KEY}...")
    return get_paginated(
        endpoint   = "api/2/search",
        result_key = "issues",
        params     = {
            "jql"    : (f"project={PROJECT_KEY} "
                        f"ORDER BY created ASC"),
            "fields" : fields_to_fetch,
        }
    ), field_map  # pass field_map through for parsers


# ── Table 1: fact_issues ───────────────────────────────────────────
def parse_issues(issues: list, field_map: dict) -> list:
    F_RANK         = field_map.get("Rank")
    F_EPIC_LINK    = field_map.get("Epic Link")
    F_EPIC_NAME    = field_map.get("Epic Name")
    F_SPRINT       = field_map.get("Sprint")
    F_STORY_POINTS = field_map.get("Story Points")
    F_ORIG_SP      = field_map.get("Original story points")
    F_TEAM         = field_map.get("Team")
    F_TSHIRT       = field_map.get("T-shirt size")
    F_PROGRESS     = field_map.get("Progress (WBSGantt)")
    F_MILESTONE    = field_map.get("Milestone (WBSGantt)")
    F_DEFECT_STAGE = field_map.get("Defect Finding Stage")
    F_PARENT_LINK  = field_map.get("Parent Link")

    rows = []
    for issue in issues:
        f          = issue.get("fields", {})
        sprint_raw = f.get(F_SPRINT) or []
        latest     = get_latest_sprint(sprint_raw)

        rows.append({
            # ── Identity ───────────────────────────────────────────
            "issue_id"              : issue.get("id"),
            "key"                   : issue.get("key"),
            "summary"               : f.get("summary"),
            # ── Status ─────────────────────────────────────────────
            "status"                : (f.get("status")     or {}).get("name"),
            "priority"              : (f.get("priority")   or {}).get("name"),
            "resolution"            : (f.get("resolution") or {}).get("name"),
            "resolution_date"       : f.get("resolutiondate"),
            # ── People ─────────────────────────────────────────────
            "assignee_username"     : (f.get("assignee") or {}).get("name"),
            "assignee_display"      : (f.get("assignee") or {}).get("displayName"),
            "assignee_email"        : (f.get("assignee") or {}).get("emailAddress"),
            "reporter_username"     : (f.get("reporter") or {}).get("name"),
            "reporter_display"      : (f.get("reporter") or {}).get("displayName"),
            "reporter_email"        : (f.get("reporter") or {}).get("emailAddress"),
            # ── Sprint (latest/active) ──────────────────────────────
            "sprint_id"             : latest.get("sprint_id"),
            "sprint_name"           : latest.get("name"),
            "sprint_state"          : latest.get("state"),
            # ── Custom fields (all resolved dynamically) ───────────
            "epic_link"             : f.get(F_EPIC_LINK),
            "epic_name"             : f.get(F_EPIC_NAME),
            "story_points"          : f.get(F_STORY_POINTS),
            "original_story_points" : f.get(F_ORIG_SP),
            "team"                  : (f.get(F_TEAM)         or {}).get("name"),
            "tshirt_size"           : (f.get(F_TSHIRT)       or {}).get("value"),
            "progress_wbs"          : f.get(F_PROGRESS),
            "milestone_wbs"         : (f.get(F_MILESTONE)    or {}).get("value"),
            "defect_finding_stage"  : (f.get(F_DEFECT_STAGE) or {}).get("value"),
            "parent_link"           : f.get(F_PARENT_LINK),
            "rank"                  : f.get(F_RANK),
            # ── Dates & time ───────────────────────────────────────
            "due_date"              : f.get("duedate"),
            "created"               : f.get("created"),
            "updated"               : f.get("updated"),
            "timespent_seconds"     : f.get("timespent"),
            # ── Labels ─────────────────────────────────────────────
            "labels"                : ", ".join(f.get("labels", [])),
        })
    return rows


# ── Table 2: dim_sprints ───────────────────────────────────────────
def parse_sprints(issues: list, field_map: dict) -> list:
    F_SPRINT = field_map.get("Sprint")
    seen = {}
    for issue in issues:
        sprint_raw = issue.get("fields", {}).get(F_SPRINT) or []
        for sprint in parse_sprint_list(sprint_raw):
            sid = sprint.get("sprint_id")
            if sid and sid not in seen:
                seen[sid] = sprint
    return list(seen.values())


# ── Table 3: dim_users ─────────────────────────────────────────────
def parse_users(issues: list) -> list:
    seen = {}
    for issue in issues:
        f = issue.get("fields", {})
        for role in ["assignee", "reporter"]:
            user = f.get(role)
            if user and user.get("name") not in seen:
                seen[user["name"]] = {
                    "username"    : user.get("name"),
                    "display_name": user.get("displayName"),
                    "email"       : user.get("emailAddress"),
                    "jira_key"    : user.get("key"),
                    "active"      : user.get("active"),
                    "timezone"    : user.get("timeZone"),
                }
    return list(seen.values())


# ── Table 4: dim_issue_links ───────────────────────────────────────
def parse_issue_links(issues: list) -> list:
    rows = []
    for issue in issues:
        from_key = issue.get("key")
        for link in issue.get("fields", {}).get("issuelinks", []):
            link_type = link.get("type", {}).get("name")

            if "inwardIssue" in link:
                linked    = link["inwardIssue"]
                direction = "inward"
            elif "outwardIssue" in link:
                linked    = link["outwardIssue"]
                direction = "outward"
            else:
                continue

            rows.append({
                "link_id"         : link.get("id"),
                "from_issue_key"  : from_key,
                "to_issue_key"    : linked.get("key"),
                "to_issue_summary": linked.get("fields", {}).get("summary"),
                "to_issue_status" : linked.get("fields", {}).get(
                                        "status", {}).get("name"),
                "link_type"       : link_type,
                "direction"       : direction,
            })
    return rows