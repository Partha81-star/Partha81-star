"""A very small 3D renderer that writes animated SVG (no dependencies).

GitHub shows README images without running scripts, so every rotation is
pre-computed here and played back with SVG <animate> elements.
"""
from math import cos, sin, sqrt, pi
from xml.sax.saxutils import escape

VOID, DEEP, PANEL = "#050816", "#0E1238", "#0B0F2A"
CYAN, VIOLET, AMBER = "#00F0FF", "#7C5CFF", "#FFB454"
INK, MUTED, LINE = "#EEF2FF", "#A7B3E0", "#2B3270"
SANS = "'Segoe UI', Inter, -apple-system, Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', 'SF Mono', Consolas, Menlo, monospace"


# ---------- maths ----------
def rot(p, rx=0.0, ry=0.0, rz=0.0):
    x, y, z = p
    y, z = y * cos(rx) - z * sin(rx), y * sin(rx) + z * cos(rx)
    x, z = x * cos(ry) + z * sin(ry), -x * sin(ry) + z * cos(ry)
    x, y = x * cos(rz) - y * sin(rz), x * sin(rz) + y * cos(rz)
    return (x, y, z)


def project(p, cx, cy, focal=600.0):
    """Perspective projection. +y is up, +z points toward the viewer."""
    x, y, z = p
    k = focal / (focal - z)
    return (cx + x * k, cy - y * k, k)


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def anim(attr, values, dur, extra=""):
    return (f'<animate attributeName="{attr}" dur="{n(dur)}s" repeatCount="indefinite" '
            f'values="{";".join(values)}"{extra}/>')


# ---------- solids ----------
def _ico():
    t = (1 + sqrt(5)) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
         (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    k = sqrt(1 + t * t)
    v = [(a / k, b / k, c / k) for a, b, c in v]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9),
         (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2),
         (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    return v, f


def _cube():
    s = 1 / sqrt(3)
    v = [(x * s, y * s, z * s) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, f


def _octa():
    v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    return v, f


SOLIDS = {"ico": _ico, "cube": _cube, "octa": _octa}


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(
        f"{round(int(a[i:i+2], 16) + (int(b[i:i+2], 16) - int(a[i:i+2], 16)) * t):02x}"
        for i in (0, 2, 4))


def solid(kind, cx, cy, r, color, dur=14.0, frames=36, opacity=1.0, tilt=0.5, bob=6.0):
    """A shaded, spinning convex solid. Back faces are collapsed, so no sorting needed."""
    verts, faces = SOLIDS[kind]()
    paths = [[] for _ in faces]
    fills = [[] for _ in faces]
    light = (-0.4, 0.7, 0.6)
    for i in range(frames + 1):
        a = 2 * pi * i / frames
        pts = [rot(rot(v, 0, a, 0), tilt, 0, 0.25) for v in verts]
        for fi, face in enumerate(faces):
            p = [pts[j] for j in face]
            mid = tuple(sum(q[d] for q in p) / len(p) for d in range(3))
            ln = sqrt(sum(m * m for m in mid)) or 1
            shade = max(0.0, sum(mid[d] / ln * light[d] for d in range(3)))
            scr = [project((q[0] * r, q[1] * r, q[2] * r), cx, cy) for q in p]
            if mid[2] > -0.02:
                d = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in scr) + "Z"
            else:
                d = "M" + "L".join(f"{n(cx)} {n(cy)}" for _ in scr) + "Z"
            paths[fi].append(d)
            fills[fi].append(mix(VOID, color, min(1.0, 0.14 + 0.72 * shade)))
    out = [f'<g opacity="{opacity}" stroke="{color}" stroke-opacity=".75" stroke-width="1" stroke-linejoin="round">']
    out.append(f'<animateTransform attributeName="transform" type="translate" dur="{n(dur / 2)}s" '
               f'repeatCount="indefinite" values="0 0;0 {n(-bob)};0 0"/>')
    for fi in range(len(faces)):
        out.append(f'<path d="{paths[fi][0]}" fill="{fills[fi][0]}">'
                   f'{anim("d", paths[fi], dur)}{anim("fill", fills[fi], dur)}</path>')
    out.append("</g>")
    return "".join(out)


def box(cx, cy, w, h, d, color, ry=-0.6, rx=0.45, stroke=None, opacity=1.0, focal=900.0):
    """A static shaded box seen from a three-quarter angle. (cx, cy) is its centre."""
    hw, hh, hd = w / 2, h / 2, d / 2
    v = [(x, y, z) for x in (-hw, hw) for y in (-hh, hh) for z in (-hd, hd)]
    faces = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
             ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]
    pts = [rot(rot(p, 0, ry, 0), rx, 0, 0) for p in v]
    out = [f'<g opacity="{opacity}" stroke="{stroke or color}" stroke-width="1.2" stroke-linejoin="round">']
    for idx, normal in faces:
        nx, ny, nz = rot(rot(normal, 0, ry, 0), rx, 0, 0)
        if nz <= 0.02:
            continue
        shade = max(0.0, -0.45 * nx + 0.75 * ny + 0.5 * nz)
        scr = [project(pts[j], cx, cy, focal) for j in idx]
        d_ = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in scr) + "Z"
        out.append(f'<path d="{d_}" fill="{mix(VOID, color, min(1.0, 0.12 + 0.6 * shade))}"/>')
    out.append("</g>")
    return "".join(out)


# ---------- scene pieces ----------
def floor(w, horizon, bottom, color=VIOLET, speed=3.0, columns=18):
    """A perspective floor grid that rolls toward the viewer."""
    cx, depth = w / 2, bottom - horizon
    out = [f'<g stroke="{color}" fill="none">']
    for i in range(-columns, columns + 1):
        out.append(f'<path d="M{n(cx + i * 14)} {n(horizon)}L{n(cx + i * 150)} {n(bottom)}" stroke-opacity=".22"/>')
    rows = 8
    for i in range(rows):
        ys = [horizon + depth * ((i + s / 6) / rows) ** 2.2 for s in range(7)]
        out.append(f'<path d="M0 {n(ys[0])}H{w}" stroke-opacity=".3">'
                   f'{anim("d", [f"M0 {n(y)}H{w}" for y in ys], speed)}</path>')
    out.append("</g>")
    return "".join(out)


def stars(w, h, count, seed=7):
    out, s = ['<g fill="#C9D4FF">'], seed
    for i in range(count):
        s = (s * 1103515245 + 12345) % 2147483648
        x = (s >> 8) % w
        s = (s * 1103515245 + 12345) % 2147483648
        y = (s >> 8) % h
        out.append(f'<circle cx="{x}" cy="{y}" r="{n(0.6 + (i % 3) * 0.35)}" class="tw" '
                   f'style="animation-delay:-{n((i % 11) * 0.37)}s"/>')
    out.append("</g>")
    return "".join(out)


def text(x, y, s, size=17, color=INK, weight=400, family=SANS, anchor="start", extra=""):
    return (f'<text x="{n(x)}" y="{n(y)}" fill="{color}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}"{extra}>{escape(s)}</text>')


def svg(w, h, title, desc, body, css=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">{escape(desc)}</desc>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="{w}" y2="{h}" gradientUnits="userSpaceOnUse"><stop stop-color="{VOID}"/><stop offset=".6" stop-color="{DEEP}"/><stop offset="1" stop-color="#160B30"/></linearGradient>
<radialGradient id="halo"><stop stop-color="{VIOLET}" stop-opacity=".42"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
<clipPath id="frame"><rect width="{w}" height="{h}" rx="18"/></clipPath>
</defs>
<style>
.tw{{animation:tw 4s ease-in-out infinite}}
@keyframes tw{{0%,100%{{opacity:.15}}50%{{opacity:.85}}}}
{css}
@media (prefers-reduced-motion:reduce){{.tw{{animation:none}}}}
</style>
<g clip-path="url(#frame)">
<rect width="{w}" height="{h}" fill="url(#bg)"/>
{body}
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="17.5" stroke="{LINE}"/>
</svg>
'''
