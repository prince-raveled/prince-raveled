"""The contribution meadow: the last year of commits as a field of grass.

Every day is one blade, in date order from left to right. The more you did
that day, the taller the blade; the busiest days carry a flower (and glow at
night). On load the whole year grows in, left to right; after that the wind
rolls across the meadow, one week-cluster at a time.

The data is GitHub's public contribution calendar, so no token is needed:

    python tools/build_meadow.py
"""
import math, os, re, urllib.request
from datetime import date
from _core import DAY, NIGHT, text_path, rng, write, HERE

USER = os.environ.get("GH_USER", "prince-raveled")
W, H = 1200, 300
X0, X1 = 44, W - 44          # field edges
GROUND = 236                 # where the blades are rooted


def fetch(user=USER):
    """[(date, level 0-4, count)] for the last ~year, oldest first."""
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions",
                                 headers={"User-Agent": "prince-raveled-profile"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    cells = {}
    for m in re.finditer(r'<td[^>]*?data-date="(\d{4}-\d\d-\d\d)"[^>]*?id="([^"]+)"[^>]*?data-level="(\d)"', html):
        cells[m.group(2)] = [m.group(1), int(m.group(3)), 0]
    for m in re.finditer(r'<tool-tip[^>]*?for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        n = re.match(r"\s*(\d+) contribution", m.group(2))
        if m.group(1) in cells and n:
            cells[m.group(1)][2] = int(n.group(1))
    days = sorted((date.fromisoformat(d), lv, n) for d, lv, n in cells.values())
    return days


def palette(p):
    if not p["night"]:
        return dict(sky_top="#e7f3d6", sky_low="#f8f6df", ground="#8fbf62", ground_sh="#79ab4f",
                    blades=["#a9cf83", "#7cb85a", "#5a9a3d", "#3f7f2d", "#2f6a22"],
                    flower="#ffffff", flower_core="#e9b440", glow="#fff3c4", ink=p["card_ink"],
                    mute=p["card_mute"], line=p["card_line"])
    return dict(sky_top="#0f1830", sky_low="#1d2a48", ground="#16281f", ground_sh="#101f18",
                blades=["#22392b", "#2a5137", "#356846", "#43805a", "#5aa06f"],
                flower="#fff3c4", flower_core="#ffd27a", glow="#fff3c4", ink="#e7eefa",
                mute="#93a8c8", line="rgba(163,196,255,.18)")


def build(p, days):
    c = palette(p)
    total = sum(n for _, _, n in days)
    active = sum(1 for _, _, n in days if n)
    busiest = sorted((n for _, _, n in days), reverse=True)
    flower_at = max(busiest[min(12, len(busiest) - 1)], 1)   # ~top dozen days flower

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="Contribution meadow: {total} contributions in the last year, '
         f'one blade of grass per day; flowers mark the busiest days">']
    o.append('''<style>
.grow{animation:gr 1.1s cubic-bezier(.2,.8,.3,1.2) both;transform-box:fill-box;transform-origin:50% 100%}
@keyframes gr{from{transform:scaleY(0)}to{transform:scaleY(1)}}
.wk{animation:wk 4.8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
@keyframes wk{0%,100%{transform:rotate(-2.2deg)}50%{transform:rotate(3.4deg)}}
.bloom{animation:bl .6s cubic-bezier(.2,.9,.3,1.5) both;transform-box:fill-box;transform-origin:50% 50%}
@keyframes bl{from{transform:scale(0)}to{transform:scale(1)}}
.glow{animation:gw 3.2s ease-in-out infinite}
@keyframes gw{0%,100%{opacity:.25}50%{opacity:.85}}
.fade{animation:fd 1s ease both}
@keyframes fd{from{opacity:0}to{opacity:1}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style>''')
    o.append(f'<defs><linearGradient id="msky" x1="0" y1="0" x2="0" y2="1">'
             f'<stop offset="0" stop-color="{c["sky_top"]}"/><stop offset="1" stop-color="{c["sky_low"]}"/>'
             f'</linearGradient><clipPath id="mframe"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>')
    o.append('<g clip-path="url(#mframe)">')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#msky)"/>')
    # a soft hill line behind the field
    o.append(f'<path d="M0,{GROUND - 18} C300,{GROUND - 40} 700,{GROUND - 6} {W},{GROUND - 30} L{W},{H} L0,{H} Z" '
             f'fill="{c["ground_sh"]}" fill-opacity=".45"/>')
    o.append(f'<rect y="{GROUND}" width="{W}" height="{H - GROUND}" fill="{c["ground"]}"/>')

    r = rng(1312)
    n = len(days)
    step = (X1 - X0) / max(n, 1)
    weeks = {}
    for i, (d, lv, cnt) in enumerate(days):
        weeks.setdefault(i // 7, []).append((i, d, lv, cnt))

    for wi, items in sorted(weeks.items()):
        wx = X0 + (items[0][0] + 3) * step
        o.append(f'<g class="wk" style="animation-delay:{-(wi * 0.11):.2f}s">')
        for i, d, lv, cnt in items:
            x = X0 + (i + 0.5) * step + r.uniform(-1.2, 1.2)
            delay = 0.2 + i / n * 2.2
            # quiet days are a low carpet; active days rise as a tuft, taller with more work
            h = r.uniform(10, 19) if lv == 0 else 30 + lv * 22 + min(22, math.sqrt(cnt) * 5)
            h *= r.uniform(0.92, 1.06)
            lean = r.uniform(-5, 7)
            blades = [(0, 1.0, lean)] if lv == 0 else [(0, 1.0, lean), (-2.6, .62, lean - 6), (2.4, .74, lean + 5)][:1 + min(lv, 2)]
            for dx, k, ln in blades:
                bx, bh = x + dx, h * k
                wdt = 1.5 if lv == 0 else 2.1 + lv * 0.3
                col = c["blades"][lv] if lv else c["blades"][0]
                op = ' fill-opacity=".8"' if lv == 0 else ""
                o.append(f'<path class="grow" d="M{bx - wdt:.1f},{GROUND + 2} Q{bx + ln * .3:.1f},{GROUND - bh * .55:.1f} '
                         f'{bx + ln:.1f},{GROUND - bh:.1f} Q{bx + ln * .2:.1f},{GROUND - bh * .5:.1f} {bx + wdt:.1f},{GROUND + 2} Z" '
                         f'fill="{col}"{op} style="animation-delay:{delay:.2f}s"/>')
            if cnt >= flower_at and cnt > 0:
                fx, fy = x + lean, GROUND - h - 3
                petals = "".join(f'<circle cx="{fx + 4.2 * math.cos(a):.1f}" cy="{fy + 4.2 * math.sin(a):.1f}" r="3.2" '
                                 f'fill="{c["flower"]}"/>' for a in (k * math.tau / 5 - math.pi / 2 for k in range(5)))
                glow = (f'<circle class="glow" cx="{fx:.1f}" cy="{fy:.1f}" r="13" fill="{c["glow"]}" '
                        f'fill-opacity=".35" style="animation-delay:{-r.uniform(0, 3):.1f}s"/>' if p["night"] else "")
                o.append(f'{glow}<g class="bloom" style="animation-delay:{delay + .5:.2f}s">{petals}'
                         f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="2.6" fill="{c["flower_core"]}"/></g>')
        o.append('</g>')

    # month names under the field, at the first day of each month
    seen = set()
    for i, (d, _, _) in enumerate(days):
        key = (d.year, d.month)
        if d.day <= 7 and key not in seen and i > 2:
            seen.add(key)
            md, mw = text_path("serif", d.strftime("%b"), 15, 0, 0, 0.06, wght=600)
            md, _ = text_path("serif", d.strftime("%b"), 15, X0 + i * step - mw / 2, GROUND + 30, 0.06, wght=600)
            o.append(f'<path class="fade" d="{md}" fill="{c["mute"]}" style="animation-delay:{.4 + i / n * 2:.2f}s"/>')

    # caption
    td, tw = text_path("serif", "CONTRIBUTION  MEADOW", 15, 36, 38, 0.26, wght=700)
    jd, _ = text_path("jp", "草原", 13, 36, 58, 0.2, wght=500)
    cap = f"{total:,} contributions · {active} active days · one blade per day, flowers on the busiest"
    cd, cw = text_path("serif", cap, 17, 0, 0, 0.02, wght=600)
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
    print(f"  {USER}: {len(days)} days, {sum(n for *_, n in days)} contributions")
    dest = os.path.join(HERE, "..", "assets")
    write(os.path.join(dest, "meadow-light.svg"), build(DAY, days))
    write(os.path.join(dest, "meadow-dark.svg"), build(NIGHT, days))
