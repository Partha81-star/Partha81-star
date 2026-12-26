"""Draws the neural snake: a front view of the contribution grid, cleared row by row.

The snake runs left to right along the first row, right to left along the
second, and so on. Every day it passes disappears from the grid.

In GitHub Actions (GITHUB_TOKEN set) the data comes from the GraphQL API.
Without a token it reads the public contribution calendar page.

    python scripts/neural_snake.py --user partha81-star --out dist/neural-snake.svg
"""
import argparse
import json
import os
import re
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from engine3d import CYAN, INK, MONO, MUTED, VOID, mix, n, svg, text

W = 900
LEFT, TOP = 58, 114              # top-left corner of the grid
PITCH, CELL = 15.4, 12.4         # distance between days, and size of one day
DUR = 50.0                       # seconds for one full loop
TRAVEL = 0.94                    # share of the loop spent crossing the grid
REGROW = (0.955, 0.985)          # when the cleared days fade back in
NODES = 11                       # snake length: one neuron per day, plus the head
EMPTY = "#1A1F4A"
LEVELS = {1: "#4C41B4", 2: "#6754DE", 3: "#8B74FF", 4: "#C6B8FF"}


# ---------- data ----------
def from_api(user, token):
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "weeks{contributionDays{date contributionCount contributionLevel}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "neural-snake"})
    with urllib.request.urlopen(req, timeout=30) as res:
        payload = json.load(res)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    levels = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"], levels[d["contributionLevel"]])
            for w in weeks for d in w["contributionDays"]]


def from_page(user):
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions",
                                 headers={"User-Agent": "neural-snake"})
    with urllib.request.urlopen(req, timeout=30) as res:
        page = res.read().decode("utf-8")
    cells = re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)" data-level="(\d)"', page)
    tips = dict(re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)</tool-tip>', page))
    days = []
    for day, cell_id, level in cells:
        match = re.match(r"\s*([\d,]+) contribution", tips.get(cell_id, ""))
        days.append((day, int(match.group(1).replace(",", "")) if match else 0, int(level)))
    return sorted(days)


# ---------- drawing ----------
def square(x, y, fill=None, inner=""):
    paint = f' fill="{fill}"' if fill else ""
    head = f'<rect x="{n(x)}" y="{n(y)}" width="{CELL}" height="{CELL}" rx="3"{paint}'
    return f"{head}>{inner}</rect>" if inner else f"{head}/>"


def month_labels(first_sunday, cols):
    starts, previous = [], None
    for c in range(cols):
        day = first_sunday + timedelta(weeks=c)
        if day.month != previous:
            starts.append((c, day.strftime("%b")))
            previous = day.month
    out = []
    for i, (c, name) in enumerate(starts):
        following = starts[i + 1][0] if i + 1 < len(starts) else cols
        if following - c >= 3:       # skip a month too narrow to hold its own name
            out.append(text(LEFT + c * PITCH, TOP - 10, name, 11.5, MUTED))
    return "".join(out)


def render(days):
    if not days:
        raise SystemExit("No contribution days found; refusing to write an empty snake.")
    first = date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7            # GitHub weeks start on Sunday
    grid = {}
    for day, count, level in days:
        i = (date.fromisoformat(day) - first).days + offset
        grid[(i // 7, i % 7)] = (count, level)
    cols = max(c for c, _ in grid) + 1
    total = sum(count for count, _ in grid.values())

    width = cols * PITCH - (PITCH - CELL)
    height = 7 * PITCH - (PITCH - CELL)
    right, bottom = LEFT + width, TOP + height
    foot = bottom + 24

    def left_of(c):
        return LEFT + c * PITCH

    def top_of(r):
        return TOP + r * PITCH

    # the route: along each row, one step down, then back the other way
    half = CELL / 2
    span = (cols - 1) * PITCH
    body = NODES * PITCH
    lead, tail = 2 * PITCH, body + 2 * PITCH      # off-grid run-in and run-out
    route = f"M{n(left_of(0) + half - lead)} {n(top_of(0) + half)}"
    for r in range(7):
        if r:
            route += f"V{n(top_of(r) + half)}"
        end = left_of(cols - 1 if r % 2 == 0 else 0) + half
        route += f"H{n(end + (tail if r == 6 else 0))}"
    length = lead + 7 * span + 6 * PITCH + tail

    def arrival(c, r):
        """When the head reaches a day, as a share of the loop."""
        along = c if r % 2 == 0 else cols - 1 - c
        return (lead + r * (span + PITCH) + along * PITCH) / length * TRAVEL

    timing = f'dur="{n(DUR)}s" repeatCount="indefinite"'
    b = [text(28, 46, "The neural snake", 25, INK, 700),
         text(28, 71, f"Training on my {total:,} GitHub contributions from the last year.", 14.5, MUTED),
         text(right, 71, f"of {total:,} consumed", 13, MUTED, anchor="end"),
         month_labels(first - timedelta(days=offset), cols)]
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b.append(text(LEFT - 10, top_of(r) + half + 4, name, 11, MUTED, anchor="end"))

    # a complete rectangle of empty days, with the active days on top
    b.append(f'<g fill="{EMPTY}">' + "".join(square(left_of(c), top_of(r))
                                             for c in range(cols) for r in range(7)) + "</g>")
    eaten = []
    for (c, r), (count, level) in sorted(grid.items()):
        if not count:
            continue
        t = arrival(c, r)
        eaten.append((t, count))
        fade = (f'<animate attributeName="opacity" {timing} values="1;1;0;0;1;1" '
                f'keyTimes="0;{t:.5f};{t + .002:.5f};{REGROW[0]};{REGROW[1]};1"/>')
        b.append(square(left_of(c), top_of(r), LEVELS[max(level, 1)], fade))

    # the snake: a thin link along the route, then one neuron per day behind the head
    link = body - PITCH
    snake = [f'<path d="{route}" stroke="{CYAN}" stroke-opacity=".55" stroke-width="4" stroke-linecap="round" '
             f'stroke-linejoin="round" stroke-dasharray="{n(link)} {n(length + body)}">'
             f'<animate attributeName="stroke-dashoffset" {timing} '
             f'values="{n(link)};{n(link - length)};{n(link - length)}" keyTimes="0;{TRAVEL};1"/></path>']

    def follow(behind, turn=False):
        lag = behind * PITCH / length * TRAVEL * DUR
        begin = f' begin="-{DUR - lag:.3f}s"' if behind else ""
        return (f'<animateMotion {timing}{begin} calcMode="linear" keyPoints="0;1;1" '
                f'keyTimes="0;{TRAVEL};1" path="{route}"' + (' rotate="auto"' if turn else "") + "/>")

    for k in range(NODES - 1, 0, -1):             # tail first, so nearer neurons sit on top
        fade = k / (NODES - 1)
        radius = 6.4 - 2.2 * fade
        snake.append(f'<g><circle r="{n(radius)}" fill="{mix(CYAN, "#2A6FC4", fade)}" stroke="{VOID}" '
                     f'stroke-width="1.5"/><circle r="{n(radius * .3)}" fill="{VOID}"/>{follow(k)}</g>')
    snake.append(f'<g><circle r="13" fill="{CYAN}" fill-opacity=".16"/>'
                 f'<rect x="-8" y="-8" width="17" height="16" rx="6.5" fill="{CYAN}" stroke="{VOID}" stroke-width="1.5"/>'
                 f'<circle cx="3.5" cy="-3.2" r="2" fill="{VOID}"/><circle cx="3.5" cy="3.2" r="2" fill="{VOID}"/>'
                 f'{follow(0, turn=True)}</g>')
    b.append(f'<defs><clipPath id="lane"><rect x="{n(LEFT - 6)}" y="{n(TOP - 7)}" width="{n(width + 12)}" '
             f'height="{n(height + 14)}"/></clipPath></defs><g clip-path="url(#lane)">{"".join(snake)}</g>')

    # live count and progress bar, both stepping each time a day is eaten
    steps, running = [(0.0, 0)], 0
    for t, count in sorted(eaten):
        running += count
        steps.append((t, running))
    for i, (start, value) in enumerate(steps):
        stop = steps[i + 1][0] if i + 1 < len(steps) else REGROW[1]
        values, keys = (("1;0;1", f"0;{stop:.5f};{REGROW[1]}") if i == 0 else
                        ("0;1;0", f"0;{start:.5f};{stop:.5f}"))
        b.append(f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" {timing} '
                 f'values="{values}" keyTimes="{keys}"/>'
                 f'{text(right, 49, f"{value:,}", 28, CYAN, 700, MONO, "end")}</g>')
    bar = 420
    widths = ";".join(n(bar * value / max(total, 1)) for _, value in steps)
    times = ";".join(f"{t:.5f}" for t, _ in steps)
    b.append(f'<rect x="{LEFT}" y="{n(foot - 2)}" width="{bar}" height="4" rx="2" fill="{EMPTY}"/>'
             f'<rect x="{LEFT}" y="{n(foot - 2)}" width="0" height="4" rx="2" fill="{CYAN}">'
             f'<animate attributeName="width" calcMode="discrete" {timing} values="{widths};0" '
             f'keyTimes="{times};{REGROW[1]}"/></rect>')

    # legend
    swatches = right - 36 - (4 * PITCH + CELL)
    b.append(text(swatches - 8, foot + 4, "Less", 11, MUTED, anchor="end"))
    for i, color in enumerate([EMPTY, *LEVELS.values()]):
        b.append(square(swatches + i * PITCH, foot - half, color))
    b.append(text(right, foot + 4, "More", 11, MUTED, anchor="end"))

    return svg(W, round(foot + 28), "The neural snake",
               f"A snake made of connected neurons crosses a front view of {total:,} GitHub contributions "
               "row by row, clearing each day it passes.", "".join(b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "partha81-star"))
    ap.add_argument("--out", default="dist/neural-snake.svg")
    args = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    days = from_api(args.user, token) if token else from_page(args.user)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    content = render(days)
    out.write_text(content, encoding="utf-8", newline="\n")
    print(f"{out}: {len(content) // 1024} KB, {len(days)} days, {sum(d[1] for d in days)} contributions")


if __name__ == "__main__":
    main()
