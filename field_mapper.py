import json
from jira_client import get

# Fields we care about — mapped by their HUMAN NAME from fields.txt
FIELDS_WE_NEED = [
    "Rank",
    "Epic Link",
    "Epic Name",
    "Sprint",
    "Story Points",
    "Original story points",
    "Team",
    "T-shirt size",
    "Progress (WBSGantt)",
    "Milestone (WBSGantt)",
    "Defect Finding Stage",
    "Parent Link",
]

def build_field_map() -> dict:
    """
    Calls GET /rest/api/2/field and builds:
    { "Story Points": "customfield_10006", "Sprint": "customfield_10005", ... }
    """
    print("\n[Step 0] Fetching field definitions from Jira...")
    all_fields = get("api/2/field")
    field_map  = {f["name"]: f["id"] for f in all_fields}

    print(f"  → Total fields found: {len(field_map)}")
    print("\n  Fields relevant to project:")
    for name in FIELDS_WE_NEED:
        fid = field_map.get(name, "NOT FOUND ⚠️")
        print(f"    {name:<35} → {fid}")

    return field_map

def get_field_id(field_map: dict, name: str) -> str:
    """Safe lookup — raises clear error if field not found."""
    fid = field_map.get(name)
    if not fid:
        raise ValueError(
            f"Field '{name}' not found in Jira!\n"
            f"Available fields: {sorted(field_map.keys())}"
        )
    return fid

def save_field_map(field_map: dict, path: str = "field_map.json"):
    """Save field map to disk so we don't have to re-fetch every run."""
    with open(path, "w") as f:
        json.dump(field_map, f, indent=2)
    print(f"\n  Field map saved to {path}")

def load_field_map(path: str = "field_map.json") -> dict:
    """Load previously saved field map."""
    with open(path, "r") as f:
        return json.load(f)