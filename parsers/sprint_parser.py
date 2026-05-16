import re

def parse_sprint_string(sprint_str: str) -> dict:
    """
    Parses raw Jira sprint string:
    com.atlassian.greenhopper...Sprint@xxx[id=13738,name=Project Sprint 16_2026,state=ACTIVE,...]
    """
    def extract(field):
        match = re.search(rf'{field}=([^,\]]+)', sprint_str)
        return match.group(1).strip() if match else None

    # Goal can contain commas so needs special handling
    goal_match = re.search(r'goal=(.*?),id=', sprint_str)

    return {
        "sprint_id"     : extract("id"),
        "name"          : extract("name"),
        "state"         : extract("state"),
        "start_date"    : extract("startDate"),
        "end_date"      : extract("endDate"),
        "complete_date" : extract("completeDate"),
        "goal"          : goal_match.group(1).strip() if goal_match else None,
        "rapid_view_id" : extract("rapidViewId"),
    }

def parse_sprint_list(sprint_list: list) -> list:
    if not sprint_list:
        return []
    return [parse_sprint_string(s) for s in sprint_list]

def get_latest_sprint(sprint_list: list) -> dict:
    """
    Returns most relevant sprint:
    Priority order: ACTIVE > FUTURE > CLOSED
    """
    if not sprint_list:
        return {}
    parsed   = parse_sprint_list(sprint_list)
    priority = {"ACTIVE": 0, "FUTURE": 1, "CLOSED": 2}
    sorted_  = sorted(
        parsed,
        key=lambda s: priority.get(s.get("state", "CLOSED"), 99)
    )
    return sorted_[0]