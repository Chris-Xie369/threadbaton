"""Summarize Weeklog entries for one ISO week."""

import re
from datetime import date


def summarize(entries: list[tuple[date, str, int]], week: str) -> dict:
    if not isinstance(week, str) or not re.fullmatch(r"[0-9]{4}-W[0-9]{2}", week):
        raise ValueError("周格式应为 YYYY-Www")
    target = (int(week[:4]), int(week[6:]))
    date.fromisocalendar(*target, 1)  # Validate even when there are no entries.

    totals = {}
    for day, project, minutes in entries:
        if day.isocalendar()[:2] == target:
            totals[project] = totals.get(project, 0) + minutes

    # Stable sorting retains first appearance within the selected week for ties.
    return {
        "week": week,
        "total_minutes": sum(totals.values()),
        "projects": [
            {"project": name, "minutes": totals[name]}
            for name in sorted(totals, key=totals.get, reverse=True)
        ],
    }
