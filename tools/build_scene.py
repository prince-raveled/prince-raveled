"""The key visual: a cel-shaded anime meadow, drawn entirely from vector primitives.

Light theme renders the scene at golden hour; dark theme renders the same
composition at night. Nothing here is a raster image or a traced photograph --
every hill, cloud, leaf and silhouette is generated geometry.
"""
import math, os
from _core import DAY, NIGHT, text_path, letters, rng, write, HERE

W, H = 1200, 520
SUN = (992, 122, 52)          # cx, cy, r


# --------------------------------------------------------------- geometry
def smooth(points, close_to=None):
    """A path flowing through `points` via midpoint quadratics."""
    d = f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    for i in range(1, len(points) - 1):
        x, y = points[i]
        mx, my = (x + points[i + 1][0]) / 2, (y + points[i + 1][1]) / 2
        d += f" Q{x:.1f},{y:.1f} {mx:.1f},{my:.1f}"
    d += f" T{points[-1][0]:.1f},{points[-1][1]:.1f}"
    if close_to is not None:
        d += f" L{points[-1][0]:.1f},{close_to} L{points[0][0]:.1f},{close_to} Z"
    return d


def ridge(seed, y, amp, n=8):
    r = rng(seed)
    return [(-40 + (W + 80) * (i / n),
             y + r.uniform(-amp, amp) * (0.45 + 0.55 * math.sin((i / n) * 5.3)))
            for i in range(n + 1)]


def blob(cs, fill, dx=0.0, dy=0.0, ks=1.0, extra=""):
    """Union of circles -- the only honest way to draw a cumulus."""
    o = "".join(f'<circle cx="{x+dx:.1f}" cy="{y+dy:.1f}" r="{rad*ks:.1f}"/>' for x, y, rad in cs)
    return f'<g fill="{fill}"{extra}>{o}{"" }</g>'


def clip_of(cid, cs, ks=1.0, dx=0.0, dy=0.0, base=None):
    o = "".join(f'<circle cx="{x+dx:.1f}" cy="{y+dy:.1f}" r="{rad*ks:.1f}"/>' for x, y, rad in cs)
    if base:
        o += base
    return f'<clipPath id="{cid}">{o}</clipPath>'


# ------------------------------------------------------------------ cloud
def cumulus(seed, w, h):
    """Densely overlapping circles + a flat base: a cumulus, not a bunch of grapes."""
    r, out = rng(seed), []
    k = 9
    for i in range(k):                       # base row, spacing well under the radius
        t = i / (k - 1)
        out.append((-w / 2 + w * t, r.uniform(-1, 3), h * r.uniform(0.52, 0.64)))
    for i in range(5):                       # bulging crowns
        t = (i + 0.5) / 5
        out.append((-w * 0.34 + w * 0.68 * t + r.uniform(-14, 14),
                    -h * r.uniform(0.34, 0.62), h * r.uniform(0.56, 0.82)))
    for i in range(3):                       # small tufts to break the outline
        out.append((r.uniform(-w * 0.45, w * 0.45), -h * r.uniform(0.05, 0.3),
                    h * r.uniform(0.4, 0.55)))
    return out


def cloud(p, cid, cx, cy, w, h, seed, dur, delay, op="1"):
    cs = cumulus(seed, w, h)
    base = (f'<rect x="{-w/2-h*0.5:.0f}" y="{-h*0.05:.0f}" width="{w+h:.0f}" '
            f'height="{h*0.5:.0f}" rx="{h*0.22:.0f}"/>')
    return (
        f'<g transform="translate({cx},{cy})" opacity="{op}">'
        f'<g class="cloud" style="animation-duration:{dur}s;animation-delay:{delay}s">'
        f'{clip_of(cid, cs, base=base)}'
        f'{blob(cs, p["cloud_rim"], 7, -7, 1.02)}'          # sunward edge catches light
        f'{blob(cs, p["cloud_sh"], -7, 9, 1.02)}'           # shaded underside
        f'<g fill="{p["cloud"]}" fill-opacity="{p["cloud_op"]}">'
        + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}"/>' for x, y, rad in cs)
        + base + '</g>'
        f'<g clip-path="url(#{cid})">{blob(cs, p["cloud_sh"], -14, 30, 0.96)}</g>'
        f'</g></g>')


# -------------------------------------------------------------- sun / moon
def rays(p):
    cx, cy, _ = SUN
    r, wedges = rng(3), []
    for i in range(9):                       # a fan spilling down and to the left
        a = 96 + i * (112 / 8) + r.uniform(-4, 4)
        half, ln = r.uniform(1.4, 4.0), r.uniform(320, 560)
        a0, a1 = math.radians(a - half), math.radians(a + half)
        wedges.append(f'<path d="M0,0 L{ln*math.cos(a0):.0f},{ln*math.sin(a0):.0f} '
                      f'L{ln*math.cos(a1):.0f},{ln*math.sin(a1):.0f} Z"/>')
    return (f'<g transform="translate({cx},{cy})">'
            f'<g class="rays" fill="url(#rayg)">{"".join(wedges)}</g></g>')


def orb(p):
    cx, cy, rr = SUN
    o = [f'<circle class="glow" cx="{cx}" cy="{cy}" r="{rr*4.0:.0f}" fill="url(#halo)"/>']
    if p["night"]:
        o.append(f'<mask id="moonm"><circle cx="{cx}" cy="{cy}" r="{rr}" fill="#fff"/>'
                 f'<circle cx="{cx+rr*0.52:.0f}" cy="{cy-rr*0.34:.0f}" r="{rr*0.90:.0f}" '
                 f'fill="#000"/></mask>')
        o.append(f'<g mask="url(#moonm)"><circle cx="{cx}" cy="{cy}" r="{rr}" '
                 f'fill="{p["orb"]}"/>')
        for dx, dy, cr in ((-20, 14, 8), (-9, 27, 5), (-29, -10, 4)):
            o.append(f'<circle cx="{cx+dx}" cy="{cy+dy}" r="{cr}" fill="{p["sky_mid"]}" '
                     f'fill-opacity=".28"/>')
        o.append('</g>')
    else:
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="{p["orb"]}"/>')
    return "".join(o)


# ----------------------------------------------------------------- flyers
def birds(p, seed=17, n=8):
    r, out = rng(seed), []
    for _ in range(n):
        s, y = r.uniform(0.45, 1.1), r.uniform(90, 250)
        dur = r.uniform(26, 46)
        out.append(
            f'<g transform="translate({W + 90},{y:.0f})">'
            f'<g class="fly" style="animation-duration:{dur:.0f}s;'
            f'animation-delay:{-r.uniform(0, dur):.0f}s;--dy:{r.uniform(-40,52):.0f}px">'
            f'<g class="flap" style="animation-duration:{r.uniform(.9,1.5):.2f}s" '
            f'transform="scale({s:.2f})">'
            f'<path d="M0,0 Q7,-8 14,-1 Q21,-8 28,0" fill="none" '
            f'stroke="{p["figure"] if not p["night"] else p["rim"]}" stroke-opacity=".55" '
            f'stroke-width="2.2" stroke-linecap="round"/></g></g></g>')
    return "".join(out)


def stars(p, seed=91, n=110):
    r, out = rng(seed), []
    for _ in range(n):
        out.append(f'<circle class="tw" cx="{r.uniform(0,W):.0f}" cy="{r.uniform(4,350):.0f}" '
                   f'r="{r.uniform(.7,2.2):.1f}" fill="{p["spark"]}" '
                   f'style="animation-duration:{r.uniform(2.4,6):.1f}s;'
                   f'animation-delay:{-r.uniform(0,6):.1f}s"/>')
    for _ in range(8):
        x, y, k = r.uniform(40, W - 40), r.uniform(20, 300), r.uniform(5, 9)
        out.append(f'<path class="tw" d="M{x:.0f},{y-k:.0f} Q{x:.0f},{y:.0f} {x+k:.0f},{y:.0f} '
                   f'Q{x:.0f},{y:.0f} {x:.0f},{y+k:.0f} Q{x:.0f},{y:.0f} {x-k:.0f},{y:.0f} '
                   f'Q{x:.0f},{y:.0f} {x:.0f},{y-k:.0f}Z" fill="{p["spark"]}" '
                   f'style="animation-duration:{r.uniform(3,7):.1f}s;'
                   f'animation-delay:{-r.uniform(0,7):.1f}s"/>')
    return "".join(out)


def fireflies(p, seed=55, n=30):
    r, out = rng(seed), []
    for _ in range(n):
        out.append(
            f'<g transform="translate({r.uniform(20,W-20):.0f},{r.uniform(388,H-8):.0f})">'
            f'<g class="fly2" style="animation-duration:{r.uniform(7,16):.1f}s;'
            f'animation-delay:{-r.uniform(0,16):.1f}s;--fx:{r.uniform(-70,70):.0f}px;'
            f'--fy:{r.uniform(-52,-16):.0f}px">'
            f'<circle r="7" fill="{p["spark"]}" fill-opacity=".12"/>'
            f'<circle r="2.1" fill="{p["spark"]}"/></g></g>')
    return "".join(out)


# ------------------------------------------------------------------- tree
CANOPY = [(0, -112, 46), (-44, -100, 36), (46, -102, 35), (-24, -150, 38),
          (28, -146, 35), (0, -176, 29), (-70, -80, 27), (70, -82, 26),
          (0, -86, 44), (-52, -132, 25), (54, -130, 24)]


def tree(p, x, ybase, s=1.0, tag="t1"):
    g = [f'<g transform="translate({x},{ybase}) scale({s})">']
    g.append(f'<ellipse cx="-6" cy="2" rx="54" ry="8" fill="{p["hill_near_sh"]}" '
             f'fill-opacity=".45"/>')
    g.append(f'<path d="M-11,0 C-9,-26 -10,-44 -15,-62 L-6,-66 C-3,-52 -2,-40 -2,-28 '
             f'L3,-28 C3,-42 5,-56 11,-70 L18,-64 C12,-48 10,-30 11,0 Z" fill="{p["trunk"]}"/>')
    g.append(f'<path d="M-5,-52 C-18,-62 -30,-72 -40,-84 L-34,-89 C-24,-77 -13,-66 -3,-58 Z" '
             f'fill="{p["trunk"]}"/>')
    g.append(f'<path d="M5,-58 C16,-70 28,-80 39,-88 L43,-82 C32,-74 20,-64 10,-54 Z" '
             f'fill="{p["trunk"]}"/>')
    g.append(clip_of(f"cnp{tag}", CANOPY))
    g.append('<g class="canopy">')
    g.append(blob(CANOPY, p["tree_mid"]))
    g.append(f'<g clip-path="url(#cnp{tag})">'
             + blob(CANOPY, p["tree_dark"], -22, 30, 0.98)
             + blob(CANOPY, p["tree_hi"], 20, -22, 0.60) + '</g>')
    for cx, cy, cr in CANOPY:                # scalloped leaf edge, the Ghibli tell
        g.append(f'<circle cx="{cx}" cy="{cy}" r="{cr}" fill="none" '
                 f'stroke="{p["tree_dark"]}" stroke-opacity=".22" stroke-width="1.6"/>')
    g.append("</g></g>")
    return "".join(g)


def far_trees(p, seed, ybase, n, fill, op, x0, x1, s=0.16):
    """Distant tree line -- reads as depth, costs almost nothing."""
    r, out = rng(seed), []
    for i in range(n):
        x = x0 + (x1 - x0) * (i + r.random() * 0.8) / n
        k = s * r.uniform(0.75, 1.35)
        out.append(f'<g transform="translate({x:.0f},{ybase + r.uniform(-5,5):.0f}) scale({k:.2f})">'
                   + blob(CANOPY, fill, 0, 0, 1, f' fill-opacity="{op}"')
                   + f'<rect x="-9" y="-10" width="18" height="34" fill="{fill}" '
                     f'fill-opacity="{op}"/></g>')
    return "".join(out)


# ----------------------------------------------------------------- figure
def figure(p, x, ybase, s=1.0):
    """Someone standing in the wind with a camera. Read as a silhouette, so the
    outline does all the work: hair off the shoulder, coat hem lifting, feet apart."""
    hair = (
        # hair: mass over the crown, streaming to the right on the wind
        '<path d="M-10,-95 C-11.6,-105.6 -2.6,-112 5,-110.6 C13.6,-109 17,-101.6 15.4,-94 '
        'C21,-95.6 27,-94.4 33,-91 C25,-90.6 18.6,-88.4 13.4,-84.6 C15,-90 14,-94.6 11.4,-97 '
        'C9,-99.2 4,-100 -0.6,-98.6 C-4.4,-97.4 -7.4,-96 -10,-95 Z"/>'
    )
    hem = '<path d="M11,-53 C19,-51.6 26,-48 32,-42.6 C23,-45 16,-45.6 11.6,-45.4 Z"/>'
    body = (
        # head + neck
        '<path d="M-8.4,-92.5 C-8.4,-101 -1.6,-105.5 3.4,-104.5 C9,-103.4 11.6,-98.4 11,-92 '
        'C10.6,-87.6 9,-84.4 6.6,-82.4 L7,-77 L-3,-77 L-2.6,-83 C-6,-85 -8.4,-88 -8.4,-92.5 Z"/>'
        '<path d="M-9,-94 C-12.6,-88 -13.6,-82 -12.6,-76 L-7,-79 C-8.4,-84 -8.6,-89 -7.4,-93 Z"/>'
        # torso / coat, hem flaring downwind
        '<path d="M-9,-79 C-13,-70 -14.4,-58 -13.6,-45 C-6,-42.4 4,-42.4 12,-45 '
        'C13,-58 11.6,-70 8,-79 Z"/>'
        # arms
        '<path d="M-9.4,-76 C-14.6,-66 -16.4,-56 -15.4,-46.6 L-10.6,-47.6 '
        'C-11.4,-56.4 -10.4,-65 -7.4,-73 Z"/>'
        '<path d="M8,-76 C13.4,-67 15.4,-58.6 14.6,-50.6 L9.6,-51.6 '
        'C10.2,-59 9,-66.4 6.4,-73.4 Z"/>'
        # legs
        '<path d="M-11.6,-45 C-12.6,-30 -11.6,-14 -10.4,0 L-2.6,0 C-2.6,-15 -2.4,-30 -3,-45 Z"/>'
        '<path d="M2,-45 C1.6,-30 2.6,-14 4,0 L11.4,0 C11.6,-15 11,-30 10,-45 Z"/>'
        '<path d="M-12.6,0 L-1.4,0 L-1.4,3 L-13.6,3 Z"/>'
        '<path d="M3,0 L12.6,0 L13.6,3 L2.6,3 Z"/>'
        # camera at the hip + strap across the chest
        '<path d="M12,-60 L24,-60 L25,-51 L11,-51 Z"/>'
        '<circle cx="18" cy="-55.5" r="3.4"/>'
        '<path d="M-8,-76 C0,-71 8,-70 14,-61" fill="none" stroke-width="2.6"/>'
    )
    alive = f'{body}<g class="hair">{hair}</g><g class="hem">{hem}</g>'
    return (f'<g transform="translate({x},{ybase}) scale({s})">'
            f'<g fill="{p["rim"]}" stroke="{p["rim"]}" fill-opacity=".9" '
            f'transform="translate(3,-3)">{alive}</g>'
            f'<g fill="{p["figure"]}" stroke="{p["figure"]}">{alive}</g></g>')


# --------------------------------------------------------------- ground fx
def tufts(p, seed, ybase, count, hmin, hmax, fill, op, x0=-20, x1=W + 20):
    r, out = rng(seed), []
    for i in range(count):
        x = x0 + (x1 - x0) * (i + r.random() * 0.9) / count
        h = r.uniform(hmin, hmax)
        lean = r.uniform(-0.45, 0.45) * h
        w = max(1.2, h * 0.05)
        out.append(
            f'<g transform="translate({x:.0f},{ybase + r.uniform(-4,8):.0f})">'
            f'<path class="blade" d="M{-w:.1f},0 Q{lean*0.2:.1f},{-h*0.5:.1f} '
            f'{lean:.1f},{-h:.1f} Q{lean*0.05:.1f},{-h*0.48:.1f} {w:.1f},0 Z" '
            f'fill="{fill}" fill-opacity="{op}" '
            f'style="animation-duration:{r.uniform(3.2,6.4):.1f}s;'
            f'animation-delay:{-r.uniform(0,7):.1f}s"/></g>')
    return "".join(out)


def wind(p, seed=8, n=10):
    r, out = rng(seed), []
    for _ in range(n):
        y, ln = r.uniform(398, H - 10), r.uniform(130, 320)
        dur = r.uniform(6, 13)
        out.append(
            f'<g transform="translate(-{ln+90:.0f},{y:.0f})">'
            f'<g class="gust" style="animation-duration:{dur:.1f}s;'
            f'animation-delay:{-r.uniform(0,dur):.1f}s">'
            f'<path d="M0,0 Q{ln*0.5:.0f},-8 {ln:.0f},0" fill="none" '
            f'stroke="{p["meadow_lite"]}" stroke-opacity=".5" stroke-width="2.6" '
            f'stroke-linecap="round"/></g></g>')
    return "".join(out)


def petals(p, seed=61, n=18):
    r, out = rng(seed), []
    col = p["spark"] if p["night"] else p["cloud"]
    for _ in range(n):
        y, dur, sc = r.uniform(60, 480), r.uniform(16, 34), r.uniform(0.5, 1.2)
        out.append(
            f'<g transform="translate({W+50},{y:.0f})">'
            f'<g class="drift" style="animation-duration:{dur:.0f}s;'
            f'animation-delay:{-r.uniform(0,dur):.0f}s;--dy:{r.uniform(60,190):.0f}px;'
            f'--sp:{r.choice([-1,1])*r.uniform(240,620):.0f}deg">'
            f'<ellipse rx="{5.4*sc:.1f}" ry="{2.6*sc:.1f}" fill="{col}" '
            f'fill-opacity="{r.uniform(.35,.8):.2f}"/></g></g>')
    return "".join(out)


# ------------------------------------------------------------ depth layers
def mountain_range(p, seed, base, n, hmin, hmax, fill, shade, snow_from, x0=-70, x1=W + 70):
    """Jagged peaks with a cel-shaded shadow face and snow on the tall ones.
    Peaks are kept low on the left so they never fight the title."""
    r, pts = rng(seed), []
    for i in range(2 * n + 1):
        x = x0 + (x1 - x0) * i / (2 * n) + r.uniform(-18, 18)
        lift = 0.35 + 0.65 * max(0.0, min(1.0, (x - 120) / 760))
        h = r.uniform(hmin, hmax) * lift
        pts.append((x, base - (h if i % 2 else h * r.uniform(0.18, 0.4))))
    d = f"M{x0},{H} " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in pts) + f" L{x1},{H} Z"
    out = [f'<path d="{d}" fill="{fill}"/>']
    for k in range(1, len(pts) - 1, 2):
        (lx, ly), (px, py), (rx, ry) = pts[k - 1], pts[k], pts[k + 1]
        # shadow face: the light comes from the upper right
        out.append(f'<path d="M{px:.1f},{py:.1f} L{lx:.1f},{ly:.1f} L{lx + (px - lx) * 0.55:.1f},{base + 30:.1f} '
                   f'L{px + 6:.1f},{base + 30:.1f} Z" fill="{shade}"/>')
        if base - py > snow_from:            # snow cap with a ragged lower edge
            t = 0.24
            a = (px + (lx - px) * t, py + (ly - py) * t)
            b = (px + (rx - px) * t, py + (ry - py) * t)
            zig = " ".join(f"L{a[0] + (b[0] - a[0]) * j / 5:.1f},{max(a[1], b[1]) + (7 if j % 2 else -2):.1f}"
                           for j in range(1, 5))
            out.append(f'<path d="M{px:.1f},{py:.1f} L{b[0]:.1f},{b[1]:.1f} {zig} L{a[0]:.1f},{a[1]:.1f} Z" '
                       f'fill="{p["snow"]}"/>')
            out.append(f'<path d="M{px:.1f},{py:.1f} L{a[0]:.1f},{a[1]:.1f} L{px - 2:.1f},{py + (a[1] - py) * 1.4:.1f} Z" '
                       f'fill="{p["snow_sh"]}"/>')
    return "".join(out)


def mist(p, items):
    """Soft banks of valley mist drifting between the ridges."""
    return "".join(
        f'<ellipse class="mist" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#mistg)" '
        f'style="animation-duration:{dur}s;animation-delay:-{dl}s;--m:{m}px"/>'
        for cx, cy, rx, ry, dur, dl, m in items)


def falling_leaves(p, seed=29, n=6):
    """Leaves let go of the tree and tumble away downwind."""
    r, out = rng(seed), []
    for _ in range(n):
        x, y = r.uniform(950, 1095), r.uniform(285, 360)
        dur = r.uniform(9, 15)
        out.append(
            f'<g transform="translate({x:.0f},{y:.0f})">'
            f'<g class="leaf" style="animation-duration:{dur:.1f}s;animation-delay:{-r.uniform(0, dur):.1f}s;'
            f'--lx:{-r.uniform(150, 300):.0f}px;--ly:{r.uniform(110, 170):.0f}px;'
            f'--lr:{r.choice([-1, 1]) * r.uniform(300, 640):.0f}deg">'
            f'<path d="M0,0 C3,-5 10,-6 13,-3 C10,1 4,3 0,0 Z" fill="{p["tree_hi"]}"/>'
            f'<path d="M0,0 C4,-1 9,-2 13,-3" fill="none" stroke="{p["tree_dark"]}" stroke-width=".8"/>'
            f'</g></g>')
    return "".join(out)


def meteors(p):
    """Two shooting stars on long, out-of-step cycles."""
    out = []
    for x, y, rot, dur, dl in ((760, 26, 152, 11, 3), (1150, 52, 160, 17, 11)):
        out.append(
            f'<g transform="translate({x},{y}) rotate({rot})">'
            f'<g class="meteor" style="animation-duration:{dur}s;animation-delay:{dl}s">'
            f'<path d="M0,0 L-150,0" stroke="url(#mtg)" stroke-width="2.2" stroke-linecap="round"/>'
            f'<circle r="2.4" fill="{p["meteor"]}"/></g></g>')
    return "".join(out)


def seeds(p, seed=37, n=10):
    """Dandelion seeds lifting off the meadow and riding the light."""
    r, out = rng(seed), []
    for _ in range(n):
        dur = r.uniform(15, 26)
        spokes = "".join(
            f'<path d="M0,0 L{6 * math.cos(math.radians(a)):.1f},{-6 * math.sin(math.radians(a)):.1f}" />'
            for a in (40, 65, 90, 115, 140))
        out.append(
            f'<g transform="translate({r.uniform(380, 1180):.0f},{r.uniform(440, 505):.0f})">'
            f'<g class="seed" style="animation-duration:{dur:.1f}s;animation-delay:{-r.uniform(0, dur):.1f}s;'
            f'--sx:{-r.uniform(160, 420):.0f}px;--sy:{-r.uniform(220, 360):.0f}px">'
            f'<g stroke="{p["seed"]}" stroke-opacity=".8" stroke-width=".9" fill="none">{spokes}'
            f'<path d="M0,0 L0,7"/></g><circle cy="7.5" r="1.3" fill="{p["seed"]}"/></g></g>')
    return "".join(out)


def foreground(p):
    """Tall dark grass right against the lens in both lower corners. It moves
    most in the parallax drift, which is what sells the depth."""
    r, out = rng(88), []
    for x0, x1, k, hmin, hmax in ((-50, 170, 9, 60, 128), (1070, 1250, 10, 90, 186)):
        for i in range(k):
            x = x0 + (x1 - x0) * (i + r.random() * 0.8) / k
            h = r.uniform(hmin, hmax)
            lean = r.uniform(-0.3, 0.42) * h
            w = max(3.0, h * 0.045)
            out.append(
                f'<g transform="translate({x:.0f},{H + 12})">'
                f'<path class="blade" d="M{-w:.1f},0 Q{lean * 0.2:.1f},{-h * 0.5:.1f} {lean:.1f},{-h:.1f} '
                f'Q{lean * 0.05:.1f},{-h * 0.48:.1f} {w:.1f},0 Z" fill="{p["fg"]}" fill-opacity="{p["fg_op"]}" '
                f'style="animation-duration:{r.uniform(4.5, 7.5):.1f}s;animation-delay:{-r.uniform(0, 7):.1f}s"/></g>')
    return "".join(out)


def lake(p):
    """A still lake in the valley: the sky upside down, a glitter path under
    the sun (or moon), and slow ripple lines."""
    cx, cy, rx, ry = 560, 430, 210, 15
    out = [f'<ellipse cx="{cx}" cy="{cy + 2}" rx="{rx + 8}" ry="{ry + 4}" fill="{p["hill_mid_sh"]}"/>',
           f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#lakeg)"/>',
           f'<clipPath id="lakec"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/></clipPath>',
           '<g clip-path="url(#lakec)">',
           # the far shore and its trees, reflected upside down along the top edge
           f'<ellipse cx="{cx}" cy="{cy - ry * 0.85:.1f}" rx="{rx * 1.02:.0f}" ry="{ry * 0.5:.1f}" '
           f'fill="{p["hill_mid_sh"]}" fill-opacity=".55"/>',
           f'<ellipse cx="{cx}" cy="{cy + ry * 0.9:.1f}" rx="{rx * 0.9:.0f}" ry="{ry * 0.22:.1f}" '
           f'fill="{p["sky_hi"]}" fill-opacity=".35"/>']
    r = rng(44)
    # glitter: short bright dashes that blink out of step
    for _ in range(22):
        x = cx + r.uniform(-rx * 0.9, rx * 0.9)
        y = cy + r.uniform(-ry * 0.7, ry * 0.7)
        ln = r.uniform(6, 20)
        out.append(f'<rect class="glint" x="{x:.0f}" y="{y:.1f}" width="{ln:.0f}" height="1.4" rx=".7" '
                   f'fill="{p["orb"]}" style="animation-duration:{r.uniform(1.6, 3.4):.1f}s;'
                   f'animation-delay:{-r.uniform(0, 3):.1f}s"/>')
    # ripples drifting across
    for i in range(3):
        out.append(f'<path class="ripple" d="M{cx - rx},{cy - 6 + i * 6} q60,-3 120,0 t120,0 t120,0 t120,0" '
                   f'fill="none" stroke="{p["sky_hi"]}" stroke-opacity=".35" stroke-width="1" '
                   f'style="animation-delay:{-i * 2.3:.1f}s"/>')
    out.append('</g>')
    return "".join(out)


def cloud_shadows(p):
    """Shadows of clouds sliding over the land, the way they do on a bright day."""
    return ('<g clip-path="url(#land)">' + "".join(
        f'<ellipse class="cshadow" cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{p["hill_near_sh"]}" '
        f'fill-opacity=".26" style="animation-duration:{d}s;animation-delay:-{dl}s"/>'
        for x, y, rx, ry, d, dl in ((900, 420, 280, 30, 70, 0), (300, 470, 340, 36, 90, 40))) + '</g>')


def wind_waves(p):
    """Bright bands rolling through the long grass when the wind gusts."""
    return "".join(
        f'<ellipse class="wave" cx="-260" cy="{y}" rx="230" ry="{ry}" fill="{p["meadow_lite"]}" '
        f'fill-opacity="{op}" style="animation-duration:{d}s;animation-delay:-{dl}s"/>'
        for y, ry, op, d, dl in ((488, 16, ".34", 11, 0), (505, 20, ".28", 14, 6), (470, 12, ".22", 17, 10)))


def train(p, ridge_d):
    """A little train running along the far ridge. Each car follows the same
    curve a beat behind the one in front, so it bends with the hill."""
    out = []
    win = p["orb"] if p["night"] else p["hill_far"]
    body = p["hill_far_sh"] if not p["night"] else "#0b1424"
    for i in range(6):
        w = 26 if i else 30
        car = (f'<rect x="{-w / 2}" y="-11" width="{w}" height="9" rx="2.2" fill="{body}"/>'
               + "".join(f'<rect x="{-w / 2 + 4 + k * 6}" y="-9" width="3" height="3" fill="{win}" '
                         f'fill-opacity="{".95" if p["night"] else ".6"}"/>' for k in range(w // 6 - 1)))
        if i == 0:
            car += f'<rect x="{w / 2 - 6}" y="-16" width="4" height="6" fill="{body}"/>'
        # left to right; car 0 (the engine) leads, the rest trail ~29px apart
        out.append(f'<g>{car}<animateMotion dur="34s" repeatCount="indefinite" rotate="auto" '
                   f'calcMode="linear" begin="{-(5 - i) * 0.78 - 4:.2f}s" path="{ridge_d}"/></g>')
    return "".join(out)


STYLE = """<style>
.glint{animation-name:gl2;animation-timing-function:ease-in-out;animation-iteration-count:infinite}
@keyframes gl2{0%,100%{opacity:0}50%{opacity:.95}}
.ripple{animation:rp 7s linear infinite}
@keyframes rp{from{transform:translateX(0)}to{transform:translateX(-120px)}}
.cshadow{animation-name:cs;animation-timing-function:linear;animation-iteration-count:infinite}
@keyframes cs{from{transform:translateX(520px)}to{transform:translateX(-1300px)}}
.wave{animation-name:wv;animation-timing-function:cubic-bezier(.4,0,.6,1);animation-iteration-count:infinite}
@keyframes wv{0%{transform:translateX(0);opacity:0}10%,70%{opacity:1}100%{transform:translateX(1760px);opacity:0}}
/* a slow camera drift: far layers barely move, near ones move most */
.px{animation:pan 26s ease-in-out infinite}
@keyframes pan{0%,100%{transform:translateX(calc(var(--a) * -1))}50%{transform:translateX(var(--a))}}
.mist{animation-name:mi;animation-timing-function:ease-in-out;animation-iteration-count:infinite;
 animation-direction:alternate}
@keyframes mi{from{transform:translateX(calc(var(--m) * -1))}to{transform:translateX(var(--m))}}
.canopy{animation:cn 7s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
@keyframes cn{0%,100%{transform:rotate(-1.1deg)}50%{transform:rotate(1.4deg)}}
.hair{animation:hr 1.7s ease-in-out infinite;transform-box:fill-box;transform-origin:0% 50%}
@keyframes hr{0%,100%{transform:rotate(-2deg) scaleX(.97)}50%{transform:rotate(3deg) scaleX(1.04)}}
.hem{animation:hm 1.3s ease-in-out infinite;transform-box:fill-box;transform-origin:0% 30%}
@keyframes hm{0%,100%{transform:scaleX(.86) rotate(-3deg)}50%{transform:scaleX(1.12) rotate(4deg)}}
.leaf{animation-name:lf;animation-timing-function:linear;animation-iteration-count:infinite}
@keyframes lf{0%{transform:translate(0,0) rotate(0);opacity:0}8%{opacity:1}
 85%{opacity:1}100%{transform:translate(var(--lx),var(--ly)) rotate(var(--lr));opacity:0}}
.meteor{animation-name:mt;animation-timing-function:cubic-bezier(.3,.6,.4,1);animation-iteration-count:infinite;
 animation-fill-mode:both;opacity:0}
@keyframes mt{0%{transform:translateX(0);opacity:0}1.5%{opacity:1}
 9%{transform:translateX(560px);opacity:0}100%{transform:translateX(560px);opacity:0}}
.seed{animation-name:sd;animation-timing-function:ease-in-out;animation-iteration-count:infinite}
@keyframes sd{0%{transform:translate(0,0) rotate(-8deg);opacity:0}12%{opacity:.85}
 50%{transform:translate(calc(var(--sx) * .5),calc(var(--sy) * .55)) rotate(10deg)}
 88%{opacity:.85}100%{transform:translate(var(--sx),var(--sy)) rotate(-6deg);opacity:0}}
.cloud{animation-name:cl;animation-timing-function:linear;animation-iteration-count:infinite}
@keyframes cl{from{transform:translateX(0)}to{transform:translateX(-1500px)}}
.rays{animation:ray 11s ease-in-out infinite}
@keyframes ray{0%,100%{opacity:.75;transform:rotate(-1.6deg)}50%{opacity:1;transform:rotate(1.6deg)}}
.glow{animation:gl 8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 50%}
@keyframes gl{0%,100%{opacity:.82;transform:scale(1)}50%{opacity:1;transform:scale(1.06)}}
.blade{animation-name:sway;animation-timing-function:ease-in-out;
 animation-iteration-count:infinite;transform-box:fill-box;transform-origin:50% 100%}
@keyframes sway{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3.6deg)}}
.fly{animation-name:fl;animation-timing-function:linear;animation-iteration-count:infinite}
@keyframes fl{from{transform:translate(0,0)}to{transform:translate(-1380px,var(--dy))}}
.flap{animation-name:fp;animation-timing-function:ease-in-out;animation-iteration-count:infinite;
 transform-box:fill-box;transform-origin:50% 100%}
@keyframes fp{0%,100%{transform:scaleY(1)}50%{transform:scaleY(.45)}}
.tw{animation-name:tw;animation-timing-function:ease-in-out;animation-iteration-count:infinite}
@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}
.fly2{animation-name:ff;animation-timing-function:ease-in-out;animation-iteration-count:infinite}
@keyframes ff{0%{transform:translate(0,0);opacity:0}
 20%,70%{opacity:1}100%{transform:translate(var(--fx),var(--fy));opacity:0}}
.gust{animation-name:gu;animation-timing-function:ease-in;animation-iteration-count:infinite}
@keyframes gu{0%{transform:translateX(0);opacity:0}
 15%,60%{opacity:.85}100%{transform:translateX(1560px);opacity:0}}
.drift{animation-name:dr;animation-timing-function:linear;animation-iteration-count:infinite}
@keyframes dr{from{transform:translate(0,0) rotate(0)}
 to{transform:translate(-1330px,var(--dy)) rotate(var(--sp))}}
.ltr{animation:rise 1s cubic-bezier(.22,.68,.28,1) both}
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:translateY(0)}}
.fade{animation:fin 1.2s ease both}
@keyframes fin{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


def build(p):
    o = []
    A = o.append
    n = p["night"]
    cx, cy, _ = SUN

    A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-label="Prince Kumar — an illustrated meadow at '
      f'{"night" if n else "golden hour"}">')
    A(f'''<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="{p['sky_hi']}"/><stop offset="52%" stop-color="{p['sky_mid']}"/>
 <stop offset="100%" stop-color="{p['sky_low']}"/></linearGradient>
<radialGradient id="halo"><stop offset="0%" stop-color="{p['orb_glow']}" stop-opacity="{p['orb_glow_op']}"/>
 <stop offset="55%" stop-color="{p['orb_glow']}" stop-opacity="{float(p['orb_glow_op'])*.34:.2f}"/>
 <stop offset="100%" stop-color="{p['orb_glow']}" stop-opacity="0"/></radialGradient>
<radialGradient id="rayg" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="540">
 <stop offset="0%" stop-color="{p['orb']}" stop-opacity="{float(p['ray_op'])*1.7:.3f}"/>
 <stop offset="52%" stop-color="{p['orb']}" stop-opacity="{float(p['ray_op'])*.85:.3f}"/>
 <stop offset="100%" stop-color="{p['orb']}" stop-opacity="0"/></radialGradient>
<filter id="ts" x="-25%" y="-25%" width="150%" height="150%">
 <feDropShadow dx="0" dy="3" stdDeviation="6" flood-color="{p['title_sh']}"/></filter>
<linearGradient id="scrim" x1="0" y1="0" x2="1" y2="0">
 <stop offset="0%" stop-color="{p['scrim']}" stop-opacity="{p['scrim_op']}"/>
 <stop offset="58%" stop-color="{p['scrim']}" stop-opacity="{float(p['scrim_op'])*.45:.3f}"/>
 <stop offset="100%" stop-color="{p['scrim']}" stop-opacity="0"/></linearGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<radialGradient id="mistg"><stop offset="0%" stop-color="{p['mist']}" stop-opacity="{p['mist_op']}"/>
 <stop offset="62%" stop-color="{p['mist']}" stop-opacity="{float(p['mist_op'])*.45:.2f}"/>
 <stop offset="100%" stop-color="{p['mist']}" stop-opacity="0"/></radialGradient>
<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="{p['sky_low']}" stop-opacity="0"/>
 <stop offset="100%" stop-color="{p['sky_low']}" stop-opacity=".78"/></linearGradient>
<linearGradient id="lakeg" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="{p['sky_low']}"/><stop offset="55%" stop-color="{p['sky_mid']}"/>
 <stop offset="100%" stop-color="{p['sky_hi']}"/></linearGradient>
<clipPath id="land"><rect y="372" width="{W}" height="{H - 372}"/></clipPath>
<linearGradient id="mtg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="-150" y2="0">
 <stop offset="0%" stop-color="{p['meteor']}" stop-opacity="1"/>
 <stop offset="100%" stop-color="{p['meteor']}" stop-opacity="0"/></linearGradient>
</defs>''')
    A(STYLE)
    A('<g clip-path="url(#frame)">')

    A(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    if n:
        A(stars(p))
    A(orb(p))
    A(rays(p))

    # ---- far plane: two mountain ranges in the haze, with valley mist
    A('<g class="px" style="--a:3px">')
    A(mountain_range(p, 909, 372, 7, 96, 168, p["mtn_far"], p["mtn_sh"], 112))
    A(f'<rect y="250" width="{W}" height="140" fill="url(#haze)"/>')
    A(mountain_range(p, 818, 384, 9, 44, 96, p["mtn_near"], p["mtn_sh"], 82))
    A(mist(p, ((420, 368, 560, 26, 34, 6, 46), (1010, 380, 460, 22, 28, 15, 38))))
    A('</g>')

    # clouds kept clear of the title block on the left
    A(cloud(p, "cA", 322, 44, 168, 34, 21, 165, -40, ".78"))
    A(cloud(p, "cB", 1070, 58, 250, 52, 33, 130, -20))
    A(cloud(p, "cC", 660, 112, 320, 76, 42, 200, -80))
    A(cloud(p, "cD", 830, 244, 230, 34, 57, 118, -34, ".72"))
    A(cloud(p, "cE", 1150, 206, 160, 26, 66, 145, -100, ".62"))

    if not n:
        A(birds(p))

    # ---- land: cel-shaded bands, each with a fold shadow under its crest.
    # Each band is its own parallax plane, nearer planes drifting further.
    for seed, y, amp, fill, sh, sy, drift in (
            (101, 366, 12, p["hill_far"], p["hill_far_sh"], 26, 6),
            (202, 402, 16, p["hill_mid"], p["hill_mid_sh"], 32, 11),
            (303, 444, 14, p["hill_near"], p["hill_near_sh"], 28, 17)):
        A(f'<g class="px" style="--a:{drift}px">')
        A(f'<path d="{smooth(ridge(seed, y, amp), H + 10)}" fill="{fill}"/>')
        if seed == 101:
            A(far_trees(p, 71, y + 10, 26, p["hill_far_sh"], ".85", -20, W + 20, 0.15))
        if seed == 202:
            A(far_trees(p, 72, y + 12, 14, p["hill_mid_sh"], ".9", 60, W - 40, 0.24))
        A(f'<path d="{smooth([(x, yy + sy) for x, yy in ridge(seed + 7, y, amp * .7)], H + 10)}" '
          f'fill="{sh}"/>')
        if seed == 101:
            crest = ridge(seed, y, amp)
            A(train(p, smooth([(x, yy + 4) for x, yy in crest])))
            A(mist(p, ((300, 412, 400, 18, 31, 9, 34),)))
        if seed == 202:
            A(lake(p))
        if seed == 303:
            A(tree(p, 1020, 448, 1.05))
            A(figure(p, 852, 452, 1.22))
            A(tufts(p, 404, 450, 74, 8, 20, p["hill_near_sh"], ".7"))
            A(falling_leaves(p))
        A('</g>')
    if not n:
        A(cloud_shadows(p))

    A('<g class="px" style="--a:25px">')
    A(f'<path d="{smooth(ridge(404, 478, 11), H + 10)}" fill="{p["meadow"]}"/>')
    A(wind_waves(p))
    A(wind(p))
    A(tufts(p, 505, H + 2, 96, 20, 54, p["meadow_sh"], ".85", -60, W + 60))
    A(tufts(p, 606, H + 6, 48, 34, 80, p["meadow_sh"], "1", -60, W + 60))
    if n:
        A(fireflies(p))
    A('</g>')
    A(seeds(p) if not n else meteors(p))
    A(petals(p))
    A(f'<g class="px" style="--a:38px">{foreground(p)}</g>')

    A(f'<rect width="640" height="{H}" fill="url(#scrim)"/>')

    # ---- title card
    d, _ = text_path("serif-italic", "Bioinformatics  ·  Data  ·  Visual Craft",
                     27, 76, 122, 0.05, wght=600)
    A(f'<g class="fade" style="animation-delay:.2s" filter="url(#ts)">'
      f'<path d="{d}" fill="{p["kicker"]}"/></g>')

    for row, (word, base) in enumerate((("PRINCE", 214), ("KUMAR", 300))):
        gl, _ = letters("display", word, 92, 76, base, 0.062)
        for j, g in enumerate(gl):
            A(f'<g class="ltr" style="animation-delay:{.4 + row*.3 + j*.055:.2f}s" '
              f'filter="url(#ts)"><path d="{g["d"]}" fill="{p["title"]}"/></g>')

    jd, jw = text_path("jp", "プリンス・クマール", 20, 78, 340, 0.2, wght=500)
    A(f'<g class="fade" style="animation-delay:1.5s" filter="url(#ts)">'
      f'<path d="{jd}" fill="{p["title"]}" fill-opacity=".8"/>'
      f'<rect x="{78+jw+16}" y="333" width="132" height="1.4" fill="{p["title"]}" '
      f'fill-opacity=".45"/></g>')

    A('</g>')
    A(f'<rect x=".8" y=".8" width="{W-1.6}" height="{H-1.6}" rx="16" fill="none" '
      f'stroke="{p["figure"] if not n else p["rim"]}" stroke-opacity=".2" stroke-width="1.6"/>')
    A("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------- time-lapse
# One scene that lives through a whole day: golden hour -> sunset -> blue hour
# -> night -> dawn -> golden hour, on a 40 s loop.
#
# The trick is cinema's "day for night": the land is drawn once, in the day
# palette, and a single tint layer multiplies over it, moving through warm
# orange, dusk violet, night navy and dawn pink. That is one extra layer, not
# a second copy of the scene, so it stays as smooth as the still version.
# Things that give off light (stars, moon, fireflies, train windows, meteors)
# sit ABOVE the tint, so they glow when it darkens.
CYCLE = 40.0
TINT_NIGHT = "#1b2752"


def starfield(seed=91, n=120):
    """Stars only in the open sky, above the mountain tops."""
    r, out = rng(seed), []
    for _ in range(n):
        out.append(f'<circle class="tw" cx="{r.uniform(0, W):.0f}" cy="{r.uniform(4, 196):.0f}" '
                   f'r="{r.uniform(.7, 2.2):.1f}" fill="{NIGHT["spark"]}" '
                   f'style="animation-duration:{r.uniform(2.4, 6):.1f}s;'
                   f'animation-delay:{-r.uniform(0, 6):.1f}s"/>')
    for _ in range(9):
        x, y, k = r.uniform(40, W - 40), r.uniform(18, 170), r.uniform(5, 9)
        out.append(f'<path class="tw" d="M{x:.0f},{y - k:.0f} Q{x:.0f},{y:.0f} {x + k:.0f},{y:.0f} '
                   f'Q{x:.0f},{y:.0f} {x:.0f},{y + k:.0f} Q{x:.0f},{y:.0f} {x - k:.0f},{y:.0f} '
                   f'Q{x:.0f},{y:.0f} {x:.0f},{y - k:.0f}Z" fill="{NIGHT["spark"]}" '
                   f'style="animation-duration:{r.uniform(3, 7):.1f}s;'
                   f'animation-delay:{-r.uniform(0, 7):.1f}s"/>')
    return "".join(out)


def lit_windows(ridge_d):
    """The train's windows, lit, riding the same motion path in step with the
    cars underneath (SMIL runs on one shared clock)."""
    out = []
    for i in range(6):
        w = 26 if i else 30
        car = "".join(f'<rect x="{-w / 2 + 4 + k * 6}" y="-9" width="3" height="3" fill="{NIGHT["orb"]}"/>'
                      f'<rect x="{-w / 2 + 2.5 + k * 6}" y="-10.5" width="6" height="6" rx="3" '
                      f'fill="#ffe7a8" fill-opacity=".22"/>' for k in range(w // 6 - 1))
        out.append(f'<g>{car}<animateMotion dur="34s" repeatCount="indefinite" rotate="auto" '
                   f'calcMode="linear" begin="{-(5 - i) * 0.78 - 4:.2f}s" path="{ridge_d}"/></g>')
    return "".join(out)


def cycle_style(start):
    """Keyframes for the day. `start` (0..1) is where in the day the loop opens."""
    d = -start * CYCLE
    return f"""<style>
.cyc{{animation-duration:{CYCLE:.0f}s;animation-timing-function:linear;animation-iteration-count:infinite;
 animation-delay:{d:.2f}s}}
.tint{{animation-name:tint}}
@keyframes tint{{
 0%,24%{{fill:#a8501c;opacity:0}}
 32%{{fill:#b85c22;opacity:.2}}
 38%{{fill:#9c3f1c;opacity:.32}}
 43%{{fill:#3b2350;opacity:.5}}
 49%,79%{{fill:#070c22;opacity:.7}}
 84%{{fill:#5a3552;opacity:.42}}
 89%{{fill:#b06a5a;opacity:.2}}
 95%,100%{{fill:#a8501c;opacity:0}}}}
.duskglow{{animation-name:dg}}
@keyframes dg{{0%,25%{{opacity:0}}34%,39%{{opacity:1}}46%,100%{{opacity:0}}}}
.dawnglow{{animation-name:dw}}
@keyframes dw{{0%,80%{{opacity:0}}86%,90%{{opacity:1}}97%,100%{{opacity:0}}}}
.nightonly{{animation-name:nite}}
@keyframes nite{{0%,40%{{opacity:0}}48%,80%{{opacity:1}}87%,100%{{opacity:0}}}}
.dayonly{{animation-name:dayy}}
@keyframes dayy{{0%,32%{{opacity:1}}42%,85%{{opacity:0}}93%,100%{{opacity:1}}}}
.sun{{animation-name:sun}}
@keyframes sun{{0%,24%{{transform:translate(0,0);opacity:1}}
 37%{{transform:translate(-40px,128px);opacity:1}}
 41%{{transform:translate(-56px,300px);opacity:1}}
 42%{{transform:translate(-60px,330px);opacity:1}}
 43%,86%{{transform:translate(60px,330px);opacity:0}}
 87%{{transform:translate(60px,330px);opacity:1}}
 92%{{transform:translate(40px,200px);opacity:1}}
 99%,100%{{transform:translate(0,0);opacity:1}}}}
.moon{{animation-name:moon}}
@keyframes moon{{0%,42%{{transform:translate(-230px,236px);opacity:0}}
 52%{{transform:translate(-112px,84px);opacity:.9}}
 57%,74%{{transform:translate(0,0);opacity:1}}
 80%{{transform:translate(104px,40px);opacity:.9}}
 86%,100%{{transform:translate(196px,150px);opacity:0}}}}
@media(prefers-reduced-motion:reduce){{
 .cyc{{animation:none!important}}
 .tint{{opacity:{"0" if start < .4 or start > .9 else ".7"};fill:#070c22}}
 .nightonly,.moon{{opacity:{"0" if start < .4 or start > .9 else "1"}}}
 .dayonly,.sun{{opacity:{"1" if start < .4 or start > .9 else "0"}}}
}}
</style>"""


def build_cycle(start, label):
    p = DAY
    o = []
    A = o.append
    cx, cy, _ = SUN

    A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
      f'role="img" aria-label="Prince Kumar — an illustrated meadow that lives through a whole day, '
      f'from golden hour through sunset and night to dawn ({label})">')
    A(f'''<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="{p['sky_hi']}"/><stop offset="52%" stop-color="{p['sky_mid']}"/>
 <stop offset="100%" stop-color="{p['sky_low']}"/></linearGradient>
<radialGradient id="halo"><stop offset="0%" stop-color="{p['orb_glow']}" stop-opacity="{p['orb_glow_op']}"/>
 <stop offset="55%" stop-color="{p['orb_glow']}" stop-opacity="{float(p['orb_glow_op'])*.34:.2f}"/>
 <stop offset="100%" stop-color="{p['orb_glow']}" stop-opacity="0"/></radialGradient>
<radialGradient id="moonhalo"><stop offset="0%" stop-color="{NIGHT['orb_glow']}" stop-opacity=".42"/>
 <stop offset="55%" stop-color="{NIGHT['orb_glow']}" stop-opacity=".12"/>
 <stop offset="100%" stop-color="{NIGHT['orb_glow']}" stop-opacity="0"/></radialGradient>
<radialGradient id="rayg" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="540">
 <stop offset="0%" stop-color="{p['orb']}" stop-opacity="{float(p['ray_op'])*1.7:.3f}"/>
 <stop offset="52%" stop-color="{p['orb']}" stop-opacity="{float(p['ray_op'])*.85:.3f}"/>
 <stop offset="100%" stop-color="{p['orb']}" stop-opacity="0"/></radialGradient>
<filter id="ts" x="-25%" y="-25%" width="150%" height="150%">
 <feDropShadow dx="0" dy="3" stdDeviation="6" flood-color="{p['title_sh']}"/></filter>
<linearGradient id="scrim" x1="0" y1="0" x2="1" y2="0">
 <stop offset="0%" stop-color="{p['scrim']}" stop-opacity="{p['scrim_op']}"/>
 <stop offset="58%" stop-color="{p['scrim']}" stop-opacity="{float(p['scrim_op'])*.45:.3f}"/>
 <stop offset="100%" stop-color="{p['scrim']}" stop-opacity="0"/></linearGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<radialGradient id="mistg"><stop offset="0%" stop-color="{p['mist']}" stop-opacity="{p['mist_op']}"/>
 <stop offset="62%" stop-color="{p['mist']}" stop-opacity="{float(p['mist_op'])*.45:.2f}"/>
 <stop offset="100%" stop-color="{p['mist']}" stop-opacity="0"/></radialGradient>
<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="{p['sky_low']}" stop-opacity="0"/>
 <stop offset="100%" stop-color="{p['sky_low']}" stop-opacity=".78"/></linearGradient>
<linearGradient id="lakeg" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="{p['sky_low']}"/><stop offset="55%" stop-color="{p['sky_mid']}"/>
 <stop offset="100%" stop-color="{p['sky_hi']}"/></linearGradient>
<clipPath id="land"><rect y="372" width="{W}" height="{H - 372}"/></clipPath>
<linearGradient id="mtg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="-150" y2="0">
 <stop offset="0%" stop-color="{NIGHT['meteor']}" stop-opacity="1"/>
 <stop offset="100%" stop-color="{NIGHT['meteor']}" stop-opacity="0"/></linearGradient>
<linearGradient id="duskg" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="#ff9a5c" stop-opacity="0"/>
 <stop offset="55%" stop-color="#ff8a4c" stop-opacity=".7"/>
 <stop offset="100%" stop-color="#ffc46a" stop-opacity="1"/></linearGradient>
<linearGradient id="dawng" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0%" stop-color="#f4a6c0" stop-opacity="0"/>
 <stop offset="65%" stop-color="#f7b1b8" stop-opacity=".5"/>
 <stop offset="100%" stop-color="#ffd9a8" stop-opacity=".8"/></linearGradient>
<mask id="moonm"><circle cx="{cx}" cy="{cy}" r="{SUN[2]}" fill="#fff"/>
 <circle cx="{cx+SUN[2]*0.52:.0f}" cy="{cy-SUN[2]*0.34:.0f}" r="{SUN[2]*0.90:.0f}" fill="#000"/></mask>
</defs>''')
    A(STYLE)
    A(cycle_style(start))
    A('<g clip-path="url(#frame)">')

    # ---- sky and the sun, which sets behind the mountains
    A(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    A(f'<g class="cyc sun">{orb(p)}{rays(p)}</g>')
    A(f'<rect class="cyc duskglow" y="90" width="{W}" height="320" fill="url(#duskg)" opacity="0"/>')
    A(f'<rect class="cyc dawnglow" y="90" width="{W}" height="320" fill="url(#dawng)" opacity="0"/>')

    A('<g class="px" style="--a:3px">')
    A(mountain_range(p, 909, 372, 7, 96, 168, p["mtn_far"], p["mtn_sh"], 112))
    A(f'<rect y="250" width="{W}" height="140" fill="url(#haze)"/>')
    A(mountain_range(p, 818, 384, 9, 44, 96, p["mtn_near"], p["mtn_sh"], 82))
    A(mist(p, ((420, 368, 560, 26, 34, 6, 46), (1010, 380, 460, 22, 28, 15, 38))))
    A('</g>')

    A(cloud(p, "cA", 322, 44, 168, 34, 21, 165, -40, ".78"))
    A(cloud(p, "cB", 1070, 58, 250, 52, 33, 130, -20))
    A(cloud(p, "cC", 660, 112, 320, 76, 42, 200, -80))
    A(cloud(p, "cD", 830, 244, 230, 34, 57, 118, -34, ".72"))
    A(cloud(p, "cE", 1150, 206, 160, 26, 66, 145, -100, ".62"))
    A(f'<g class="cyc dayonly">{birds(p)}</g>')

    ridge_d = None
    for seed, y, amp, fill, sh, sy, drift in (
            (101, 366, 12, p["hill_far"], p["hill_far_sh"], 26, 6),
            (202, 402, 16, p["hill_mid"], p["hill_mid_sh"], 32, 11),
            (303, 444, 14, p["hill_near"], p["hill_near_sh"], 28, 17)):
        A(f'<g class="px" style="--a:{drift}px">')
        A(f'<path d="{smooth(ridge(seed, y, amp), H + 10)}" fill="{fill}"/>')
        if seed == 101:
            A(far_trees(p, 71, y + 10, 26, p["hill_far_sh"], ".85", -20, W + 20, 0.15))
        if seed == 202:
            A(far_trees(p, 72, y + 12, 14, p["hill_mid_sh"], ".9", 60, W - 40, 0.24))
        A(f'<path d="{smooth([(x, yy + sy) for x, yy in ridge(seed + 7, y, amp * .7)], H + 10)}" '
          f'fill="{sh}"/>')
        if seed == 101:
            ridge_d = smooth([(x, yy + 4) for x, yy in ridge(seed, y, amp)])
            A(train(p, ridge_d))
            A(mist(p, ((300, 412, 400, 18, 31, 9, 34),)))
        if seed == 202:
            A(lake(p))
        if seed == 303:
            A(tree(p, 1020, 448, 1.05))
            A(figure(p, 852, 452, 1.22))
            A(tufts(p, 404, 450, 74, 8, 20, p["hill_near_sh"], ".7"))
            A(falling_leaves(p))
        A('</g>')
    A(f'<g class="cyc dayonly">{cloud_shadows(p)}</g>')

    A('<g class="px" style="--a:25px">')
    A(f'<path d="{smooth(ridge(404, 478, 11), H + 10)}" fill="{p["meadow"]}"/>')
    A(wind_waves(p))
    A(wind(p))
    A(tufts(p, 505, H + 2, 96, 20, 54, p["meadow_sh"], ".85", -60, W + 60))
    A(tufts(p, 606, H + 6, 48, 34, 80, p["meadow_sh"], "1", -60, W + 60))
    A('</g>')
    A(f'<g class="cyc dayonly">{seeds(p)}</g>')
    A(petals(p))
    A(f'<g class="px" style="--a:38px">{foreground(p)}</g>')

    # ---- the hour of the day, over everything that doesn't give off light
    A(f'<rect class="cyc tint" width="{W}" height="{H}" fill="#a8501c" opacity="0"/>')

    # ---- what glows at night
    A('<g class="cyc nightonly" opacity="0">')
    A(starfield())
    A(meteors(NIGHT))
    A('<g class="px" style="--a:6px">' + lit_windows(ridge_d) + '</g>')
    A(f'<g class="px" style="--a:25px">{fireflies(NIGHT)}</g>')
    A('</g>')
    A(f'<g><g class="cyc moon" opacity="0">'
      f'<circle class="glow" cx="{cx}" cy="{cy}" r="{SUN[2]*4:.0f}" fill="url(#moonhalo)"/>'
      f'<g mask="url(#moonm)"><circle cx="{cx}" cy="{cy}" r="{SUN[2]}" fill="{NIGHT["orb"]}"/>'
      + "".join(f'<circle cx="{cx+dx}" cy="{cy+dy}" r="{cr}" fill="{NIGHT["sky_mid"]}" fill-opacity=".28"/>'
                for dx, dy, cr in ((-20, 14, 8), (-9, 27, 5), (-29, -10, 4)))
      + '</g></g></g>')

    A(f'<rect width="640" height="{H}" fill="url(#scrim)"/>')

    # ---- title card, always legible: it sits above the tint
    d, _ = text_path("serif-italic", "Bioinformatics  ·  Data  ·  Visual Craft",
                     27, 76, 122, 0.05, wght=600)
    A(f'<g class="fade" style="animation-delay:.2s" filter="url(#ts)">'
      f'<path d="{d}" fill="{p["kicker"]}"/></g>')
    for row, (word, base) in enumerate((("PRINCE", 214), ("KUMAR", 300))):
        gl, _ = letters("display", word, 92, 76, base, 0.062)
        for j, g in enumerate(gl):
            A(f'<g class="ltr" style="animation-delay:{.4 + row*.3 + j*.055:.2f}s" '
              f'filter="url(#ts)"><path d="{g["d"]}" fill="{p["title"]}"/></g>')
    jd, jw = text_path("jp", "プリンス・クマール", 20, 78, 340, 0.2, wght=500)
    A(f'<g class="fade" style="animation-delay:1.5s" filter="url(#ts)">'
      f'<path d="{jd}" fill="{p["title"]}" fill-opacity=".8"/>'
      f'<rect x="{78+jw+16}" y="333" width="132" height="1.4" fill="{p["title"]}" '
      f'fill-opacity=".45"/></g>')

    A('</g>')
    A(f'<rect x=".8" y=".8" width="{W-1.6}" height="{H-1.6}" rx="16" fill="none" '
      f'stroke="{p["figure"]}" stroke-opacity=".2" stroke-width="1.6"/>')
    A("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    dest = os.path.join(HERE, "..", "assets")
    # light theme opens at golden hour (sunset begins a few seconds in);
    # dark theme opens at night (dawn arrives ~10 s in)
    write(os.path.join(dest, "scene-light.svg"), build_cycle(0.12, "opens at golden hour"))
    write(os.path.join(dest, "scene-dark.svg"), build_cycle(0.55, "opens at night"))
