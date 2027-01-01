"""Draws assets/stats.svg from my public GitHub contribution calendar.

Run by .github/workflows/stats.yml every 6 hours. No dependencies.
Local run: GITHUB_TOKEN=... python3 scripts/stats.py Evet7
"""
import json
import os
import sys
import urllib.request

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""
OUT = "assets/stats.svg"


def fetch_weeks(login, token):
    """Returns (total, [[count per day] per week])."""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    calendar = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in calendar["weeks"]]
    return calendar["totalContributions"], weeks


def longest_streak(days):
    best = run = 0
    for count in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def render(total, weeks):
    days = [count for week in weeks for count in week]
    totals = [sum(week) for week in weeks]
    peak = max(totals) or 1
    facts = [
        (f"{total:,}", "contributions, last year"),
        (f"{sum(1 for d in days if d)}", "active days"),
        (f"{longest_streak(days)}", "days, longest streak"),
        (f"{max(days)}", "on the busiest day"),
    ]
    step = 1192 / len(totals)
    bars = []
    for i, value in enumerate(totals):
        height = max(3, 170 * value / peak)
        color = "#f0b65a" if value == peak else "#8fb4ff"
        bars.append(f'<rect x="{44 + i * step:.1f}" y="{390 - height:.1f}" width="{step - 5:.1f}" '
                    f'height="{height:.1f}" rx="2" fill="{color}"/>')
    text = []
    for i, (number, label) in enumerate(facts):
        x = 44 + i * 298
        text.append(f'<text x="{x}" y="138" font-size="44" font-weight="700" fill="#f4d9b0">{number}</text>'
                    f'<text x="{x}" y="172" font-size="19" fill="#aebbd3">{label}</text>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 430" role="img" '
        'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'DejaVu Sans Mono\',monospace">'
        f'<title>{total:,} GitHub contributions in the last year, by week</title>'
        '<rect width="1280" height="430" fill="#0b1222"/>'
        '<text x="44" y="62" font-size="23" fill="#e8edf7"><tspan fill="#8fb4ff" font-weight="700">evet@backend</tspan>'
        ' <tspan fill="#f0b65a">~</tspan> $ git log --since="1 year ago"</text>'
        + "".join(text) + "".join(bars) + "</svg>\n"
    )


if __name__ == "__main__":
    svg = render(*fetch_weeks(sys.argv[1], os.environ["GITHUB_TOKEN"]))
    with open(OUT, "w") as file:
        file.write(svg)
