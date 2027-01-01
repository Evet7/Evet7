"""Draws assets/stats.svg from my public GitHub contribution calendar.

Run by .github/workflows/stats.yml every 6 hours. No dependencies.
Local run: python3 scripts/stats.py Evet7
"""
import re
import sys
import urllib.request

OUT = "assets/stats.svg"


def parse(page):
    """Returns (total, [[count per day] per week]), oldest first.

    Uses the same page my profile shows, so the numbers match. The GraphQL API
    gave a slightly different total. If GitHub changes the page this raises,
    the run fails, and the last good picture stays up.
    """
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    dates = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        day, cell = re.search(r'data-date="([^"]+)"', tag), re.search(r'\bid="([^"]+)"', tag)
        dates[cell.group(1)] = day.group(1)
    counts = {}
    for cell, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', page):
        if cell in dates:
            number = re.match(r"\s*([\d,]+) contribution", text)
            counts[dates[cell]] = int(number.group(1).replace(",", "")) if number else 0
    if not total or len(counts) < 360:
        raise RuntimeError(f"GitHub's contributions page changed: read {len(counts)} days")
    days = [counts[date] for date in sorted(counts)]
    return int(total.group(1).replace(",", "")), [days[i:i + 7] for i in range(0, len(days), 7)]


def fetch(login):
    request = urllib.request.Request(
        f"https://github.com/users/{login}/contributions", headers={"User-Agent": "profile-stats"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode()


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
    svg = render(*parse(fetch(sys.argv[1])))
    with open(OUT, "w") as file:
        file.write(svg)
