"""Build the profile README visuals.

Outputs (self-contained SVG: no scripts, no CSS files, no external images):
  assets/hero.svg      animated hero. A faceted 3D crystal with lighting and a soft
                       shadow that floats gently, plus a slow particle drift and a
                       parallax grid. Motion is SMIL only.
  assets/card-*.svg    static section cards (no animation).

Inputs:
  assets/avatar.jpg    mascot avatar, embedded in the hero.

Run from the repo root:  python scripts/build_profile.py
Needs Pillow (for text measuring) and the Segoe UI fonts (Windows).
"""
import base64
import math
import os
import random

from PIL import ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")
FONT_R = "C:/Windows/Fonts/segoeui.ttf"
FONT_B = "C:/Windows/Fonts/segoeuib.ttf"
FAMILY = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"

NAVY = "#040A1C"
NAVY2 = "#071A33"
DEEP = "#0B2A52"
CYAN = "#22D3EE"
BLUE = "#3B82F6"
SKY = "#7DD3FC"
ICE = "#E6FBFF"
MUTED = "#9FB8D6"
CHIP = "#0C2440"
PAD = 30
CHIP_PAD = 12
BODY, TITLE, SMALL, LABEL = 22, 26, 18, 20

_font_cache = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_B if bold else FONT_R, size)
    return _font_cache[key]


def tw(s, size, bold=False):
    return font(size, bold).getlength(s)


def wrap(s, max_w, size, bold=False):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if tw(trial, size, bold) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


def text(x, y, s, size, fill=ICE, bold=False, anchor="start", ls=None):
    extra = (' font-weight="700"' if bold else "") + (f' letter-spacing="{ls}"' if ls else "")
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{extra} '
            f'text-anchor="{anchor}">{esc(s)}</text>')


# ---------------------------------------------------------------- blockchain visual
# Interconnected floating glass blocks in isometric 3D, with glowing network nodes and
# data particles travelling along the links. Geometry is projected here; motion is SMIL only.
VIS_U = 44                                   # px per block unit
BLOCKS = [(0, 0, 0), (1, 0, 0), (1, 0, 1), (2, 0, 1), (2, 1, 1), (0, 1, 0)]
LINKS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5)]
FACE_STYLE = {"top": ("#22D3EE", 0.46), "right": ("#1D4ED8", 0.42), "front": ("#0E7490", 0.38)}


def _proj(x, y, z):
    return ((x - z) * 0.8660 * VIS_U, ((x + z) * 0.5 - y) * VIS_U)


def _faces_of(b):
    x, y, z = b
    return {
        "top": [(x, y + 1, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)],
        "right": [(x + 1, y, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x + 1, y, z + 1)],
        "front": [(x, y, z + 1), (x + 1, y, z + 1), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)],
    }


def _centre3(b):
    return (b[0] + 0.5, b[1] + 0.5, b[2] + 0.5)


_VIS = {}


def _visual_inner():
    """Blocks, links, nodes and particles in local 400x400 coordinates, centred."""
    if "inner" in _VIS:
        return _VIS["inner"]
    pts = []
    for b in BLOCKS:
        for face in _faces_of(b).values():
            pts += [_proj(*p) for p in face]
    ox = 200 - (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
    oy = 200 - (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2

    def P(p3):
        x, y = _proj(*p3)
        return x + ox, y + oy

    out_links, out_blocks, out_nodes = [], [], []
    for n, (i, j) in enumerate(LINKS):
        a, b = P(_centre3(BLOCKS[i])), P(_centre3(BLOCKS[j]))
        out_links.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{CYAN}" '
            f'stroke-opacity="0.65" stroke-width="1.6" stroke-dasharray="6 6">'
            f'<animate attributeName="stroke-dashoffset" values="0;-24" dur="2.4s" repeatCount="indefinite"/></line>')
        path = f"M{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f}"
        for k in range(2):
            out_links.append(
                f'<rect x="-2.5" y="-2.5" width="5" height="5" fill="{ICE}">'
                f'<animateMotion dur="3.4s" begin="{k * 1.7 + n * 0.3:.1f}s" repeatCount="indefinite" path="{path}"/></rect>')

    for b in sorted(BLOCKS, key=lambda q: q[0] + q[1] + q[2]):
        for name in ("right", "front", "top"):
            col, op = FACE_STYLE[name]
            poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (P(p) for p in _faces_of(b)[name]))
            out_blocks.append(
                f'<polygon points="{poly}" fill="{col}" fill-opacity="{op}" stroke="{ICE}" '
                f'stroke-opacity="0.55" stroke-width="1.1" stroke-linejoin="round"/>')
        t0, t1 = P(_faces_of(b)["top"][0]), P(_faces_of(b)["top"][1])
        out_blocks.append(
            f'<line x1="{t0[0]:.1f}" y1="{t0[1]:.1f}" x2="{t1[0]:.1f}" y2="{t1[1]:.1f}" '
            f'stroke="{ICE}" stroke-opacity="0.85" stroke-width="1.6"/>')

    for n, b in enumerate(BLOCKS):
        cx, cy = P((b[0] + 0.5, b[1] + 1, b[2] + 0.5))
        r = 5.5
        pts4 = f"{cx:.1f},{cy - r:.1f} {cx + r:.1f},{cy:.1f} {cx:.1f},{cy + r:.1f} {cx - r:.1f},{cy:.1f}"
        out_nodes.append(
            f'<polygon points="{pts4}" fill="{ICE}" filter="url(#vglow)">'
            f'<animate attributeName="opacity" values="0.55;1;0.55" dur="3s" begin="{n * 0.5:.1f}s" repeatCount="indefinite"/></polygon>')

    _VIS["inner"] = "\n".join(out_links) + "\n" + "\n".join(out_blocks) + "\n" + "\n".join(out_nodes)
    return _VIS["inner"]


def visual_defs():
    return ('<filter id="vglow" x="-60%" y="-60%" width="220%" height="220%">'
            '<feGaussianBlur stdDeviation="3" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


def visual_group(cx, cy, k):
    """The block cluster centred at (cx, cy) on the page, scaled by k, with a gentle float."""
    tx, ty = cx - 200 * k, cy - 200 * k
    return (f'<g transform="translate({tx:.1f} {ty:.1f}) scale({k})">\n<g>'
            '<animateTransform attributeName="transform" type="translate" values="0 0;0 -10;0 0" '
            'keyTimes="0;0.5;1" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1" '
            'dur="6s" repeatCount="indefinite"/>\n'
            + _visual_inner() + '\n</g></g>')


# ---------------------------------------------------------------- hero (animated)
HERO_W, HERO_H = 1280, 440
CRYSTAL_CX, CRYSTAL_CY, CRYSTAL_SCALE = 1040, 215, 1.45


def avatar_particles(cx, cy, rnd):
    """Small cyan and blue dots drifting around the avatar. Restricted to the left, top and
    bottom so they never cross the name, which starts to the right of the avatar."""
    out = []
    for _ in range(16):
        ang = rnd.uniform(0.45 * math.pi, 1.55 * math.pi)
        rad = rnd.uniform(100, 128)
        x, y = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        r = rnd.uniform(1.2, 2.6)
        col = rnd.choice([CYAN, SKY, BLUE])
        dur = rnd.uniform(5, 9)
        amp = rnd.uniform(4, 9)
        dx = amp * rnd.choice([-1, 1])
        op = rnd.uniform(0.5, 0.9)
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" opacity="{op:.2f}">'
            f'<animate attributeName="cy" values="{y:.1f};{y - amp:.1f};{y:.1f}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cx" values="{x:.1f};{x + dx:.1f};{x:.1f}" dur="{dur * 1.3:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{op:.2f};{op * 0.3:.2f};{op:.2f}" dur="{dur * 0.7:.1f}s" repeatCount="indefinite"/>'
            '</circle>')
    return "\n    ".join(out)


def hero():
    rnd = random.Random(7)
    with open(os.path.join(ASSETS, "avatar.jpg"), "rb") as fh:
        avatar_b64 = base64.b64encode(fh.read()).decode()

    # Particles in two depth layers. The far layer drifts less, which reads as parallax.
    particles = []
    for layer, (n, rmin, rmax, dmin, dmax, drift) in enumerate([
        (42, 0.7, 1.5, 16, 24, 10),   # far
        (16, 1.8, 3.0, 8, 12, 20),    # near
    ]):
        for _ in range(n):
            x = rnd.uniform(0, HERO_W)
            y = rnd.uniform(0, HERO_H)
            r = rnd.uniform(rmin, rmax)
            dur = rnd.uniform(dmin, dmax)
            op = rnd.uniform(0.3, 0.8)
            color = SKY if layer == 0 else CYAN
            particles.append(
                f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{color}" opacity="{op:.2f}">'
                f'<animate attributeName="cy" values="{y:.0f};{y - drift:.0f};{y:.0f}" '
                f'dur="{dur:.1f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="{op:.2f};{op * 0.25:.2f};{op:.2f}" '
                f'dur="{dur / 2:.1f}s" repeatCount="indefinite"/></circle>')

    crystal_svg = visual_group(CRYSTAL_CX, CRYSTAL_CY, CRYSTAL_SCALE)

    chips = [("2×", "National Hackathon Finalist"),
             ("500+", "LeetCode problems solved"),
             ("1750+", "LeetCode contest rating")]
    chip_svg = []
    for i, (num, label) in enumerate(chips):
        x = 70 + i * 252
        y = 330
        chip_svg.append(
            f'<rect x="{x}" y="{y}" width="240" height="78" rx="16" fill="#06213F" '
            f'fill-opacity="0.8" stroke="{CYAN}" stroke-opacity="0.55" stroke-width="1.3"/>')
        chip_svg.append(text(x + 20, y + 42, num, 34, CYAN, bold=True))
        chip_svg.append(text(x + 20, y + 65, label, 15, MUTED))

    intro = ("CSE undergraduate at Chennai Institute of Technology. I build scalable backend "
             "systems and explore how AI and Web3 can solve real problems, one commit at a time.")
    intro_svg = [text(280, 244 + i * 26, line, 18, MUTED)
                 for i, line in enumerate(wrap(intro, 560, 18))]

    title = "Backend Developer | AI/ML Enthusiast | Blockchain Explorer"
    if tw(title, 21) > 600:
        print(f"warning: hero title is {tw(title, 21):.0f}px wide")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {HERO_W} {HERO_H}" width="{HERO_W}" height="{HERO_H}" role="img" aria-label="Magesh Anand U: Backend Developer, AI/ML Enthusiast, Blockchain Explorer">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{NAVY}"/><stop offset="0.55" stop-color="{NAVY2}"/><stop offset="1" stop-color="{NAVY}"/>
    </linearGradient>
    <radialGradient id="glowC" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.28"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowB" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{BLUE}" stop-opacity="0.18"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="nm" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{ICE}"/><stop offset="1" stop-color="{CYAN}"/>
    </linearGradient>
    <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
      <path d="M48 0H0V48" fill="none" stroke="{CYAN}" stroke-opacity="0.1" stroke-width="1"/>
    </pattern>
    <clipPath id="av"><circle cx="166" cy="166" r="88"/></clipPath>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="soft" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="12"/>
    </filter>
    {visual_defs()}
  </defs>

  <rect width="{HERO_W}" height="{HERO_H}" fill="url(#bg)"/>
  <circle cx="{CRYSTAL_CX}" cy="{CRYSTAL_CY}" r="420" fill="url(#glowB)" opacity="0.7"/>
  <circle cx="120" cy="440" r="380" fill="url(#glowB)"/>

  <!-- parallax layer 1: grid drifts slowly (seamless, 48px tile) -->
  <g>
    <animateTransform attributeName="transform" type="translate" from="0 0" to="48 48" dur="16s" repeatCount="indefinite"/>
    <rect x="-48" y="-48" width="{HERO_W + 96}" height="{HERO_H + 96}" fill="url(#grid)"/>
  </g>

  <!-- parallax layer 2: far particles -->
  <g>
    {chr(10).join(particles[:42])}
  </g>
  <!-- parallax layer 3: near particles -->
  <g>
    {chr(10).join(particles[42:])}
  </g>

  <!-- blockchain visual: glass blocks, network nodes, data particles -->
  {crystal_svg}

  <!-- avatar particles: small cyan/blue dots drifting around the mascot -->
  <g>
    {avatar_particles(166, 166, rnd)}
  </g>
  <!-- avatar: static ring -->
  <circle cx="166" cy="166" r="92" fill="{NAVY2}" stroke="{CYAN}" stroke-width="3" filter="url(#glow)"/>
  <image x="78" y="78" width="176" height="176" href="data:image/jpeg;base64,{avatar_b64}" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>

  <!-- identity -->
  <text x="280" y="152" font-size="60" font-weight="700" fill="url(#nm)" font-family="{FAMILY}">MAGESH ANAND U</text>
  <rect x="282" y="168" width="110" height="4" rx="2" fill="{CYAN}"/>
  <text x="280" y="200" font-size="21" fill="{SKY}" font-family="{FAMILY}">{esc(title)}</text>
  <g font-family="{FAMILY}">
    {chr(10).join(intro_svg)}
  </g>

  <!-- achievement highlights -->
  <g font-family="{FAMILY}">
    {chr(10).join(chip_svg)}
  </g>
</svg>
'''


# ---------------------------------------------------------------- static cards
class Card:
    def __init__(self, width):
        self.w = width
        self.inner = width - 2 * PAD
        self.p = []
        self.y = PAD

    def header(self, s):
        self.p.append(text(PAD, self.y + LABEL, s, LABEL, CYAN, bold=True, ls=2))
        self.y += LABEL + 12
        self.p.append(f'<rect x="{PAD}" y="{self.y}" width="64" height="3" rx="1.5" fill="{CYAN}"/>')
        self.y += 3 + 24

    def para(self, s, size=BODY, fill=MUTED, gap=14, bold=False):
        for line in wrap(s, self.inner, size, bold):
            self.p.append(text(PAD, self.y + size, line, size, fill, bold))
            self.y += round(size * 1.45)
        self.y += gap

    def bullets(self, items, size=BODY, gap=10):
        ind = 28
        for it in items:
            self.p.append(f'<circle cx="{PAD + 7}" cy="{self.y + size * 0.62:.1f}" r="5" fill="{CYAN}"/>')
            for line in wrap(it, self.inner - ind, size):
                self.p.append(text(PAD + ind, self.y + size, line, size, ICE))
                self.y += round(size * 1.45)
            self.y += gap

    def badge(self, label, size=SMALL):
        h = size + 14
        cw = tw(label, size, True) + 2 * CHIP_PAD + 4
        self.p.append(f'<rect x="{PAD}" y="{self.y}" width="{cw:.1f}" height="{h}" rx="{h / 2}" fill="{CYAN}"/>')
        self.p.append(text(PAD + cw / 2, self.y + h / 2 + size * 0.36, label, size, NAVY, True, "middle"))
        self.y += h + 16

    def chips(self, labels, size=SMALL, bold=False, gap=10):
        h = size + 16
        x, ry = PAD, self.y
        for lab in labels:
            cw = tw(lab, size, bold) + 2 * CHIP_PAD
            if x + cw > self.w - PAD + 0.5 and x > PAD:
                x = PAD
                ry += h + gap
            self.p.append(f'<rect x="{x:.1f}" y="{ry}" width="{cw:.1f}" height="{h}" rx="{h / 2}" '
                          f'fill="{CHIP}" stroke="{CYAN}" stroke-opacity="0.6" stroke-width="1.2"/>')
            self.p.append(text(x + cw / 2, ry + h / 2 + size * 0.36, lab, size, ICE, bold, "middle"))
            x += cw + gap
        self.y = ry + h + 18

    def item(self, title, desc=None, tags=None, gap=14):
        self.p.append(text(PAD, self.y + TITLE, title, TITLE, ICE, bold=True))
        self.y += round(TITLE * 1.5)
        if desc:
            self.para(desc, SMALL + 3, MUTED, gap=10)
        if tags:
            self.chips(tags)
        self.y += gap

    def stats(self, items):
        col = self.inner / len(items)
        top = self.y
        nlines = 1
        for i, (num, lab) in enumerate(items):
            cx = PAD + col * i + col / 2
            self.p.append(text(cx, top + 52, num, 50, CYAN, bold=True, anchor="middle"))
            lines = wrap(lab, col - 20, SMALL)
            nlines = max(nlines, len(lines))
            for j, line in enumerate(lines):
                self.p.append(text(cx, top + 92 + j * 25, line, SMALL, ICE, anchor="middle"))
        self.y = top + 92 + (nlines - 1) * 25 + 26

    def svg(self, aria):
        H = int(round(self.y + PAD - 10))
        W = self.w
        body = "\n".join(self.p)
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(aria)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY2}"/><stop offset="1" stop-color="#060F24"/></linearGradient>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
  </defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="url(#bg)" stroke="url(#edge)" stroke-opacity="0.55" stroke-width="1.5"/>
  <g font-family="{FAMILY}">
{body}
  </g>
</svg>
'''


SKILLS = [
    ("Languages", ["C++", "Java", "JavaScript", "Python", "SQL", "Solidity"]),
    ("Frontend", ["React.js", "HTML5", "CSS3", "Tailwind CSS", "Vite"]),
    ("Backend", ["Node.js", "Express.js", "Flask", "REST APIs"]),
    ("Databases", ["PostgreSQL", "Supabase", "Firebase", "MongoDB", "SQLite"]),
    ("AI/ML", ["OpenAI", "Google Gemini", "Groq", "Anthropic Claude", "Machine Learning",
               "LLMs", "AI Agents"]),
    ("Blockchain", ["Solidity", "Ethereum", "Tezos", "Smart Contracts"]),
    ("Tools", ["Git", "GitHub", "VS Code", "Postman", "Docker", "npm", "pnpm", "Render"]),
]


def experience():
    c = Card(640)
    c.header("01 // EXPERIENCE & LEADERSHIP")
    c.p.append(text(PAD, c.y + TITLE, "Annexra Private Limited", TITLE, ICE, bold=True))
    c.y += round(TITLE * 1.5)
    c.badge("Backend Developer Intern")
    c.para("August 2026 – November 2026 (4 months)", SMALL + 3, MUTED, gap=12)
    c.bullets(["Worked on backend development and software engineering responsibilities."])
    return c, "Experience and leadership"


def achievements():
    c = Card(640)
    c.header("02 // ACHIEVEMENTS")
    c.stats([("2×", "National Hackathon Finalist"),
             ("500+", "LeetCode problems solved"),
             ("1750+", "LeetCode contest rating")])
    return c, "Achievements"


def education():
    c = Card(640)
    c.header("03 // EDUCATION")
    c.para("B.E. Computer Science and Engineering", TITLE, ICE, gap=6, bold=True)
    c.para("Chennai Institute of Technology, Chennai", BODY, MUTED, gap=12)
    c.chips(["CGPA: 8.75"], bold=True)
    return c, "Education"


def exploring():
    c = Card(640)
    c.header("04 // CURRENTLY EXPLORING")
    c.bullets([
        "Advanced Machine Learning",
        "AI Agents and Multi-Agent Systems",
        "Retrieval-Augmented Generation (RAG)",
        "Advanced Data Structures and Algorithms",
        "Scalable Backend Architecture",
        "Blockchain and Web3 Development",
    ])
    return c, "Currently exploring"


def projects():
    c = Card(640)
    c.header("05 // FEATURED PROJECTS")
    c.item("SecondbrainAgent",
           "AI-powered GitLab code scanner that finds TODOs, FIXMEs and HACKs, ranks them with a "
           "Groq LLM and visualizes technical debt on a dashboard.",
           ["Groq", "AI", "HTML"], gap=PROJECT_GAP)
    c.item("Bit-Coin-Price-Prediction",
           "Machine learning model that forecasts Bitcoin prices using feature engineering, "
           "Ridge Regression and interactive charts.",
           ["Python", "Machine Learning"], gap=PROJECT_GAP)
    c.item("Paytrack",
           "Smart invoice and UPI payment manager for freelancers and small businesses, with revenue "
           "and outstanding-balance tracking.",
           ["JavaScript", "Fintech"], gap=PROJECT_GAP)
    c.item("Blockchain-voting-system", "Blockchain-based voting system.", ["HTML", "Blockchain"], gap=PROJECT_GAP)
    return c, "Featured projects"


def about():
    c = Card(640)
    c.header("06 // ABOUT")
    c.bullets([
        "CSE undergraduate at Chennai Institute of Technology",
        "Backend development and software engineering",
        "AI, machine learning and Generative AI",
        "Blockchain and Web3",
        "Data structures and algorithms in C++",
        "Open source contributions and hackathons",
        "Building scalable, real-world applications",
    ])
    return c, "About"


def skills():
    c = Card(1280)
    c.header("07 // TECHNICAL SKILLS")
    for group, items in SKILLS:
        c.p.append(text(PAD, c.y + SMALL + 4, group.upper(), SMALL, CYAN, bold=True, ls=1.5))
        c.y += SMALL + 14
        c.chips(items)
    return c, "Technical skills"


def connect():
    c = Card(1280)
    c.header("08 // LET'S CONNECT")
    c.para("Always open to learning, collaborating on interesting projects, contributing to open "
           "source, and connecting with developers.", BODY, MUTED)
    return c, "Let's connect"


PROJECT_GAP = 14  # spacing between project entries; tuned so both README columns end level

CARDS = {
    "card-experience": experience,
    "card-achievements": achievements,
    "card-education": education,
    "card-exploring": exploring,
    "card-projects": projects,
    "card-about": about,
    "card-skills": skills,
    "card-connect": connect,
}


def main():
    with open(os.path.join(ASSETS, "hero.svg"), "w", encoding="utf-8") as fh:
        fh.write(hero())
    print("hero.svg written")
    with open(os.path.join(ASSETS, "blockchain-visual.svg"), "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                 'viewBox="0 0 400 400" width="400" height="400" role="img" aria-label="Blockchain visual">'
                 '<defs>' + visual_defs() + '</defs>\n' + visual_group(200, 200, 1.0) + '\n</svg>\n')
    print("blockchain-visual.svg written")
    for name, fn in CARDS.items():
        card, aria = fn()
        with open(os.path.join(ASSETS, f"{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(card.svg(aria))
        print(f"{name}.svg  {card.w}x{int(round(card.y + PAD - 10))}")


if __name__ == "__main__":
    main()
