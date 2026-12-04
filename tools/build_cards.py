"""Project cards, the research network figure and the journey path.

Same rules as the rest of the profile: every shape is generated geometry, all
type is converted to paths, and motion is CSS or SMIL inside the SVG (GitHub
shows these as images, so there is no script).
"""
import math, os
from html import escape
from _core import DAY, NIGHT, text_path, text_width, rng, write, HERE
from build_ui import svg, tone, cel_leaf

CW, CH = 584, 340          # one project card; two sit side by side in the README
BAND = 128                 # illustrated strip at the top of each card


# --------------------------------------------------------------- helpers
def wrap(text, key, size, max_w, wght=None, tracking=0.0):
    """Greedy word wrap using the real glyph advances."""
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if text_width(key, trial, size, tracking, wght) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def label(p, text, size, x, y, fill, key="serif", wght=600, tracking=0.0, op=None, anchor="start"):
    w = text_width(key, text, size, tracking, wght)
    x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
    d, _ = text_path(key, text, size, x0, y, tracking, wght)
    o = f' fill-opacity="{op}"' if op else ""
    return f'<path d="{d}" fill="{fill}"{o}/>', w


def chips(p, items, x, y):
    out, cx = [], x
    for t in items:
        tw = text_width("serif", t.upper(), 12.5, 0.14, 700)
        out.append(f'<rect x="{cx:.1f}" y="{y - 15}" width="{tw + 24:.1f}" height="24" rx="12" '
                   f'fill="{p["card_gold"]}" fill-opacity=".13" stroke="{p["card_gold"]}" '
                   f'stroke-opacity=".35"/>')
        out.append(label(p, t.upper(), 12.5, cx + 12, y + 2, p["card_ink"], wght=700, tracking=0.14)[0])
        cx += tw + 34
    return "".join(out), cx - x


# ---------------------------------------------------------------- motifs
# Each card's strip gets its own small, looping illustration of what the
# project actually does. Coordinates are inside the 584 x 128 strip.

def m_multiverse(p):
    """One dataset forks into every defensible pipeline; each lands on its own answer."""
    r, out = rng(3), []
    ends = []
    for a in range(3):
        y1 = 26 + a * 38
        for b in range(3):
            y2 = 14 + (a * 3 + b) * 12.5
            yend = 64 + (y2 - 64) * 1.25 + r.uniform(-4, 4)
            d = (f"M40,64 C110,64 120,{y1} 190,{y1} C260,{y1} 270,{y2} 340,{y2} "
                 f"C420,{y2} 440,{yend:.1f} 500,{yend:.1f}")
            ends.append(yend)
            out.append(f'<path d="{d}" fill="none" stroke="{p["card_ink"]}" stroke-opacity=".22" stroke-width="1.6"/>')
            dur = r.uniform(3.2, 4.6)
            out.append(f'<circle r="3.2" fill="{p["card_gold"]}"><animateMotion dur="{dur:.1f}s" '
                       f'begin="{-r.uniform(0, dur):.1f}s" repeatCount="indefinite" path="{d}"/></circle>')
    out.append(f'<circle cx="40" cy="64" r="8" fill="{p["card_ink"]}"/>')
    # where the answers land: most agree, some flip sign
    for i, y in enumerate(ends):
        col = p["ui_leaf_mid"] if i not in (2, 6) else "#d4573f"
        out.append(f'<circle class="pulse" cx="506" cy="{y:.1f}" r="5" fill="{col}" '
                   f'style="animation-delay:{i * 0.25:.2f}s"/>')
    # the distribution of answers, as a small histogram
    for i, h in enumerate((10, 22, 40, 30, 12)):
        out.append(f'<rect x="{530 + i * 9}" y="{100 - h}" width="7" height="{h}" rx="1.5" '
                   f'fill="{p["card_gold"]}" fill-opacity=".75" class="grow" '
                   f'style="animation-delay:{i * 0.12:.2f}s"/>')
    return "".join(out)


def m_cohorts(p):
    """Train on one cohort, test on one it has never seen, read the ROC curve."""
    r, out = rng(9), []
    for (cx, cy, col) in ((90, 64, p["ui_leaf_mid"]), (250, 64, p["card_gold"])):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="44" fill="{col}" fill-opacity=".08" '
                   f'stroke="{col}" stroke-opacity=".35" stroke-dasharray="3 4"/>')
        for _ in range(18):
            a, rad = r.uniform(0, 6.283), 36 * math.sqrt(r.random())
            out.append(f'<circle class="tw" cx="{cx + rad * math.cos(a):.1f}" cy="{cy + rad * math.sin(a):.1f}" '
                       f'r="3" fill="{col}" style="animation-delay:{-r.uniform(0, 3):.1f}s"/>')
    out.append(f'<path d="M140,64 L200,64" stroke="{p["card_ink"]}" stroke-opacity=".5" stroke-width="2" '
               f'marker-end="url(#arr)" class="flow"/>')
    out.append(label(p, "TRAIN", 11, 90, 122, p["card_mute"], wght=700, tracking=.2, anchor="middle")[0])
    out.append(label(p, "UNSEEN COHORT", 11, 250, 122, p["card_mute"], wght=700, tracking=.2, anchor="middle")[0])
    # ROC panel
    x0, y0, s = 380, 112, 92
    out.append(f'<path d="M{x0},{y0 - s} L{x0},{y0} L{x0 + s * 1.6},{y0}" fill="none" '
               f'stroke="{p["card_ink"]}" stroke-opacity=".35"/>')
    out.append(f'<path d="M{x0},{y0} L{x0 + s * 1.6},{y0 - s}" stroke="{p["card_ink"]}" '
               f'stroke-opacity=".25" stroke-dasharray="4 4"/>')
    pts = [(x0 + s * 1.6 * t, y0 - s * (1 - (1 - t) ** 3.2)) for t in [i / 30 for i in range(31)]]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    out.append(f'<path class="draw" d="{d}" fill="none" stroke="{p["card_gold"]}" stroke-width="3" '
               f'stroke-linecap="round" style="--len:260"/>')
    out.append(label(p, "AUROC", 11, x0 + s * 0.8, y0 + 12, p["card_mute"], wght=700, tracking=.2, anchor="middle")[0])
    return "".join(out)


def m_molecule(p):
    """Fused rings turning slowly over a heartbeat: exercise, read as chemistry."""
    out = []
    ring = lambda cx, cy, rr: " ".join(
        f"{'M' if k == 0 else 'L'}{cx + rr * math.cos(math.radians(60 * k + 30)):.1f},"
        f"{cy + rr * math.sin(math.radians(60 * k + 30)):.1f}" for k in range(6)) + " Z"
    g = [f'<path d="{ring(0, 0, 26)}" fill="none" stroke="{p["card_ink"]}" stroke-opacity=".7" stroke-width="2.4"/>',
         f'<path d="{ring(45, 0, 26)}" fill="none" stroke="{p["card_ink"]}" stroke-opacity=".7" stroke-width="2.4"/>',
         f'<path d="{ring(22.5, 39, 26)}" fill="none" stroke="{p["card_ink"]}" stroke-opacity=".45" stroke-width="2"/>']
    for k in range(6):
        a = math.radians(60 * k + 30)
        g.append(f'<circle cx="{26 * math.cos(a):.1f}" cy="{26 * math.sin(a):.1f}" r="4.2" fill="{p["card_gold"]}"/>')
    g.append(f'<path d="M45,-26 L45,-44" stroke="{p["card_ink"]}" stroke-opacity=".6" stroke-width="2"/>'
             f'<circle cx="45" cy="-48" r="5" fill="{p["ui_leaf_mid"]}"/>')
    out.append(f'<g transform="translate(150,52)"><g class="spin">{"".join(g)}</g></g>')
    # a heartbeat trace scrolling under it
    beat = "l40,0 l8,-14 l8,28 l8,-40 l8,32 l8,-6 l40,0"
    d = "M0,104 " + " ".join([beat] * 6)
    out.append(f'<g clip-path="url(#bandc)"><g class="ecg"><path d="{d}" fill="none" stroke="#d4573f" '
               f'stroke-opacity=".8" stroke-width="2.2" stroke-linejoin="round"/></g></g>')
    for i, t in enumerate(("~29,700 compounds", "LINCS L1000", "MoTrPAC")):
        out.append(label(p, t, 14, 300, 44 + i * 26, p["card_ink"] if i == 0 else p["card_mute"],
                         wght=700 if i == 0 else 600)[0])
    return "".join(out)


def m_helix(p):
    """A DNA double helix drifting through, one wavelength per loop."""
    wl, amp, cy = 96, 30, 62
    out = ['<g clip-path="url(#bandc)"><g class="helix">']
    for strand, ph in ((0, 0), (1, math.pi)):
        pts = [(x, cy + amp * math.sin(2 * math.pi * x / wl + ph)) for x in range(-wl, CW + wl + 1, 4)]
        out.append(f'<path d="M' + " L".join(f"{x},{y:.1f}" for x, y in pts) +
                   f'" fill="none" stroke="{p["card_ink"] if strand else p["card_gold"]}" '
                   f'stroke-opacity="{".55" if strand else ".9"}" stroke-width="3"/>')
    for x in range(-wl, CW + wl, 16):
        y1 = cy + amp * math.sin(2 * math.pi * x / wl)
        y2 = cy + amp * math.sin(2 * math.pi * x / wl + math.pi)
        col = (p["ui_leaf_mid"], p["card_gold"], "#d4573f", p["card_mute"])[(x // 16) % 4]
        out.append(f'<path d="M{x},{y1:.1f} L{x},{y2:.1f}" stroke="{col}" stroke-opacity=".6" stroke-width="2.4"/>')
    out.append('</g></g>')
    return "".join(out)


def m_network(p):
    """People with complementary skills finding each other."""
    r, out = rng(14), []
    nodes = [(60 + i * 52 + r.uniform(-12, 12), r.uniform(24, 104)) for i in range(10)]
    pairs = [(0, 3), (1, 4), (2, 6), (3, 7), (5, 8), (6, 9), (4, 9), (1, 5)]
    for k, (a, b) in enumerate(pairs):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        out.append(f'<path class="link" d="M{x1:.0f},{y1:.0f} L{x2:.0f},{y2:.0f}" stroke="{p["card_gold"]}" '
                   f'stroke-width="2.4" stroke-linecap="round" style="animation-delay:{k * 0.6:.1f}s"/>')
    cols = (p["ui_leaf_mid"], p["card_gold"], p["card_ink"])
    for i, (x, y) in enumerate(nodes):
        c = cols[i % 3]
        out.append(f'<g transform="translate({x:.0f},{y:.0f})"><circle r="11" fill="{p["card"]}" '
                   f'stroke="{c}" stroke-width="2"/><circle cy="-3" r="3.4" fill="{c}"/>'
                   f'<path d="M-5.5,6 Q0,-1 5.5,6 Z" fill="{c}"/></g>')
    return "".join(out)


def m_pipeline(p):
    """Reads moving through the stages of a pipeline."""
    out, stages = [], ("FASTQ", "QC", "ALIGN", "PROFILE")
    xs = [40 + i * 136 for i in range(4)]
    d = f"M{xs[0] + 50},64 L{xs[-1] + 50},64"
    out.append(f'<path d="{d}" stroke="{p["card_ink"]}" stroke-opacity=".3" stroke-width="2" stroke-dasharray="5 5"/>')
    for i, x in enumerate(xs):
        out.append(f'<rect class="stage" x="{x}" y="42" width="100" height="44" rx="10" fill="{p["card"]}" '
                   f'stroke="{p["card_gold"]}" stroke-width="1.8" style="animation-delay:{i * 0.55:.2f}s"/>')
        out.append(label(p, stages[i], 14, x + 50, 69, p["card_ink"], wght=700, tracking=.14, anchor="middle")[0])
    for k in range(5):
        out.append(f'<circle r="4" fill="{p["ui_leaf_mid"]}"><animateMotion dur="4.4s" begin="{-k * 0.88:.2f}s" '
                   f'repeatCount="indefinite" path="M{xs[0] + 100},64 L{xs[-1]},64"/></circle>')
    return "".join(out)


MOTIFS = dict(multiverse=m_multiverse, cohorts=m_cohorts, molecule=m_molecule,
              helix=m_helix, network=m_network, pipeline=m_pipeline)

PROJECTS = [
    dict(slug="microverse", title="MicroVerse", repo="STATA-Cluster", live=True,
         kicker="WEB SERVER  ·  MULTIVERSE ANALYSIS", motif="multiverse",
         desc="Runs every defensible differential-abundance pipeline on a microbiome dataset "
              "and reports the distribution of answers, not a single p-value.",
         chips=["Python", "Microbiome", "Statistics"]),
    dict(slug="mlguttic", title="ML-GutTIC", repo="ML-GutTIC", live=False,
         kicker="CROSS-COHORT MACHINE LEARNING", motif="cohorts",
         desc="Does a gut-microbe disease signal survive a cohort the model has never seen? "
              "A leakage-safe benchmark, cross-checked by independent statistics.",
         chips=["Machine learning", "Cross-cohort", "CRC"]),
    dict(slug="synthera", title="SynThera", repo="SyntThera", live=False,
         kicker="TEJAS 2026  ·  3RD PLACE  ·  AI FOR DRUG DISCOVERY", motif="molecule",
         desc="An exercise-mimetic screen: human exercise signatures from MoTrPAC matched "
              "against ~29,700 compounds in LINCS L1000.",
         chips=["Drug discovery", "Transcriptomics", "Rank aggregation"]),
    dict(slug="metahub", title="Meta-HUB", repo="Meta-HUB", live=True,
         kicker="TUTORIAL  ·  SHOTGUN METAGENOMICS", motif="helix",
         desc="A walk-through of shotgun metagenomics processing, from raw FASTQ to taxonomy "
              "and function. The guide I wish I'd had on day one.",
         chips=["TypeScript", "Next.js", "Metagenomics"]),
    dict(slug="levelup", title="LeVEL_up", repo="LeVEL_up", live=False,
         kicker="BACKEND  &  DATABASE", motif="network",
         desc="Skill-based teammate matchmaking for research, projects and hackathons. "
              "I built the schema, the core logic and the Socket.IO realtime layer.",
         chips=["Node.js", "MongoDB", "Socket.IO"]),
    dict(slug="bioflow", title="Bioflow", repo="Bioflow", live=False,
         kicker="WORKFLOWS  ·  LINUX / HPC", motif="pipeline",
         desc="Reproducible bioinformatics workflow pieces for Linux and HPC environments.",
         chips=["Python", "Bash", "HPC"]),
]

CARD_CSS = """<style>
.pulse{animation:pu 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 50%}
@keyframes pu{0%,100%{transform:scale(.8);opacity:.7}50%{transform:scale(1.25);opacity:1}}
.grow{animation:gr 3.2s cubic-bezier(.3,.7,.3,1) infinite;transform-box:fill-box;transform-origin:50% 100%}
@keyframes gr{0%{transform:scaleY(0)}35%,85%{transform:scaleY(1)}100%{transform:scaleY(0)}}
.tw{animation:tw 2.6s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:.35}50%{opacity:1}}
.flow{stroke-dasharray:6 6;animation:fw 1s linear infinite}
@keyframes fw{to{stroke-dashoffset:-12}}
.draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:dr 4.5s cubic-bezier(.4,0,.2,1) infinite}
@keyframes dr{0%{stroke-dashoffset:var(--len)}45%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:var(--len)}}
.spin{animation:sp 16s linear infinite;transform-box:fill-box;transform-origin:50% 50%}
@keyframes sp{to{transform:rotate(360deg)}}
.ecg{animation:ec 3.4s linear infinite}
@keyframes ec{to{transform:translateX(-112px)}}
.helix{animation:hx 4s linear infinite}
@keyframes hx{to{transform:translateX(-96px)}}
.link{opacity:0;animation:lk 4.8s ease-in-out infinite}
@keyframes lk{0%,8%{opacity:0}20%,60%{opacity:.85}75%,100%{opacity:0}}
.stage{animation:st 2.2s ease-in-out infinite}
@keyframes st{0%,100%{stroke-opacity:.35}50%{stroke-opacity:1}}
.rise{animation:ri .9s cubic-bezier(.2,.8,.3,1) both}
@keyframes ri{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.link{opacity:.85}}
</style>"""


def card(p, pr):
    o = [svg(CW, CH, escape(f'{pr["title"]}: {pr["desc"]}'))]
    o.append(CARD_CSS)
    o.append(f'<defs>{tone(p, "ct", ".10")}'
             f'<clipPath id="cardc"><rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="20"/></clipPath>'
             f'<clipPath id="bandc"><rect width="{CW}" height="{BAND}"/></clipPath>'
             f'<marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
             f'<path d="M0,0 L10,5 L0,10 Z" fill="{p["card_ink"]}" fill-opacity=".6"/></marker></defs>')
    o.append(f'<rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="20" fill="{p["card"]}"/>')
    o.append('<g clip-path="url(#cardc)">')
    o.append(f'<rect width="{CW}" height="{BAND}" fill="{p["card2"]}"/>')
    o.append(f'<rect width="{CW}" height="{BAND}" fill="url(#ct)"/>')
    o.append(MOTIFS[pr["motif"]](p))
    o.append(f'<rect y="{BAND}" width="{CW}" height="1.4" fill="{p["card_line"]}"/>')
    o.append('</g>')

    x = 32
    o.append('<g class="rise">')
    o.append(label(p, pr["kicker"], 12, x, BAND + 34, p["card_gold"], wght=700, tracking=0.2)[0])
    tpath, tw = label(p, pr["title"], 32, x, BAND + 72, p["card_ink"], key="serif", wght=700)
    o.append(tpath)
    if pr["live"]:
        o.append(label(p, "LIVE  ↗", 12, CW - 32, BAND + 34, p["ui_leaf_mid"], wght=700,
                       tracking=0.2, anchor="end")[0])
    for i, line in enumerate(wrap(pr["desc"], "serif", 19, CW - 2 * x, wght=500)[:3]):
        o.append(label(p, line, 19, x, BAND + 104 + i * 24, p["card_mute"], wght=500)[0])
    o.append('</g>')
    row, used = chips(p, pr["chips"], x, CH - 30)
    o.append(row)
    o.append(f'<rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="20" fill="none" '
             f'stroke="{p["card_line"]}" stroke-width="1.6"/>')
    if x + used < CW - 70:
        o.append(f'<g transform="translate({CW - 52},{CH - 34})">{cel_leaf(p, .7)}</g>')
    o.append("</svg>")
    return "\n".join(o)


# --------------------------------------------------------- research figure
def research(p):
    """Three co-occurrence networks over the same taxa, one per reference
    database. Edges only one reference produces are drawn in gold, which is
    the whole point of the poster: the database changes the story."""
    W, H = 1200, 340
    r = rng(2026)
    N = 15
    cols = (p["ui_leaf_mid"], p["card_gold"], "#6f8fd0" if p["night"] else "#4d78b8")
    nodes = []
    for i in range(N):
        a = 2 * math.pi * i / N + r.uniform(-.18, .18)
        rad = r.uniform(62, 108)
        nodes.append((rad * math.cos(a), rad * math.sin(a) * 0.82, cols[i % 3], r.uniform(5, 9)))
    pairs = [(i, j) for i in range(N) for j in range(i + 1, N)]
    r.shuffle(pairs)
    core = set(pairs[:18])
    only = {0: set(pairs[18:25]), 1: set(pairs[25:32])}
    panels = (("SILVA", core | only[0], only[0]),
              ("GREENGENES", core | only[1], only[1]),
              ("SG_CONSENSUS", core | set(list(only[0])[:2]) | set(list(only[1])[:2]),
               set(list(only[0])[:2]) | set(list(only[1])[:2])))

    o = [svg(W, H, "Schematic: the same taxa form different co-occurrence networks under SILVA, "
                   "Greengenes and the SG_consensus reference")]
    o.append("""<style>
.edge{stroke-dasharray:var(--l);stroke-dashoffset:var(--l);animation:ed 9s cubic-bezier(.4,0,.2,1) infinite}
@keyframes ed{0%{stroke-dashoffset:var(--l)}22%,88%{stroke-dashoffset:0}100%{stroke-dashoffset:var(--l)}}
.node{animation:nd 9s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 50%}
@keyframes nd{0%{transform:scale(0)}10%,90%{transform:scale(1)}100%{transform:scale(0)}}
.hot{animation:ed 9s cubic-bezier(.4,0,.2,1) infinite,ho 1.8s ease-in-out infinite}
@keyframes ho{0%,100%{stroke-opacity:.55}50%{stroke-opacity:1}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.edge,.hot{stroke-dashoffset:0}}
</style>""")
    o.append(f'<defs>{tone(p, "rt", ".09")}</defs>')
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="{p["card"]}" '
             f'stroke="{p["card_line"]}" stroke-width="1.6"/>')
    o.append(f'<path d="M{W - 2},1 L{W - 2},140 L{W - 280},1 Z" fill="url(#rt)"/>')

    for k, (name, edges, unique) in enumerate(panels):
        cx, cy = 200 + k * 400, 172
        o.append(label(p, name, 15, cx, 52, p["card_ink"], wght=700, tracking=.26, anchor="middle")[0])
        o.append(label(p, f"{len(edges)} edges", 14, cx, 74, p["card_mute"], key="serif-italic",
                       wght=500, anchor="middle")[0])
        if k:
            o.append(f'<rect x="{cx - 200}" y="40" width="1" height="{H - 110}" fill="{p["card_line"]}"/>')
        for n, (a, b) in enumerate(sorted(edges)):
            (x1, y1, *_), (x2, y2, *_) = nodes[a], nodes[b]
            ln = math.dist((x1, y1), (x2, y2))
            hot = (a, b) in unique
            o.append(f'<path class="{"hot" if hot else "edge"}" d="M{cx + x1:.1f},{cy + y1:.1f} L{cx + x2:.1f},{cy + y2:.1f}" '
                     f'stroke="{p["card_gold"] if hot else p["card_ink"]}" stroke-opacity="{".95" if hot else ".28"}" '
                     f'stroke-width="{2.6 if hot else 1.5}" stroke-linecap="round" '
                     f'style="--l:{ln:.0f};animation-delay:{.3 + n * 0.035 + k * 0.4:.2f}s"/>')
        for n, (x, y, c, rr) in enumerate(nodes):
            o.append(f'<circle class="node" cx="{cx + x:.1f}" cy="{cy + y:.1f}" r="{rr:.1f}" fill="{c}" '
                     f'stroke="{p["card"]}" stroke-width="2" style="animation-delay:{k * 0.4 + n * 0.03:.2f}s"/>')

    cap = "Schematic  ·  SparCC co-occurrence, |r| ≥ 0.5, p < 0.01  ·  gold edges appear under only one reference"
    o.append(label(p, cap, 15, W / 2, H - 26, p["card_mute"], key="serif-italic", wght=500, anchor="middle")[0])
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------ journey
JOURNEY = [
    ("2024", ["B.Tech Bioinformatics", "SASTRA Deemed University"]),
    ("2025", ["Student researcher · Bioinformatics", "3D Artist · 300dpi design club", "LEVEL UP · backend & database"]),
    ("2026", ["3rd place · TEJAS 2026 hackathon", "First-author poster · AIxLIFE 2026", "Photography & Media · DeNovo–SCBT"]),
]


def journey(p):
    W, H = 1200, 330
    o = [svg(W, H, escape("Journey: " + "; ".join(f"{y}: " + ", ".join(ev) for y, ev in JOURNEY)))]
    o.append("""<style>
.path{stroke-dasharray:1400;stroke-dashoffset:1400;animation:pa 3.2s cubic-bezier(.4,0,.2,1) .2s forwards}
@keyframes pa{to{stroke-dashoffset:0}}
.mk{animation:mk .7s cubic-bezier(.2,.9,.3,1.4) both;transform-box:fill-box;transform-origin:50% 100%}
@keyframes mk{from{transform:scale(0);opacity:0}to{transform:scale(1);opacity:1}}
.ev{animation:ev .8s ease both}
@keyframes ev{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.lamp{animation:lp 3s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 50%}
@keyframes lp{0%,100%{opacity:.45;transform:scale(.9)}50%{opacity:1;transform:scale(1.15)}}
.walk{animation:wk 1.1s ease-in-out infinite}
@keyframes wk{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}
.mote{animation:mo 6s ease-in-out infinite}
@keyframes mo{0%{opacity:0;transform:translate(0,0)}30%,70%{opacity:.9}100%{opacity:0;transform:translate(var(--x),-40px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.path{stroke-dashoffset:0}}
</style>""")
    o.append(f'<defs>{tone(p, "jt", ".08")}<radialGradient id="lg"><stop offset="0%" stop-color="{p["card_gold"]}" '
             f'stop-opacity=".9"/><stop offset="100%" stop-color="{p["card_gold"]}" stop-opacity="0"/></radialGradient></defs>')
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="{p["card"]}" '
             f'stroke="{p["card_line"]}" stroke-width="1.6"/>')
    # rolling ground along the bottom
    gy = 150
    ground = "M1,{0} C200,{1} 400,{2} 600,{0} S1000,{1} 1199,{2} L1199,{3} Q1199,{4} 1177,{4} L23,{4} Q1,{4} 1,{3} Z".format(
        gy + 30, gy + 10, gy + 44, H - 23, H - 1)
    o.append(f'<path d="{ground}" fill="{p["card2"]}"/>')
    o.append(f'<path d="{ground}" fill="url(#jt)"/>')
    # the path itself, winding from left to right
    xs = [170, 600, 1010]
    path = f"M60,{gy + 40} C150,{gy + 10} 160,{gy + 4} {xs[0]},{gy + 6} S420,{gy + 46} {xs[1]},{gy + 12} S860,{gy - 8} {xs[2]},{gy + 8} S1120,{gy + 30} 1150,{gy + 26}"
    o.append(f'<path d="{path}" fill="none" stroke="{p["card_gold"]}" stroke-opacity=".25" stroke-width="10" stroke-linecap="round"/>')
    o.append(f'<path class="path" d="{path}" fill="none" stroke="{p["card_gold"]}" stroke-width="3" '
             f'stroke-linecap="round" stroke-dasharray="1400"/>')
    ys = [gy + 6, gy + 12, gy + 8]
    for k, ((year, evs), x, y) in enumerate(zip(JOURNEY, xs, ys)):
        d = 0.8 + k * 0.9
        o.append(f'<g class="mk" style="animation-delay:{d:.1f}s">'
                 f'<circle class="lamp" cx="{x}" cy="{y - 52}" r="22" fill="url(#lg)" style="animation-delay:{k * .7:.1f}s"/>'
                 f'<path d="M{x},{y} L{x},{y - 44}" stroke="{p["card_ink"]}" stroke-opacity=".7" stroke-width="2.6"/>'
                 f'<path d="M{x - 8},{y - 44} L{x + 8},{y - 44} L{x + 6},{y - 60} L{x - 6},{y - 60} Z" fill="{p["card_gold"]}"/>'
                 f'<circle cx="{x}" cy="{y}" r="6" fill="{p["card"]}" stroke="{p["card_gold"]}" stroke-width="2.6"/></g>')
        yp, yw = label(p, year, 40, x, 66, p["card_ink"], key="display", wght=None, tracking=.08, anchor="middle")
        o.append(f'<g class="ev" style="animation-delay:{d + .15:.2f}s">{yp}')
        for i, ev in enumerate(evs):
            o.append(label(p, ev, 18, x, y + 56 + i * 26, p["card_ink"] if i == 0 else p["card_mute"],
                           wght=700 if i == 0 else 600, anchor="middle")[0])
        o.append('</g>')
    # someone still walking at the far end: this is the present
    o.append(f'<g transform="translate(1100,{gy + 26})"><g class="walk">'
             f'<circle cy="-30" r="5" fill="{p["card_ink"]}"/>'
             f'<path d="M-4,-24 L4,-24 L6,-8 L-6,-8 Z" fill="{p["card_ink"]}"/>'
             f'<path d="M-4,-8 L-6,0 M4,-8 L7,0" stroke="{p["card_ink"]}" stroke-width="2.6" stroke-linecap="round"/>'
             f'<path d="M4,-30 Q14,-33 20,-28" fill="none" stroke="{p["card_ink"]}" stroke-width="2.2" stroke-linecap="round"/></g></g>')
    o.append(label(p, "NOW", 12, 1100, gy - 22, p["card_gold"], wght=700, tracking=.3, anchor="middle")[0])
    r = rng(31)
    for _ in range(14):
        x = r.uniform(60, 1150)
        o.append(f'<circle class="mote" cx="{x:.0f}" cy="{gy + r.uniform(20, 120):.0f}" r="{r.uniform(1.4, 2.6):.1f}" '
                 f'fill="{p["card_gold"]}" style="animation-delay:{-r.uniform(0, 6):.1f}s;--x:{r.uniform(-30, 30):.0f}px"/>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    dest = os.path.join(HERE, "..", "assets")
    for p in (DAY, NIGHT):
        t = "light" if not p["night"] else "dark"
        for pr in PROJECTS:
            write(os.path.join(dest, f"card-{pr['slug']}-{t}.svg"), card(p, pr))
        write(os.path.join(dest, f"research-{t}.svg"), research(p))
        write(os.path.join(dest, f"journey-{t}.svg"), journey(p))
