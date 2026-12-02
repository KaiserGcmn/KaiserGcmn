#!/usr/bin/env python3
"""Build the activity cards for the profile README.

    GH_TOKEN=... python3 tools/build.py

Writes assets/activity-dark.svg and assets/activity-light.svg from the
GitHub contribution calendar. .github/workflows/profile.yml runs this
every day. Standard library only.
"""
import json
import os
import urllib.request
from pathlib import Path

LOGIN = "KaiserGcmn"
ASSETS = Path(__file__).resolve().parent.parent / "assets"

# GitHub's own colours, so the card blends into either theme.
THEMES = {
    "dark": {"border": "#3d444d", "text": "#f0f6fc", "muted": "#9198a1"},
    "light": {"border": "#d1d9e0", "text": "#1f2328", "muted": "#59636e"},
}
FONT = ("-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',"
        "Helvetica,Arial,sans-serif")

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { totalCommitContributions
    contributionCalendar { totalContributions weeks { contributionDays {
      contributionCount } } } } } }"""


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY,
                         "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def streaks(counts):
    """Current and longest run of days with contributions."""
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    tail = counts[::-1]
    if tail and not tail[0]:
        tail = tail[1:]  # today may still be empty
    current = 0
    for n in tail:
        if not n:
            break
        current += 1
    return current, longest


def days(n):
    return f"{n} day" if n == 1 else f"{n} days"


def card(stats, theme):
    c = THEMES[theme]
    w, h, pad = 840, 96, 28
    col = (w - 2 * pad) / len(stats)
    cells = []
    for i, (value, label) in enumerate(stats):
        x = pad + i * col
        if i:
            cells.append(f'<path d="M{x - 14},26 V{h - 26}" '
                         f'stroke="{c["border"]}"/>')
        cells.append(
            f'<text x="{x}" y="46" font-size="24" font-weight="600" '
            f'fill="{c["text"]}">{value}</text>'
            f'<text x="{x}" y="68" font-size="13" '
            f'fill="{c["muted"]}">{label}</text>')
    summary = ", ".join(f"{label}: {value}" for value, label in stats)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" '
            f'height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{summary}" font-family="{FONT}">\n'
            f'<title>{summary}</title>\n'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="6" '
            f'fill="none" stroke="{c["border"]}"/>\n'
            + "\n".join(cells) + "\n</svg>\n")


def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN is not set")
    coll = fetch(token)
    cal = coll["contributionCalendar"]
    counts = [d["contributionCount"]
              for wk in cal["weeks"] for d in wk["contributionDays"]]
    current, longest = streaks(counts)
    stats = [(f"{cal['totalContributions']:,}", "Contributions"),
             (f"{coll['totalCommitContributions']:,}", "Commits"),
             (days(current), "Current streak"),
             (days(longest), "Longest streak")]
    ASSETS.mkdir(exist_ok=True)
    for theme in THEMES:
        (ASSETS / f"activity-{theme}.svg").write_text(card(stats, theme))


if __name__ == "__main__":
    main()
