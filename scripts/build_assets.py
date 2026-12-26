"""Builds the static README artwork into assets/. Run: python scripts/build_assets.py"""
from math import cos, sin, sqrt, pi
from pathlib import Path

from engine3d import (AMBER, CYAN, INK, LINE, MONO, MUTED, PANEL, VIOLET, VOID, anim, box,
                      floor, mix, n, project, rot, solid, stars, svg, text)

OUT = Path(__file__).resolve().parent.parent / "assets"


# ---------------------------------------------------------------- hero
def hand(cx, cy, scale=1.0, dur=9.0, frames=45):
    """A rotating 21-landmark hand (the MediaPipe layout) that pinches and opens."""
    open_pose = [
        (0, -118, 0),
        (-38, -88, 10), (-70, -52, 20), (-93, -20, 28), (-114, 8, 34),
        (-34, -12, 4), (-43, 36, 6), (-49, 68, 8), (-54, 98, 8),
        (-4, -6, 0), (-4, 48, 0), (-4, 84, 0), (-4, 118, 0),
        (26, -12, -3), (32, 36, -4), (36, 70, -4), (40, 101, -4),
        (52, -28, -7), (65, 10, -9), (73, 36, -10), (81, 61, -10)]
    pinch = list(open_pose)
    pinch[2], pinch[3], pinch[4] = (-68, -48, 34), (-76, -14, 54), (-68, 16, 66)
    pinch[6], pinch[7], pinch[8] = (-52, 28, 34), (-61, 34, 58), (-66, 20, 68)
    bones = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10),
             (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (0, 17),
             (17, 18), (18, 19), (19, 20)]
    shots = []
    for f in range(frames + 1):
        t = f / frames
        k = max(0.0, sin(2 * pi * t * 2 - pi / 2)) ** 0.8
        pose = [tuple((a + (b - a) * k) * scale for a, b in zip(p, q)) for p, q in zip(open_pose, pinch)]
        yaw = 0.62 * sin(2 * pi * t)
        shots.append([project(rot(p, 0.12, yaw, 0.06), cx, cy, 520) for p in pose])

    def seg(shot, a, b):
        return f"M{n(shot[a][0])} {n(shot[a][1])}L{n(shot[b][0])} {n(shot[b][1])}"

    out = []
    palm = [0, 1, 5, 9, 13, 17]
    pd = ["M" + "L".join(f"{n(s[i][0])} {n(s[i][1])}" for i in palm) + "Z" for s in shots]
    out.append(f'<path d="{pd[0]}" fill="{VIOLET}" fill-opacity=".28">{anim("d", pd, dur)}</path>')
    # three passes per bone fake a lit, rounded limb
    for width, color, op in ((19, VIOLET, .28), (10, "#1B2160", 1), (2.4, CYAN, .95)):
        for a, b in bones:
            d = [seg(s, a, b) for s in shots]
            out.append(f'<path d="{d[0]}" stroke="{color}" stroke-opacity="{op}" stroke-width="{width}" '
                       f'stroke-linecap="round">{anim("d", d, dur)}</path>')
    for i in range(21):
        tip = i in (4, 8)
        base = 8.0 if tip else 5.4
        out.append(f'<circle cx="{n(shots[0][i][0])}" cy="{n(shots[0][i][1])}" r="{base}" '
                   f'fill="{AMBER if tip else INK}" stroke="{VOID}" stroke-width="2">'
                   f'{anim("cx", [n(s[i][0]) for s in shots], dur)}'
                   f'{anim("cy", [n(s[i][1]) for s in shots], dur)}'
                   f'{anim("r", [n(base * s[i][2]) for s in shots], dur)}</circle>')
    return "".join(out)


def bracket(x, y, w, h, color, size=18):
    return (f'<path d="M{x} {y+size}V{y}H{x+size}M{x+w-size} {y}H{x+w}V{y+size}M{x+w} {y+h-size}V{y+h}H{x+w-size}'
            f'M{x+size} {y+h}H{x}V{y+h-size}" stroke="{color}" stroke-width="2"/>')


def hero():
    w, h = 900, 430
    b = [stars(w, 250, 70),
         '<ellipse cx="680" cy="200" rx="270" ry="230" fill="url(#halo)"/>',
         floor(w, 300, 430),
         solid("ico", 493, 74, 34, VIOLET, 18, opacity=.95),
         solid("cube", 838, 352, 40, CYAN, 15, opacity=.9),
         solid("octa", 450, 358, 26, AMBER, 11),
         solid("cube", 848, 62, 19, VIOLET, 9, opacity=.8),
         solid("octa", 530, 232, 14, CYAN, 8, opacity=.7),
         hand(690, 218, 1.12),
         bracket(540, 62, 290, 318, CYAN),
         f'<rect x="540" y="40" width="178" height="22" fill="{CYAN}"/>',
         text(548, 56, "hand landmarks: 21", 13, VOID, 700, MONO)]
    b += [text(44, 112, "Parth Omprakash", 46, INK, 800, extra=' letter-spacing="-1.2"'),
          text(44, 162, "Bhad", 46, INK, 800, extra=' letter-spacing="-1.2"'),
          text(46, 205, "AI/ML engineer and computer vision builder", 19, CYAN, 600)]
    lines = ["Turning human signals into interactive systems.",
             "Designing the next layer of intelligent experiences.",
             "Cybersecurity and CCNA practitioner.",
             "Building intelligent virtual worlds."]
    for i, line in enumerate(lines):
        b.append(text(46, 240, line, 17, MUTED, extra=f' class="say" style="animation-delay:{i * 3}s"'))
    b.append(f'<path d="M46 264H356" stroke="{LINE}" stroke-width="2"/>'
             f'<path d="M46 264H116" stroke="{AMBER}" stroke-width="2">'
             f'{anim("d", ["M46 264H46", "M46 264H356"], 3)}</path>')
    b.append(text(46, 297, "AI, computer vision, cybersecurity, networking, IoT", 15, INK))
    css = (".say{opacity:0;animation:say 12s infinite}"
           "@keyframes say{0%{opacity:0}3%,22%{opacity:1}25%,100%{opacity:0}}"
           "@media (prefers-reduced-motion:reduce){.say{animation:none}.say:first-of-type{opacity:1}}")
    return svg(w, h, "Parth Omprakash Bhad, AI/ML engineer and computer vision builder",
               "A rotating 3D hand skeleton with 21 tracked landmarks pinches above a moving grid, "
               "surrounded by spinning 3D shapes.", "".join(b), css)


# ---------------------------------------------------------------- about
def network(cx, cy, layers=(4, 6, 6, 3), dur=20.0, frames=40):
    """A neural network in 3D, swaying, with activations travelling along its weights."""
    nodes, layer_of = [], []
    for li, count in enumerate(layers):
        x = (li - (len(layers) - 1) / 2) * 112
        for i in range(count):
            a = 2 * pi * i / count + li * 0.5
            rad = 30 + count * 9
            nodes.append((x, rad * sin(a), rad * cos(a)))
            layer_of.append(li)
    edges = [(i, j) for i in range(len(nodes)) for j in range(len(nodes)) if layer_of[j] == layer_of[i] + 1]
    shots = []
    for f in range(frames + 1):
        a = 2 * pi * f / frames
        shots.append([project(rot(rot(p, a, 0, 0), 0.22, -0.45 + 0.18 * sin(a), 0), cx, cy, 700) for p in nodes])
    mesh = ["".join(f"M{n(s[i][0])} {n(s[i][1])}L{n(s[j][0])} {n(s[j][1])}" for i, j in edges) for s in shots]
    out = [f'<path d="{mesh[0]}" stroke="{VIOLET}" stroke-opacity=".34">{anim("d", mesh, dur)}</path>']
    for k, (i, j) in enumerate(edges[::9]):
        d = [f"M{n(s[i][0])} {n(s[i][1])}L{n(s[j][0])} {n(s[j][1])}" for s in shots]
        out.append(f'<path d="{d[0]}" stroke="{AMBER}" stroke-width="2.5" stroke-linecap="round" '
                   f'class="fire" style="animation-delay:-{n(k * 0.29)}s" pathLength="100">{anim("d", d, dur)}</path>')
    for i in range(len(nodes)):
        color = (CYAN, VIOLET, VIOLET, AMBER)[layer_of[i]]
        out.append(f'<circle cx="{n(shots[0][i][0])}" cy="{n(shots[0][i][1])}" r="7" fill="{mix(VOID, color, .75)}" '
                   f'stroke="{color}" stroke-width="1.5">'
                   f'{anim("cx", [n(s[i][0]) for s in shots], dur)}{anim("cy", [n(s[i][1]) for s in shots], dur)}'
                   f'{anim("r", [n(7 * s[i][2] ** 2) for s in shots], dur)}</circle>')
    return "".join(out)


def bullets(x, y, items, color):
    out = []
    for i, (first, second) in enumerate(items):
        yy = y + i * 62
        out.append(box(x + 9, yy - 1, 13, 13, 13, color))
        out.append(text(x + 30, yy + 4, first, 16.5, INK, 600))
        out.append(text(x + 30, yy + 26, second, 15, MUTED))
    return "".join(out)


def about():
    w, h = 900, 600
    b = [stars(w, h, 60, 11), '<ellipse cx="710" cy="135" rx="250" ry="170" fill="url(#halo)"/>',
         floor(w, 500, 600, speed=4),
         network(712, 142),
         solid("octa", 478, 222, 17, AMBER, 12, opacity=.85)]
    b.append(text(40, 62, "The short version", 30, INK, 800))
    para = ["I\u2019m Parth Omprakash Bhad, an engineer exploring the space",
            "where AI, computer vision, cybersecurity, networking, and",
            "IoT meet. I like building interfaces that feel almost",
            "futuristic: a hand becomes a controller, a sensor becomes",
            "a decision, and a messy signal becomes something useful."]
    for i, line in enumerate(para):
        b.append(text(40, 100 + i * 27, line, 17, INK if i < 0 else "#D5DCFA"))
    for x in (28, 462):
        b.append(f'<rect x="{x}" y="262" width="410" height="316" rx="14" fill="{PANEL}" fill-opacity=".82" stroke="{LINE}"/>')
    b.append(text(50, 302, "What I\u2019m shipping", 21, CYAN, 700))
    b.append(bullets(50, 340, [
        ("Real-time computer vision", "Gesture-controlled experiences"),
        ("Practical AI/ML experiments", "Python, OpenCV, MediaPipe, TensorFlow, PyTorch"),
        ("IoT and embedded automation", "Arduino and smart sensors"),
        ("Secure, well-connected systems", "Backed by CCNA fundamentals")], CYAN))
    b.append(text(484, 302, "What I\u2019m growing into", 21, AMBER, 700))
    b.append(bullets(484, 340, [
        ("Advanced deep-learning architectures", "And applied research"),
        ("Human-computer interaction", "That feels natural, not complicated"),
        ("Security-minded engineering", "For products people use"),
        ("Collaborations", "That turn prototypes into useful products")], AMBER))
    css = (".fire{stroke-dasharray:14 200;animation:fire 2.4s linear infinite}"
           "@keyframes fire{from{stroke-dashoffset:14}to{stroke-dashoffset:-100}}"
           "@media (prefers-reduced-motion:reduce){.fire{animation:none;opacity:0}}")
    return svg(w, h, "About Parth: what I am shipping and growing into",
               "Text about Parth over a slowly rotating 3D neural network.", "".join(b), css)


# ---------------------------------------------------------------- projects
W, H = 450, 390


def card(title, lines, art, alt, css=""):
    b = [stars(W, 230, 24, len(title)), '<ellipse cx="225" cy="125" rx="200" ry="135" fill="url(#halo)"/>',
         floor(W, 185, 262, columns=10), art,
         f'<rect y="258" width="{W}" height="{H - 258}" fill="{PANEL}"/>'
         f'<path d="M0 258H{W}" stroke="{LINE}"/>',
         text(24, 296, title, 22, INK, 700)]
    for i, line in enumerate(lines):
        b.append(text(24, 325 + i * 22, line, 15, MUTED))
    return svg(W, H, title, alt, "".join(b), css)


def iso(x, y, z, ox=225, oy=62, s=26):
    """Board coordinates (column, row, height) to isometric screen space."""
    return (ox + (x - y) * s * 0.866, oy + (x + y) * s * 0.5 - z)


def prism(x, y, height, color, lift=0.0, size=0.86):
    a = (1 - size) / 2
    t = [iso(x + a, y + a, height + lift), iso(x + 1 - a, y + a, height + lift),
         iso(x + 1 - a, y + 1 - a, height + lift), iso(x + a, y + 1 - a, height + lift)]
    lo = [(p[0], p[1] + height) for p in t]

    def poly(pts, fill):
        return f'<path d="M{"L".join(f"{n(px)} {n(py)}" for px, py in pts)}Z" fill="{fill}" stroke="{color}" stroke-width=".8"/>'

    return (poly([t[3], t[2], lo[2], lo[3]], mix(VOID, color, .34))
            + poly([t[2], t[1], lo[1], lo[2]], mix(VOID, color, .2))
            + poly(t, mix(VOID, color, .72)))


def snake_game_art():
    out = []
    for r in range(6):
        for c in range(6):
            p = [iso(c, r, 0), iso(c + 1, r, 0), iso(c + 1, r + 1, 0), iso(c, r + 1, 0)]
            out.append(f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y in p)}Z" '
                       f'fill="{mix(VOID, VIOLET, .18 if (r + c) % 2 else .09)}" stroke="{LINE}" stroke-width=".8"/>')
    body = [(0, 3), (1, 3), (2, 3), (2, 2), (2, 1), (3, 1), (4, 1)]
    for i, (c, r) in enumerate(sorted(body, key=lambda p: p[0] + p[1])):
        k = body.index((c, r))
        col = mix(VIOLET, CYAN, k / 6)
        out.append(f'<g>{prism(c, r, 17, col)}<animateTransform attributeName="transform" type="translate" '
                   f'dur="1.4s" begin="-{n(k * 0.18)}s" repeatCount="indefinite" values="0 0;0 -6;0 0"/></g>')
    out.append(solid("ico", *iso(5.5, 3.5, 24), 15, AMBER, 6, frames=24))
    ex, ey = iso(4.5, 1.5, 20)
    out.append(f'<circle cx="{n(ex - 5)}" cy="{n(ey - 2)}" r="3" fill="{VOID}"/>'
               f'<circle cx="{n(ex + 6)}" cy="{n(ey + 3)}" r="3" fill="{VOID}"/>')
    return "".join(out)


def hill_art():
    """Scrolling low-poly hills with a 3D car bouncing over them."""
    def ridge(x, phase):
        return 190 - 24 * sin((x + phase) * 2 * pi / 300) - 9 * sin((x + phase) * 2 * pi / 100)

    out = []
    for depth, color, dur, lift in ((0, VIOLET, 9, -34), (1, CYAN, 4, 0)):
        frames = []
        for f in range(25):
            ph = 300 * f / 24
            pts = [(x, ridge(x, ph + depth * 0 + (1 - depth) * 90) + lift) for x in range(0, 481, 30)]
            frames.append("M0 262L" + "L".join(f"{n(x)} {n(y)}" for x, y in pts) + "L480 262Z")
        out.append(f'<path d="{frames[0]}" fill="{mix(VOID, color, .16 + depth * .06)}" stroke="{color}" '
                   f'stroke-width="1.6">{anim("d", frames, dur)}</path>')
    ys = [ridge(205, 300 * f / 24) for f in range(25)]
    slopes = [(ridge(235, 300 * f / 24) - ridge(175, 300 * f / 24)) / 60 for f in range(25)]
    car = [box(205, -32, 112, 26, 48, AMBER, -0.5, 0.3),
           box(196, -58, 58, 28, 40, CYAN, -0.5, 0.3)]
    for wx, wy in ((168, -13), (240, -9)):
        car.append(f'<g transform="translate({wx} {wy})"><circle r="17" fill="{VOID}" stroke="{INK}" stroke-width="4"/>'
                   f'<g stroke="{AMBER}" stroke-width="3"><path d="M-12 0H12M0-12V12"/>'
                   f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur=".7s" repeatCount="indefinite"/></g></g>')
    ang = [f"{n(s * 40)} 205 0" for s in slopes]
    out.append(f'<g><animateTransform attributeName="transform" type="translate" dur="4s" repeatCount="indefinite" '
               f'values="{";".join(f"0 {n(y - 4)}" for y in ys)}"/><g>'
               f'<animateTransform attributeName="transform" type="rotate" dur="4s" repeatCount="indefinite" '
               f'values="{";".join(ang)}"/>{"".join(car)}</g></g>')
    out.append(solid("octa", 388, 58, 15, AMBER, 5, frames=24))
    return "".join(out)


def solar_art():
    def at(u, v, lift=0.0):
        p = ((u - 0.5) * 290, lift, (v - 0.5) * 150)
        return project(rot(rot(p, 0.82, 0, 0), 0, 0, 0.07), 225, 135, 700)

    def quad(u0, v0, u1, v1, fill, stroke, sw=1.0):
        pts = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
        return (f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y, _ in pts)}Z" fill="{fill}" '
                f'stroke="{stroke}" stroke-width="{sw}"/>')

    out = [box(225, 196, 16, 108, 16, VIOLET), box(225, 244, 96, 12, 60, VIOLET),
           quad(-0.03, -0.05, 1.03, 1.05, "#1B2160", CYAN, 2)]
    for r in range(3):
        for c in range(6):
            out.append(quad(c / 6 + .008, r / 3 + .016, (c + 1) / 6 - .008, (r + 1) / 3 - .016,
                            mix(VOID, VIOLET, .42 + .05 * ((r + c) % 3)), "#8FA8FF", .7))
    top, bot = [], []
    for f in range(31):
        u = 0.5 - 0.46 * cos(2 * pi * f / 30)
        a, b = at(u, 0, 8), at(u, 1, 8)
        top.append(a)
        bot.append(b)
    d = [f"M{n(a[0])} {n(a[1])}L{n(b[0])} {n(b[1])}" for a, b in zip(top, bot)]
    for width, color in ((11, INK), (4, AMBER)):
        out.append(f'<path d="{d[0]}" stroke="{color}" stroke-width="{width}" stroke-linecap="round">{anim("d", d, 4.5)}</path>')
    for i in range(16):
        x = 85 + (i * 47) % 280
        out.append(f'<path d="M{x} 30v11" stroke="{CYAN}" stroke-width="2.5" stroke-linecap="round" class="drop" '
                   f'style="animation-delay:-{n((i * 0.23) % 1.4)}s"/>')
    out.append(f'<path d="M64 26H386" stroke="{MUTED}" stroke-width="6" stroke-linecap="round"/>')
    out.append(f'<circle cx="405" cy="66" r="20" fill="{AMBER}"/>'
               f'<circle cx="405" cy="66" r="30" stroke="{AMBER}" stroke-width="3" stroke-dasharray="4 11">'
               f'<animateTransform attributeName="transform" type="rotate" from="0 405 66" to="360 405 66" dur="9s" repeatCount="indefinite"/></circle>')
    return "".join(out)


def security_art():
    out = []
    ring = []
    for i in range(6):
        a = 2 * pi * i / 6
        ring.append((225 + 165 * cos(a), 134 + 78 * sin(a)))
    for i, (x, y) in enumerate(ring):
        nx, ny = ring[(i + 1) % 6]
        out.append(f'<path d="M225 134L{n(x)} {n(y)}L{n(nx)} {n(ny)}" stroke="{VIOLET}" stroke-opacity=".7" stroke-width="1.4"/>')
        out.append(f'<circle r="4" fill="{AMBER}"><animateMotion dur="{n(1.8 + i % 3 * .5)}s" repeatCount="indefinite" '
                   f'path="M{n(x)} {n(y)}L225 134"/></circle>')
    for x, y in ring[3:]:
        out.append(box(x, y, 34, 26, 30, CYAN))
    for i, y in enumerate((178, 142, 106)):
        out.append(box(225, y, 108, 26, 76, VIOLET, stroke="#A895FF"))
        for k in range(3):
            out.append(f'<circle cx="{190 + k * 12}" cy="{y + 5 + k * 4}" r="3" fill="{CYAN}" class="tw" '
                       f'style="animation-delay:-{n(i * .7 + k * .4)}s"/>')
    for x, y in ring[:3]:
        out.append(box(x, y, 34, 26, 30, CYAN))
    shield = "M225 24l34 12v24c0 22-15 36-34 44c-19-8-34-22-34-44V36z"
    out.append(f'<g><path d="{shield}" fill="{CYAN}" fill-opacity=".18" stroke="{CYAN}" stroke-width="2.5"/>'
               f'<path d="M210 61l11 11 20-23" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
               f'<animateTransform attributeName="transform" type="translate" dur="3s" repeatCount="indefinite" values="0 0;0 -8;0 0"/></g>')
    return "".join(out)


def projects():
    drop = (".drop{animation:drop 1.4s linear infinite}"
            "@keyframes drop{from{transform:translateY(0);opacity:1}to{transform:translateY(95px);opacity:0}}"
            "@media (prefers-reduced-motion:reduce){.drop{animation:none}}")
    return {
        "project-snake": card("Snake Hand Gestures", [
            "Real-time hand tracking turns gestures into a",
            "non-contact game controller: computer vision,",
            "spatial reasoning, and playful HCI."], snake_game_art(),
            "A 3D snake on a game board chasing a spinning gem."),
        "project-hillclimb": card("Hill Climb Hand Gesture", [
            "Finger-position tracking translated into virtual",
            "keypresses for a responsive driving experience:",
            "perception mapped directly to interaction."], hill_art(),
            "A 3D car driving over scrolling low-poly hills."),
        "project-solar": card("Automated Solar Panel Cleaner", [
            "An embedded automation concept using sprinkler",
            "and wiper controls to keep photovoltaic systems",
            "productive with less manual maintenance."], solar_art(),
            "A tilted 3D solar panel being sprayed and wiped.", drop),
        "project-security": card("Security & Networking Labs", [
            "CCNA-focused practice: network design, subnetting,",
            "packet inspection, and threat-investigation from",
            "hands-on learning and internship experience."], security_art(),
            "A 3D server stack with a shield, receiving packets from a ring of nodes."),
    }


# ---------------------------------------------------------------- toolkit
def toolkit():
    w, h = 900, 440
    rows = [("AI and vision", CYAN, ["Python", "C", "OpenCV", "TensorFlow", "PyTorch"]),
            ("Devices and systems", AMBER, ["Arduino", "Android", "Linux", "Git", "GitHub"]),
            ("Web, cloud and 3D", VIOLET, ["React", "Angular", "AWS", "Azure", "Blender"])]
    b = [stars(w, h, 55, 23), '<ellipse cx="450" cy="240" rx="420" ry="220" fill="url(#halo)"/>',
         floor(w, 330, 440, speed=4), text(40, 56, "My current toolkit", 30, INK, 800),
         solid("ico", 840, 50, 25, VIOLET, 16), solid("cube", 775, 36, 13, AMBER, 9),
         solid("octa", 724, 62, 10, CYAN, 7)]
    for r, (label, color, tools) in enumerate(rows):
        y = 128 + r * 112
        b.append(text(40, y - 30, label, 17, color, 700))
        for i, name in enumerate(tools):
            x = 110 + i * 168
            bob = (f'<animateTransform attributeName="transform" type="translate" dur="4s" '
                   f'begin="-{n((i + r * 2) * 0.45)}s" repeatCount="indefinite" values="0 0;0 -7;0 0"/>')
            b.append(f'<ellipse cx="{x}" cy="{y + 52}" rx="58" ry="8" fill="{color}" fill-opacity=".16"/>')
            b.append(f'<g>{bob}{box(x, y + 8, 128, 44, 40, color, -0.3, 0.34)}'
                     f'{text(x - 6, y + 20, name, 17, INK, 700, anchor="middle")}</g>')
    return svg(w, h, "My current toolkit",
               "Python, C, OpenCV, TensorFlow, PyTorch, Arduino, Android, Linux, Git, GitHub, React, "
               "Angular, AWS, Azure and Blender shown as floating 3D blocks.", "".join(b))


# ---------------------------------------------------------------- footer
def footer():
    w, h = 900, 300

    def surface(phase):
        cols, rows = 30, 11
        pts = []
        for r in range(rows):
            row = []
            for c in range(cols):
                x, z = (c - (cols - 1) / 2) * 46, (r - (rows - 1) / 2) * 46
                y = 17 * sin(c * .55 + phase) + 13 * cos(r * .8 + phase)
                row.append(project(rot((x, y, z), 0.36, 0, 0), 450, 232, 640))
            pts.append(row)
        lines = pts + [list(col) for col in zip(*pts)]
        return "".join("M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in line) for line in lines)

    frames = [surface(2 * pi * f / 20) for f in range(21)]
    b = [stars(w, 130, 45, 5), '<ellipse cx="450" cy="150" rx="380" ry="170" fill="url(#halo)"/>',
         f'<path d="{frames[0]}" stroke="{VIOLET}" stroke-opacity=".55">{anim("d", frames, 7)}</path>',
         solid("ico", 80, 92, 30, CYAN, 17), solid("octa", 825, 100, 28, AMBER, 12),
         solid("cube", 778, 44, 14, VIOLET, 8), solid("cube", 135, 40, 12, AMBER, 10),
         text(450, 78, "Let\u2019s build something that moves", 32, INK, 800, anchor="middle"),
         text(450, 116, "I\u2019m open to internships, full-time opportunities, and collaborations in", 17, "#D5DCFA", anchor="middle"),
         text(450, 142, "AI/ML, computer vision, cybersecurity, HCI, and intelligent IoT.", 17, CYAN, 600, anchor="middle"),
         text(450, 280, "Designed in the space between a good idea and a working prototype", 14, INK, anchor="middle")]
    return svg(w, h, "Let\u2019s build something that moves",
               "Open to internships, full-time opportunities and collaborations, over a rolling 3D wave surface.",
               "".join(b))


def main():
    OUT.mkdir(exist_ok=True)
    files = {"hero": hero(), "about": about(), "toolkit": toolkit(), "footer": footer(), **projects()}
    for name, content in files.items():
        path = OUT / f"{name}.svg"
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
