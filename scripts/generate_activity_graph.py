#!/usr/bin/env python3
"""Generate a self-contained GitHub contribution calendar SVG for the profile README."""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
import xml.sax.saxutils as xml

USERNAME = "BrainEno"
OUTPUT = "assets/github-activity.svg"
API_URL = "https://api.github.com/graphql"


def fetch_calendar() -> dict:
    token = os.environ["GITHUB_TOKEN"]
    today = dt.datetime.now(dt.timezone.utc).date()
    start = today - dt.timedelta(days=364)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays { contributionCount date }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({
        "query": query,
        "variables": {
            "login": USERNAME,
            "from": dt.datetime.combine(start, dt.time.min, dt.timezone.utc).isoformat(),
            "to": dt.datetime.combine(today, dt.time.max, dt.timezone.utc).isoformat(),
        },
    }).encode()
    request = urllib.request.Request(
        API_URL, data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "User-Agent": "BrainEno-profile-activity-graph",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {result['errors']}")
    user = result.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user not found: {USERNAME}")
    return user["contributionsCollection"]["contributionCalendar"]


def render(calendar: dict) -> str:
    weeks = calendar["weeks"]
    total = calendar["totalContributions"]
    cell, gap = 11, 4
    left, top = 42, 42
    width = left + len(weeks) * (cell + gap) + 12
    height = 148
    colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

    def level(count: int) -> int:
        if count == 0: return 0
        if count <= 2: return 1
        if count <= 5: return 2
        if count <= 9: return 3
        return 4

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">GitHub contribution activity for BrainEno</title>',
        f'<desc id="desc">{total} contributions in the last 12 months. Updated automatically from GitHub.</desc>',
        '<rect width="100%" height="100%" rx="8" fill="#0d1117"/>',
        f'<text x="{left}" y="22" fill="#e6edf3" font-family="Segoe UI,Arial,sans-serif" font-size="13" font-weight="600">{total:,} contributions in the last year</text>',
    ]

    month_seen = set()
    for wi, week in enumerate(weeks):
        x = left + wi * (cell + gap)
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            y = top + ((date.weekday() + 1) % 7) * (cell + gap)
            count = day["contributionCount"]
            color = colors[level(count)]
            title = xml.escape(f"{count} contributions on {date.isoformat()}")
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{color}"><title>{title}</title></rect>'
            )
            if date.day <= 7:
                key = (date.year, date.month)
                if key not in month_seen:
                    month_seen.add(key)
                    parts.append(
                        f'<text x="{x}" y="36" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="10">{date.strftime("%b")}</text>'
                    )

    for weekday, label in [(0, "Sun"), (2, "Tue"), (4, "Thu")]:
        y = top + weekday * (cell + gap) + 9
        parts.append(f'<text x="4" y="{y}" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="9">{label}</text>')

    legend_x = width - 150
    parts.append(f'<text x="{legend_x - 34}" y="{height - 8}" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="9">Less</text>')
    for i, color in enumerate(colors):
        parts.append(f'<rect x="{legend_x + i * 15}" y="{height - 17}" width="10" height="10" rx="2" fill="{color}"/>')
    parts.append(f'<text x="{legend_x + 83}" y="{height - 8}" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="9">More</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    calendar = fetch_calendar()
    svg = render(calendar)
    with open(OUTPUT, "w", encoding="utf-8") as file:
        file.write(svg)
    print(f"Updated {OUTPUT}: {calendar['totalContributions']} contributions")
