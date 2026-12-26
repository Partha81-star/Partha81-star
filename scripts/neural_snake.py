"""Draws the neural snake: a 3D contribution grid that a chain of neurons eats.

In GitHub Actions (GITHUB_TOKEN set) the data comes from the GraphQL API.
Without a token it reads the public contribution calendar page.

    python scripts/neural_snake.py --user partha81-star --out dist/neural-snake.svg
"""
import argparse
import json
import os
import re
import urllib.request
from datetime import date
from math import sqrt
from pathlib import Path

from engine3d import (AMBER, CYAN, INK, LINE, MONO, MUTED, VIOLET, VOID, floor, mix, n,
                      solid, stars, svg, text)

W, H = 900, 470
COL, ROW = (14.6, 1.5), (-7.4, 12.6)   # screen vectors for one week and one weekday
ORIGIN = (86, 196)
DUR = 48.0                              # seconds for the snake to cross the whole year
BODY_CELLS = 22
COLORS = {0: "#171C48", 1: "#4C3FC4", 2: VIOLET, 3: CYAN, 4: AMBER}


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
def at(c, r, z=0.0):
    return (ORIGIN[0] + c * COL[0] + r * ROW[0], ORIGIN[1] + c * COL[1] + r * ROW[1] - z)


def path(points, close=False):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points) + ("Z" if close else "")


def bar(c, r, height, color):
    s = 0.84
    a, b, cc, d = (at(c, r, height), at(c + s, r, height), at(c + s, r + s, height), at(c, r + s, height))
    low = lambda p: (p[0], p[1] + height)
    return (f'<path d="{path([d, cc, low(cc), low(d)], True)}" fill="{mix(VOID, color, .55)}"/>'
            f'<path d="{path([b, cc, low(cc), low(b)], True)}" fill="{mix(VOID, color, .34)}"/>'
            f'<path d="{path([a, b, cc, d], True)}" fill="{color}" stroke="{mix(color, INK, .4)}" stroke-width=".6"/>')


def render(days):
    if not days:
        raise SystemExit("No contribution days found; refusing to write an empty snake.")
    first = date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7            # GitHub weeks start on Sunday
    grid = {}
    for day, count, level in days:
        i = (date.fromisoformat(day) - first).days + offset
        grid[(i // 7, i % 7)] = (count, level, day)
    cols = max(c for c, _ in grid) + 1
    total = sum(v[0] for v in grid.values())
    counts = sorted(v[0] for v in grid.values() if v[0])
    cap = counts[int(len(counts) * 0.95)] if counts else 1

    # serpentine route along the weekday rows, so the body stretches out like a snake
    route = [(c, r) for r in range(7) for c in (range(cols) if r % 2 == 0 else range(cols - 1, -1, -1))]
    pts = [at(c + .42, r + .42, 9) for c, r in route]
    lengths = [0.0]
    for p, q in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + sqrt((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2))
    length = lengths[-1]
    arrive = {cell: lengths[i] / length for i, cell in enumerate(route)}
    trail = path(pts)

    b = [stars(W, 170, 55, 31), '<ellipse cx="450" cy="265" rx="440" ry="200" fill="url(#halo)"/>',
         floor(W, 340, H, speed=5),
         solid("ico", 545, 70, 27, VIOLET, 19, opacity=.9), solid("cube", 45, 392, 18, CYAN, 13, opacity=.8),
         solid("octa", 862, 160, 15, AMBER, 9, opacity=.85),
         text(34, 52, "The neural snake", 30, INK, 800),
         text(34, 80, f"Training on my {total:,} GitHub contributions from the last year.", 16, MUTED),
         text(34, 103, "Each block is a day. Taller means more commits.", 14, MUTED)]

    # floor tiles, then data blocks from back to front
    for r in range(7):
        for c in range(cols):
            if (c, r) in grid:
                b.append(f'<path d="{path([at(c, r), at(c + .84, r), at(c + .84, r + .84), at(c, r + .84)], True)}" '
                         f'fill="{COLORS[0]}" fill-opacity=".85"/>')
    rings = []
    for r in range(7):
        for c in range(cols):
            count, level, _ = grid.get((c, r), (0, 0, ""))
            if not count:
                continue
            height = 6 + 46 * sqrt(min(count, cap) / cap)
            t = min(max(arrive[(c, r)], 0.03), 0.985)
            b.append(f'<g>{bar(c, r, height, COLORS[max(level, 1)])}'
                     f'<animate attributeName="opacity" dur="{n(DUR)}s" repeatCount="indefinite" '
                     f'values="0;1;1;0;0" keyTimes="0;.02;{t:.4f};{t + .004:.4f};1"/></g>')
            x, y = at(c + .42, r + .42, 9)
            rings.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="2" stroke="{COLORS[max(level, 1)]}" stroke-width="2" opacity="0">'
                         f'<animate attributeName="r" dur="{n(DUR)}s" repeatCount="indefinite" values="2;2;17;17" '
                         f'keyTimes="0;{t:.4f};{t + .012:.4f};1"/>'
                         f'<animate attributeName="opacity" dur="{n(DUR)}s" repeatCount="indefinite" values="0;0;1;0;0" '
                         f'keyTimes="0;{t:.4f};{t + .001:.4f};{t + .012:.4f};1"/></circle>')

    # month names along the front edge
    seen, last_x = set(), -99
    for c in range(cols):
        day = next((grid[(c, r)][2] for r in range(7) if (c, r) in grid), "")
        month = day[:7]
        if month and month not in seen:
            seen.add(month)
            x, y = at(c, 7.9)
            if x - last_x > 40 and date.fromisoformat(day).day <= 7:
                b.append(text(x, y + 6, date.fromisoformat(day).strftime("%b"), 12, MUTED))
                last_x = x
    b += rings

    # the snake: a glowing spine plus neurons that follow the same route
    body = length * BODY_CELLS / (len(route) - 1)
    for width, color, op in ((22, VIOLET, .32), (11, VIOLET, 1), (3, CYAN, 1)):
        b.append(f'<path d="{trail}" stroke="{color}" stroke-opacity="{op}" stroke-width="{width}" '
                 f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{n(body)} {n(length + body)}">'
                 f'<animate attributeName="stroke-dashoffset" dur="{n(DUR)}s" repeatCount="indefinite" '
                 f'values="{n(body)};{n(body - length)}"/></path>')
    lag = DUR / (len(route) - 1)

    def follow(behind, extra=""):
        return (f'<animateMotion dur="{n(DUR)}s" begin="-{DUR - behind * lag:.3f}s" repeatCount="indefinite" '
                f'path="{trail}"{extra}/>')

    for k in range(BODY_CELLS - 1, 0, -2):
        radius = 9.5 - 5 * k / BODY_CELLS
        color = mix(CYAN, VIOLET, k / BODY_CELLS)
        b.append(f'<g><circle r="{n(radius)}" fill="{VOID}" stroke="{color}" stroke-width="2.5"/>'
                 f'<circle r="{n(radius / 3)}" fill="{AMBER}" class="tw" style="animation-duration:1.2s;'
                 f'animation-delay:-{n(k * .11)}s"/>{follow(k)}</g>')
    head = (f'<path d="M6 0L44 -19V19Z" fill="{CYAN}" fill-opacity=".2"/>'
            f'<circle r="15" fill="{CYAN}" fill-opacity=".25"/>'
            f'<path d="M12 0L4 -10L-8 -7L-10 0L-8 7L4 10Z" fill="{mix(VOID, CYAN, .8)}" stroke="{INK}" stroke-width="1.5"/>'
            f'<circle cx="4" cy="-4" r="2.4" fill="{VOID}"/><circle cx="4" cy="4" r="2.4" fill="{VOID}"/>')
    b.append(f'<g><g transform="scale(1.4)">{head}</g>{follow(0, " rotate=" + chr(34) + "auto" + chr(34))}</g>')
    b.append(f'<g><path d="M-24 -15V-24H-15M15 -24H24V-15M24 15V24H15M-15 24H-24V15" stroke="{AMBER}" stroke-width="1.6"/>'
             f'{follow(0)}</g>')

    # live read-out: how much is eaten, and the curve of what is left to learn
    eaten, running = [], 0
    for cell in route:
        running += grid.get(cell, (0, 0, ""))[0]
        eaten.append(running)
    px, py, pw, ph = 640, 34, 226, 62
    curve = [(px + pw * arrive[cell], py + ph * (eaten[i] / max(total, 1))) for i, cell in enumerate(route)]
    curve_len = sum(sqrt((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) for p, q in zip(curve, curve[1:]))
    travelled, marks = 0.0, [0.0]
    for p, q in zip(curve, curve[1:]):
        travelled += sqrt((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)
        marks.append(travelled)
    step = max(1, len(route) // 60)
    keys = [arrive[route[i]] for i in range(0, len(route), step)] + [1.0]
    offsets = [curve_len - marks[i] for i in range(0, len(route), step)] + [0.0]
    b.append(f'<path d="M{px} {py - 4}V{py + ph}H{px + pw}" stroke="{LINE}"/>'
             f'<path d="{path(curve)}" stroke="{LINE}" stroke-width="2"/>'
             f'<path d="{path(curve)}" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="{n(curve_len)}">'
             f'<animate attributeName="stroke-dashoffset" dur="{n(DUR)}s" repeatCount="indefinite" '
             f'values="{";".join(n(o) for o in offsets)}" keyTimes="{";".join(f"{k:.4f}" for k in keys)}"/></path>')
    b.append(text(px, py + ph + 20, "data left to learn", 13, MUTED))
    frames = 24
    for f in range(frames):
        lo, hi = f / frames, (f + 1) / frames
        value = next((eaten[i] for i in range(len(route) - 1, -1, -1) if arrive[route[i]] <= lo), 0)
        if f == frames - 1:
            value = total
        values, times = (("1;0;0", f"0;{hi:.4f};1") if f == 0 else
                         (("0;1;1", f"0;{lo:.4f};1") if f == frames - 1 else
                          ("0;1;0;0", f"0;{lo:.4f};{hi:.4f};1")))
        b.append(f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" dur="{n(DUR)}s" '
                 f'repeatCount="indefinite" values="{values}" keyTimes="{times}"/>'
                 f'{text(px + pw, py + ph + 20, f"eaten {value:,} / {total:,}", 13, CYAN, 600, MONO, "end")}</g>')

    return svg(W, H, "The neural snake",
               f"A snake made of connected neurons eats a 3D chart of {total:,} GitHub contributions from the last year.",
               "".join(b))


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
