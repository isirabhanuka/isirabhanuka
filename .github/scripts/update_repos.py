import json
import os
import urllib.request
from datetime import datetime

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "isirabhanuka")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = "README.md"
START_MARKER = "<!-- REPOS:START -->"
END_MARKER = "<!-- REPOS:END -->"


def fetch_repos() -> list[dict]:
    """Fetch public non-archived repositories owned by or collaborated on by the user."""
    url = f"https://api.github.com/users/{USERNAME}/repos?type=all&sort=updated&per_page=100"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "update-repos-action"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    filtered = [
        r
        for r in repos
        if not r.get("private")
        and not r.get("archived")
        and r.get("name", "").lower() != USERNAME.lower()
    ]
    return filtered


def format_table(repos: list[dict]) -> str:
    """Render repositories as a clean Markdown table."""
    if not repos:
        return "_No public repositories yet — stay tuned!_"

    lines = [
        "| Repository | Description | Language | Updated |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in repos:
        name = r["name"]
        url = r["html_url"]
        lang = r.get("language") or "General"
        raw_desc = (r.get("description") or "").replace("|", "\\|").replace("\n", " ").strip()
        if raw_desc:
            desc = raw_desc
        elif r.get("topics"):
            desc = "Topics: " + ", ".join(r["topics"][:4])
        elif r.get("language"):
            desc = f"{lang} project"
        else:
            desc = "Practice / coursework repository"
        updated = datetime.strptime(r["pushed_at"], "%Y-%m-%dT%H:%M:%SZ").strftime("%b %d, %Y")
        lines.append(f"| [{name}]({url}) | {desc} | {lang} | {updated} |")
    return "\n".join(lines)


def update_readme(table_md: str) -> bool:
    """Replace the REPOS marker block in README.md. Returns True if content changed."""
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if START_MARKER not in content or END_MARKER not in content:
        raise ValueError(f"Markers {START_MARKER} / {END_MARKER} not found in {README_PATH}")

    before = content.split(START_MARKER)[0]
    after = content.split(END_MARKER)[1]
    new_content = f"{before}{START_MARKER}\n{table_md}\n{END_MARKER}{after}"

    if new_content == content:
        return False

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(new_content)
    return True


if __name__ == "__main__":
    repos = fetch_repos()
    table = format_table(repos)
    changed = update_readme(table)
    print(f"Found {len(repos)} repositories. README updated: {changed}")
