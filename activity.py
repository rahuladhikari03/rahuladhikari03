"""Build a public repository activity graphic with the Python standard library."""
import json
import os
from datetime import date, datetime, timedelta, timezone
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

OWNER = "rahuladhikari03"


def public_pages(endpoint):
    for page in range(1, 101):
        join = "&" if "?" in endpoint else "?"
        url = f"https://api.github.com/{endpoint}{join}per_page=100&page={page}"
        request = Request(url, headers={"User-Agent": "Himalayan-profile"})
        if token := os.getenv("GH_TOKEN"):
            request.add_header("Authorization", f"Bearer {token}")
        with urlopen(request, timeout=20) as response:
            rows = json.load(response)
        if not isinstance(rows, list):
            raise ValueError("Unexpected GitHub response")
        yield from rows
        if len(rows) < 100:
            return
    raise RuntimeError("Incomplete pagination")


def collect(start):
    repos = [r for r in public_pages(f"users/{OWNER}/repos?type=owner")
             if not r["private"] and not r["fork"]]
    stamps = []
    for repo in repos:
        if not repo["pushed_at"] or repo["pushed_at"][:10] < str(start):
            continue
        path = f'repos/{OWNER}/{repo["name"]}/commits?since={start}T00:00:00Z'
        for c in public_pages(path):
            if (c.get("author") or {}).get("type") == "Bot":
                continue
            stamps.append(c["commit"]["committer"]["date"])
    return stamps, len(repos)


def first_month(end):
    return date(end.year - 2 + (end.month == 12), end.month % 12 + 1, 1)


def render(stamps, repos, end):
    start = first_month(end)
    days = Counter(date.fromisoformat(t[:10]) for t in stamps if str(start) <= t[:10] <= str(end))
    months = Counter()
    best = run = 0
    previous = None
    for day in sorted(days):
        months[day.strftime("%Y-%m")] += days[day]
        run = run + 1 if previous == day - timedelta(days=1) else 1
        best = max(run, best)
        previous = day
    items = [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="294" viewBox="0 0 960 294"><title>Public repository commits from {start} to {end} UTC</title>',
             '<style>text{font-family:Arial,sans-serif;fill:#c6d6e2;font-size:18px}.big{font-weight:bold;fill:white;font-size:36px}@keyframes slide{to{stroke-dashoffset:-1000}}@media(prefers-reduced-motion:no-preference){.trail{animation:slide 12s linear infinite}}</style>',
             '<rect width="960" height="294" rx="18" fill="#091c2b"/>']
    for i, (label, value) in enumerate([("Public repos",repos),("Commits",sum(days.values())),("Active days",len(days)),("Best streak",f"{best} days" if best!=1 else "1 day")]):
        x = 32 + 230*i
        items.append(f'<text class="big" x="{x}" y="53">{value}</text><text x="{x}" y="82">{label}</text>')
    points = []
    for i in range(24):
        y,m = divmod(start.year*12 + start.month-1+i,12)
        month = date(y,m+1,1)
        count = months[month.strftime("%Y-%m")]
        h = 97*count/max(1,max(months.values(),default=0))
        x = 44+38*i
        points.append(f"{x},{213-h:.2f}")
        items.append(f'<rect x="{x-10}" y="{217-h}" width="20" height="{h+3}" rx="3" fill="#28777d"><title>{month:%b %Y} · {count} commits</title></rect>')
        if i%6==0 or i==23:
            items.append(f'<text x="{max(25,min(x-15,858))}" y="249">{month:%b %Y}</text>')
    path = " ".join(points)
    items.extend([f'<polyline points="{path}" fill="none" stroke="#79dfd2" stroke-width="2"/>',f'<polyline points="{path}" class="trail" pathLength="1000" fill="none" stroke="white" stroke-width="4" stroke-dasharray="18 982"/>',f'<text x="30" y="280">Monthly commits · Default branches · Updated {end:%d %b %Y} UTC</text></svg>'])
    return "".join(items)


if __name__ == "__main__":
    today = datetime.now(timezone.utc).date()
    result = render(*collect(first_month(today)), today)
    Path("activity.svg").write_text(result, encoding="utf-8")
