import requests
from config import JIRA_BASE_URL, HEADERS

def get(endpoint: str, params: dict = None):
    url = f"{JIRA_BASE_URL}/rest/{endpoint}"
    response = requests.get(url, headers=HEADERS, params=params)
    response.raise_for_status()
    return response.json()

def get_paginated(endpoint: str, result_key: str,
                  params: dict = None, max_results: int = 50):
    params = params or {}
    params["maxResults"] = max_results
    params["startAt"]    = 0
    all_results = []

    while True:
        data    = get(endpoint, params)
        items   = data.get(result_key, [])
        all_results.extend(items)

        total   = data.get("total", 0)
        fetched = params["startAt"] + len(items)
        print(f"  → Fetched {fetched}/{total}")

        if fetched >= total or not items:
            break
        params["startAt"] = fetched

    return all_results