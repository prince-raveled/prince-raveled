"""The contribution snake, drawn in the profile's own style.

The last year of contributions is laid out as GitHub draws it, one square per
day, coloured like the meadow's grass. A golden snake slithers in from the
left, eats every day that had a contribution (nearest first), grows a little
with each one, and leaves to the right; then the field regrows and it loops.

Movement is SMIL (animateMotion), which GitHub keeps when it serves the SVG as
an image. Same public calendar as the meadow, so no token is needed:

    python tools/build_snake.py
"""
import math, os
from _core import DAY, NIGHT, text_path, write, HERE
from build_meadow import fetch, USER

W, H = 1200, 272
PITCH = 20.4                 # distance between square centres
CELL = 15.0                  # square size
GX, GY = 0.0, 80.0           # grid origin (x is centred below)
STEP_S = 0.075               # seconds per square travelled
BASE, GROW = 7, 22           # starting body segments, most it can grow by
SEG_GAP = 0.42               # body spacing, in squares


def palette(p):
    if not p["night"]:
        return dict(sky_top="#e7f3d6", sky_low="#f8f6df", empty="#d9e6c4",
                    levels=["#d9e6c4", "#a9cf83", "#7cb85a", "#4f8f36", "#2f6a22"],
                    head="#b4651d", body="#d08a2c", tail="#e9b440", eye="#1f2a17",
                    pop="#fff3c4", ink=p["card_ink"], mute=p["card_mute"], line=p["card_line"])
    return dict(sky_top="#0f1830", sky_low="#1d2a48", empty="#1c2840",
                levels=["#1c2840", "#2c5a3d", "#3f7a52", "#56a06c", "#7cc48a"],
                head="#ffd27a", body="#f0b54d", tail="#c98a2e", eye="#0f1830",
                pop="#fff3c4", ink="#e7eefa", mute="#93a8c8", line="rgba(163,196,255,.18)")


def layout(days):
    """{(col,row): (date, level, count)} with Sunday-first rows, like GitHub."""
    first = days[0][0]
    start = first.toordinal() - (first.isoweekday() % 7)      # back to that Sunday
    cells = {}
    for d, lv, n in days:
        k = d.toordinal() - start
        cells[(k // 7, k % 7)] = (d, lv, n)
    cols = max(c for c, _ in cells) + 1
    return cells, cols


def route(cells, cols):
    """Square-by-square path: in from the left, nearest unvisited food next, out right."""
    food = {k for k, (_, lv, _) in cells.items() if lv > 0}
    pos = (-3, 3)
    path = [pos]

    def walk(a, b, horizontal_first):
        (c, r), (tc, tr) = a, b
        legs = [("c", tc), ("r", tr)] if horizontal_first else [("r", tr), ("c", tc)]
        for axis, target in legs:
            while (c if axis == "c" else r) != target:
                if axis == "c":
                    c += 1 if target > c else -1
                else:
                    r += 1 if target > r else -1
                path.append((c, r))
        return (c, r)

    left = set(food)
    flip = True
    while left:
        nxt = min(left, key=lambda f: (abs(f[0] - pos[0]) + abs(f[1] - pos[1]), f[0], f[1]))
        pos = walk(pos, nxt, flip)
        flip = not flip
        left -= set(path)
    walk(pos, (cols + 3 + int(BASE + GROW * SEG_GAP) + 2, 3), False)
    return path, food


def build(p, days):
    c = palette(p)
    cells, cols = layout(days)
    path, food = route(cells, cols)
    gx = (W - cols * PITCH) / 2 + PITCH / 2
    xy = lambda k: (gx + k[0] * PITCH, GY + k[1] * PITCH + PITCH / 2)

    steps = len(path) - 1
    move = steps * STEP_S
    hold = 2.4                                    # empty field, then regrowth
    T = move + hold
    first = {}
    for i, k in enumerate(path):
        first.setdefault(k, i)
    eaten = sorted(first[k] for k in food)        # step index of each meal, in order

    total = sum(n for *_, n in days)
    active = len(food)
    mpath = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in map(xy, path))

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Contribution snake: a snake eats the {active} days with contributions '
         f'out of the last year ({total} contributions), growing as it goes">']
    o.append('''<style>
.fade{animation:fd 1s ease both}
@keyframes fd{from{opacity:0}to{opacity:1}}
</style>''')
    o.append(f'<defs><linearGradient id="ssky" x1="0" y1="0" x2="0" y2="1">'
             f'<stop offset="0" stop-color="{c["sky_top"]}"/><stop offset="1" stop-color="{c["sky_low"]}"/>'
             f'</linearGradient><clipPath id="sframe"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
             f'<path id="route" d="{mpath}"/></defs>')
    o.append('<g clip-path="url(#sframe)">')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#ssky)"/>')

    # the field: every day as a square; food squares fade to empty when eaten
    rx = 3.6
    for (col, row), (d, lv, n) in sorted(cells.items()):
        x, y = xy((col, row))
        sq = f'x="{x - CELL / 2:.1f}" y="{y - CELL / 2:.1f}" width="{CELL}" height="{CELL}" rx="{rx}"'
        o.append(f'<rect {sq} fill="{c["empty"]}"/>')
        if lv:
            f0 = first[(col, row)] / steps * move / T
            f1 = min(f0 + 0.18 / T, 0.999)
            back0 = (move + 0.4 + (col / cols) * 1.2) / T
            back1 = min(back0 + 0.5 / T, 1)
            kt = f"0;{f0:.4f};{f1:.4f};{back0:.4f};{back1:.4f};1"
            o.append(f'<rect {sq} fill="{c["levels"][lv]}"><animate attributeName="opacity" '
                     f'values="1;1;0;0;1;1" keyTimes="{kt}" dur="{T:.2f}s" repeatCount="indefinite"/></rect>')
            # a small burst where it was eaten
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{c["pop"]}" opacity="0">'
                     f'<animate attributeName="opacity" values="0;0;.9;0;0" '
                     f'keyTimes="0;{f0:.4f};{min(f0 + .08 / T, .999):.4f};{min(f0 + .5 / T, .999):.4f};1" '
                     f'dur="{T:.2f}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="r" values="3;3;3;13;13" '
                     f'keyTimes="0;{f0:.4f};{min(f0 + .08 / T, .999):.4f};{min(f0 + .5 / T, .999):.4f};1" '
                     f'dur="{T:.2f}s" repeatCount="indefinite"/></circle>')

    # the snake: segments ride the same route, each a little behind the one before.
    # keyPoints hold every rider at the route's end during the pause.
    kp = f'keyPoints="0;1;1" keyTimes="0;{move / T:.4f};1" calcMode="linear"'
    nseg = BASE + GROW
    def tone(t):                                   # head colour to tail colour
        a = [int(c["body"][i:i + 2], 16) for i in (1, 3, 5)]
        b = [int(c["tail"][i:i + 2], 16) for i in (1, 3, 5)]
        return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))
    for i in reversed(range(1, nseg)):
        lag = i * SEG_GAP * STEP_S
        r = max(3.6, 7.4 - i * 0.13)
        vis = ""
        if i >= BASE:
            meal = (i - BASE)                      # appears after this many meals (scaled)
            idx = min(len(eaten) - 1, int(meal * len(eaten) / GROW))
            if idx < 0:
                continue
            t_on = (eaten[idx] * STEP_S + lag) / T
            vis = (f'<animate attributeName="opacity" values="0;0;1;1" '
                   f'keyTimes="0;{min(t_on, .998):.4f};{min(t_on + .002, .999):.4f};1" '
                   f'dur="{T:.2f}s" repeatCount="indefinite"/>')
        o.append(f'<circle r="{r:.1f}" fill="{tone(i / nseg)}" opacity="{0 if vis else 1}">{vis}'
                 f'<animateMotion dur="{T:.2f}s" begin="-{T - lag:.3f}s" repeatCount="indefinite" {kp}>'
                 f'<mpath href="#route"/></animateMotion></circle>')
    # the head, turned to face the way it moves
    o.append(f'<g><animateMotion dur="{T:.2f}s" repeatCount="indefinite" rotate="auto" {kp}>'
             f'<mpath href="#route"/></animateMotion>'
             f'<ellipse rx="9.2" ry="7.6" fill="{c["head"]}"/>'
             f'<circle cx="3.6" cy="-3.2" r="1.7" fill="{c["eye"]}"/>'
             f'<circle cx="3.6" cy="3.2" r="1.7" fill="{c["eye"]}"/>'
             f'<path d="M9,0 l4,-1.6 M9,0 l4,1.6" stroke="{c["head"]}" stroke-width="1.2" stroke-linecap="round"/>'
             f'</g>')

    # month names under the grid, at the first week of each month
    seen = set()
    for (col, row), (d, _, _) in sorted(cells.items()):
        key = (d.year, d.month)
        if d.day <= 7 and key not in seen and col > 0:
            seen.add(key)
            x, _ = xy((col, 0))
            _, mw = text_path("serif", d.strftime("%b"), 14, 0, 0, 0.06, wght=600)
            md, _ = text_path("serif", d.strftime("%b"), 14, x - mw / 2, GY + 7 * PITCH + 26, 0.06, wght=600)
            o.append(f'<path class="fade" d="{md}" fill="{c["mute"]}"/>')

    # caption, matching the meadow card
    td, _ = text_path("serif", "CONTRIBUTION  SNAKE", 15, 36, 38, 0.26, wght=700)
    jd, _ = text_path("jp", "蛇", 13, 36, 58, 0.2, wght=500)
    cap = f"{active} active days eaten · it grows with every one"
    _, cw = text_path("serif", cap, 17, 0, 0, 0.02, wght=600)
    cd, _ = text_path("serif", cap, 17, W - 36 - cw, 40, 0.02, wght=600)
    o.append(f'<g class="fade"><path d="{td}" fill="{c["ink"]}"/><path d="{jd}" fill="{c["mute"]}"/>'
             f'<path d="{cd}" fill="{c["mute"]}"/></g>')
    o.append('</g>')
    o.append(f'<rect x=".8" y=".8" width="{W - 1.6}" height="{H - 1.6}" rx="22" fill="none" '
             f'stroke="{c["line"]}" stroke-width="1.6"/>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    days = fetch()
    print(f"  {USER}: {len(days)} days, {sum(1 for _, lv, _ in days if lv)} active")
    dest = os.path.join(HERE, "..", "assets")
    write(os.path.join(dest, "snake-light.svg"), build(DAY, days))
    write(os.path.join(dest, "snake-dark.svg"), build(NIGHT, days))
