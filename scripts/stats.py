"""Draws the stats cards in assets/stats from the public contribution calendar."""

import html
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

USER = "Edsey-omenda"
JOINED = 2022
OUT = Path(__file__).parent.parent / "assets" / "stats"

# Lines of code in my main projects. Most are private, so these are counted by hand.
LANGUAGES = {"Python": 5899, "JavaScript": 30635, "TypeScript": 85371, "CSS": 9388}

COLORS = {"TypeScript": "#4f8fe0", "JavaScript": "#f1d04b", "Python": "#4db6a0", "CSS": "#a78bfa"}
TEXT, MUTED, PURPLE, GOLD = "#e2e8f0", "#a3aec2", "#9d8bf0", "#ffd166"
FONT = "'Segoe UI',-apple-system,'Helvetica Neue',Arial,sans-serif"


def load_year(year: int) -> dict[date, int]:
    url = f"https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31"
    request = urllib.request.Request(url, headers={"User-Agent": "profile-stats"})
    with urllib.request.urlopen(request, timeout=30) as response:
        page = response.read().decode()
    days = {}
    for cell in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        days[re.search(r'id="([^"]+)"', cell)[1]] = date.fromisoformat(
            re.search(r'data-date="([^"]+)"', cell)[1]
        )
    counts = {}
    for cell_id, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)', page):
        found = re.match(r"([\d,]+) contribution", text.strip())
        if cell_id in days:
            counts[days[cell_id]] = int(found[1].replace(",", "")) if found else 0
    if len(counts) < 28:
        sys.exit(f"GitHub's calendar for {year} could not be read, so the cards stay as they are")
    return {day: count for day, count in counts.items() if day.year == year}


def text(x, y, value, size=14, fill=TEXT, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}">{html.escape(str(value))}</text>'
    )


def save(name, width, height, label, body):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(label)}" '
        f'font-family="{FONT}"><defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{PURPLE}" stop-opacity=".75"/><stop offset="1" stop-color="{PURPLE}" '
        f'stop-opacity=".08"/></linearGradient></defs><rect x=".5" y=".5" width="{width - 1}" '
        f'height="{height - 1}" rx="14" fill="#0f1424" stroke="#332b5c"/>{body}</svg>\n',
        encoding="utf-8",
        newline="\n",
    )


def short(day: date) -> str:
    return f"{day.day} {day:%b %Y}"


def activity(days, today):
    """Contributions in each of the last 12 months, as a smooth hill."""
    months, year, month = [], today.year, today.month
    for _ in range(12):
        months.insert(0, (year, month))
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    totals = [sum(c for d, c in days.items() if (d.year, d.month) == m) for m in months]
    top = max(max(totals), 1)
    left, right, low, high = 40, 750, 190, 88
    step = (right - left) / 11
    points = [(left + i * step, low - total / top * (low - high)) for i, total in enumerate(totals)]
    curve = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        middle = (x1 + x2) / 2
        curve += f"C{middle:.1f} {y1:.1f} {middle:.1f} {y2:.1f} {x2:.1f} {y2:.1f}"
    body = text(28, 40, "My last 12 months on GitHub", 19, PURPLE, 600)
    body += text(762, 40, f"{sum(totals):,} contributions", 16, TEXT, 600, "end")
    body += f'<path d="{curve}L{right} {low}L{left} {low}Z" fill="url(#fill)"/>'
    body += f'<path d="{curve}" fill="none" stroke="{PURPLE}" stroke-width="2.5"/>'
    for (x, y), total, (year, month) in zip(points, totals, months):
        body += text(f"{x:.1f}", 212, f"{date(year, month, 1):%b}", 13, MUTED, anchor="middle")
        if total:
            body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#fff"/>'
            body += text(f"{x:.1f}", f"{y - 11:.1f}", total, 13, TEXT, 600, "middle")
    save("activity", 790, 230, f"{sum(totals)} contributions in the last 12 months", body)


def streaks(days, today):
    ordered = [d for d in sorted(days) if d <= today]
    longest, longest_end, run = 0, today, 0
    for day in ordered:
        run = run + 1 if days[day] else 0
        if run > longest:
            longest, longest_end = run, day
    # Today still counts as unbroken until it is over.
    day = today if days.get(today) else today - timedelta(days=1)
    current = 0
    while days.get(day):
        current, day = current + 1, day - timedelta(days=1)
    total = sum(days[d] for d in ordered)
    first = next((d for d in ordered if days[d]), today)
    longest_start = longest_end - timedelta(days=max(longest - 1, 0))
    now = f"since {short(day + timedelta(days=1))}" if current else "next one starts soon"
    ring = 'cx="395" cy="66" r="42" fill="none" stroke-width="5"'
    body = f'<circle {ring} stroke="#2a2550"/><circle {ring} stroke="{GOLD}" stroke-linecap="round" stroke-dasharray="200 64" transform="rotate(-90 395 66)"/>'
    for x, value, label, note, color in (
        (135, f"{total:,}", "Total contributions", f"since {short(first)}", TEXT),
        (395, current, "Current streak, in days", now, GOLD),
        (655, longest, "Longest streak, in days", f"{short(longest_start)} to {short(longest_end)}", TEXT),
    ):
        body += text(x, 77, value, 32, color, 700, "middle")
        body += text(x, 134, label, 15, TEXT, 600, "middle") + text(x, 156, note, 13, MUTED, anchor="middle")
    body += '<path d="M265 34v116M525 34v116" stroke="#332b5c"/>'
    save("streak", 790, 176, f"{total} contributions, longest streak {longest} days", body)


def languages():
    total = sum(LANGUAGES.values())
    body = text(24, 38, "Languages in my projects", 18, PURPLE, 600)
    around, start, summary = 2 * 3.14159265 * 48, 0, []
    for row, (name, lines) in enumerate(sorted(LANGUAGES.items(), key=lambda item: -item[1])):
        share, y = lines / total, 74 + row * 30
        summary.append(f"{name} {share:.0%}")
        body += f'<rect x="24" y="{y - 11}" width="13" height="13" rx="3" fill="{COLORS[name]}"/>'
        body += text(46, y, name, 15) + text(196, y, f"{share:.0%}", 15, MUTED, 600, "end")
        body += (
            f'<circle cx="300" cy="112" r="48" fill="none" stroke="{COLORS[name]}" stroke-width="22" '
            f'stroke-dasharray="{max(share * around - 2, 1):.2f} {around:.2f}" '
            f'transform="rotate({start * 360 - 90:.2f} 300 112)"/>'
        )
        start += share
    save("languages", 390, 196, "Languages in my projects: " + ", ".join(summary), body)


def weekdays(days, today):
    since = today - timedelta(days=364)
    totals = [sum(c for d, c in days.items() if since <= d <= today and d.weekday() == n) for n in range(7)]
    top = max(max(totals), 1)
    body = text(24, 38, "When I build, by weekday", 18, PURPLE, 600)
    for n, (name, total) in enumerate(zip(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"), totals)):
        x, height = 28 + n * 49, max(total / top * 84, 2)
        color = GOLD if total == top else PURPLE
        body += f'<rect x="{x}" y="{160 - height:.1f}" width="38" height="{height:.1f}" rx="5" fill="{color}"/>'
        body += text(x + 19, 179, name, 13, MUTED, anchor="middle")
        body += text(x + 19, f"{152 - height:.1f}", total, 13, TEXT, 600, "middle")
    save("weekdays", 390, 196, "Contributions by weekday in the last year", body)


def main():
    today = date.today()
    days = {}
    for year in range(JOINED, today.year + 1):
        days.update(load_year(year))
    draw(days, today)


def draw(days, today):
    OUT.mkdir(parents=True, exist_ok=True)
    activity(days, today)
    streaks(days, today)
    languages()
    weekdays(days, today)


if __name__ == "__main__":
    main()
