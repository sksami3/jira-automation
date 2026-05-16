import os

try:
    # Optional: load a local .env file if python-dotenv is available
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    # dotenv is optional; fall back to environment variables
    pass

# Core configuration (set JIRA_PAT in the environment or a .env file)
JIRA_BASE_URL = os.getenv("JIRA_BASE_URL", "https://jira.devops.org.com").rstrip('/')
JIRA_PAT = os.getenv("JIRA_PAT")
# Default project key (override with environment variable)
PROJECT_KEY = os.getenv("PROJECT_KEY", "PROJECT")
# BOARD_ID is numeric in the original config; cast with safe fallback
try:
    BOARD_ID = int(os.getenv("BOARD_ID", "2503"))
except ValueError:
    BOARD_ID = 2503
DB_PATH = os.getenv("DB_PATH", "jira.db")

if not JIRA_PAT:
    raise EnvironmentError(
        "JIRA_PAT is not set. Set the JIRA_PAT environment variable or add it to a .env file."
    )

HEADERS = {
    "Authorization": f"Bearer {JIRA_PAT}",
    "Content-Type": "application/json",
    "X-Atlassian-Token": "no-check",
}