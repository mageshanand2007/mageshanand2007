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


# ---------------------------------------------------------------- blockchain network visual
# One large electric-blue cube at the centre, six smaller cubes on a hexagonal ring around it,
# thin network links, gold nodes on selected links, a soft ground shadow and reflections.
# Isometric projection with three visible faces per cube; lighting comes from the gradients.
# Motion is SMIL only: each cube bobs gently and the links carry a slow dash flow.
NET_U = 60
NET_CENTRE = 200
RING_R = 2.3
CUBES = [(0.0, 0.0, 0.0, 1.0)]
for _k in range(6):
    _t = math.radians(60 * _k)
    CUBES.append((RING_R * math.cos(_t), 0.45 if _k % 2 else -0.35, RING_R * math.sin(_t), 0.42))
NET_LINKS = [(0, i) for i in range(1, 7)] + [(i, i % 6 + 1) for i in range(1, 7)]
GOLD_LINKS = {0, 2, 4}                          # indices into NET_LINKS that carry a gold node
GOLD = "#FACC15"


def _net_proj(x, y, z):
    return ((x - z) * 0.8660 * NET_U + NET_CENTRE, ((x + z) * 0.5 - y) * NET_U + NET_CENTRE)


def _cube_faces(c):
    cx, cy, cz, sz = c
    h = sz / 2
    x0, x1, y0, y1, z0, z1 = cx - h, cx + h, cy - h, cy + h, cz - h, cz + h
    return {
        "top": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        "right": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
        "front": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
    }


_NET = {}


def _network_inner():
    if "inner" in _NET:
        return _NET["inner"]
    centres = [_net_proj(c[0], c[1], c[2]) for c in CUBES]
    shadow_c = _net_proj(0.0, -1.35, 0.0)          # ground plane below the cluster (+y is up)
    shadow = (f'<ellipse cx="{shadow_c[0]:.1f}" cy="{shadow_c[1]:.1f}" rx="150" ry="30" fill="#000000" '
              f'opacity="0.55" filter="url(#shd)"><animate attributeName="rx" values="150;136;150" dur="7s" '
              f'repeatCount="indefinite"/></ellipse>')
    lines, nodes, cubes = [], [], []
    for n, (a, b) in enumerate(NET_LINKS):
        (x1, y1), (x2, y2) = centres[a], centres[b]
        lines.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#67E8F9" '
            f'stroke-opacity="0.5" stroke-width="1" stroke-dasharray="4 6">'
            f'<animate attributeName="stroke-dashoffset" values="0;-20" dur="3s" repeatCount="indefinite"/></line>')
        if n in GOLD_LINKS:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            nodes.append(
                f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="3.4" fill="{GOLD}" filter="url(#ngl)">'
                f'<animate attributeName="opacity" values="0.55;1;0.55" dur="3s" begin="{n * 0.4:.1f}s" '
                f'repeatCount="indefinite"/></circle>')

    for i in sorted(range(len(CUBES)), key=lambda k: sum(CUBES[k][:3])):
        big = i == 0
        if big:
            fills = {"top": ("url(#nTop)", 0.95), "right": ("url(#nRight)", 0.93), "front": ("url(#nFront)", 0.9)}
        else:
            fills = {"top": ("url(#sTop)", 0.72), "right": ("url(#sRight)", 0.66), "front": ("url(#sFront)", 0.6)}
        faces = _cube_faces(CUBES[i])
        parts = []
        for name in ("right", "front", "top"):
            poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (_net_proj(*q) for q in faces[name]))
            fill, op = fills[name]
            parts.append(f'<polygon points="{poly}" fill="{fill}" fill-opacity="{op}" stroke="#E6FBFF" '
                         f'stroke-opacity="0.65" stroke-width="1.1" stroke-linejoin="round"/>')
            if name == "top":
                # reflection: a soft white sheen across the top face
                parts.append(f'<polygon points="{poly}" fill="url(#refl)" stroke="none"/>')
        t0, t1 = _net_proj(*faces["top"][0]), _net_proj(*faces["top"][1])
        parts.append(f'<line x1="{t0[0]:.1f}" y1="{t0[1]:.1f}" x2="{t1[0]:.1f}" y2="{t1[1]:.1f}" '
                     f'stroke="#E6FBFF" stroke-opacity="0.95" stroke-width="1.5"/>')
        bob = 3.5 if big else 2.2
        dur = 6.5 if big else 5.0 + (i % 3) * 0.7
        cubes.append(
            f'<g filter="url(#cglow)"><animateTransform attributeName="transform" type="translate" '
            f'values="0 0;0 -{bob};0 0" dur="{dur:.1f}s" repeatCount="indefinite"/>' + "\n".join(parts) + "</g>")

    _NET["inner"] = (shadow + "\n" + "\n".join(lines) + "\n" + "\n".join(cubes) + "\n" + "\n".join(nodes))
    return _NET["inner"]


def visual_defs():
    return ('<linearGradient id="nTop" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#BAE6FD"/>'
            '<stop offset="1" stop-color="#2563EB"/></linearGradient>'
            '<linearGradient id="nRight" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3B82F6"/>'
            '<stop offset="1" stop-color="#1E3A8A"/></linearGradient>'
            '<linearGradient id="nFront" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#22D3EE"/>'
            '<stop offset="1" stop-color="#0C4A6E"/></linearGradient>'
            '<linearGradient id="sTop" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#67E8F9"/>'
            '<stop offset="1" stop-color="#1D4ED8"/></linearGradient>'
            '<linearGradient id="sRight" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2563EB"/>'
            '<stop offset="1" stop-color="#172554"/></linearGradient>'
            '<linearGradient id="sFront" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06B6D4"/>'
            '<stop offset="1" stop-color="#083344"/></linearGradient>'
            '<linearGradient id="refl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.38"/>'
            '<stop offset="0.6" stop-color="#FFFFFF" stop-opacity="0.04"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
            '<filter id="ngl" x="-80%" y="-80%" width="260%" height="260%">'
            '<feGaussianBlur stdDeviation="3" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="cglow" x="-30%" y="-30%" width="160%" height="160%">'
            '<feGaussianBlur stdDeviation="2.2" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<filter id="shd" x="-50%" y="-200%" width="200%" height="500%">'
            '<feGaussianBlur stdDeviation="10"/></filter>'
            '<filter id="pglow" x="-150%" y="-150%" width="400%" height="400%">'
            '<feGaussianBlur stdDeviation="1.6" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


def visual_group(cx, cy, k):
    """The network centred at (cx, cy) on the page, scaled by k, with a gentle float."""
    tx, ty = cx - 200 * k, cy - 200 * k
    return (f'<g transform="translate({tx:.1f} {ty:.1f}) scale({k})">\n<g>'
            '<animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0" '
            'keyTimes="0;0.5;1" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1" '
            'dur="7s" repeatCount="indefinite"/>\n'
            + _network_inner() + '\n</g></g>')


# ---------------------------------------------------------------- hero (animated)
HERO_W, HERO_H = 1280, 500
CRYSTAL_CX, CRYSTAL_CY, CRYSTAL_SCALE = 1095, 250, 0.95


def avatar_particles(cx, cy, rnd):
    """Small glowing cyan and blue particles circulating around the avatar, outside its ring.
    Each runs a full circular path at its own radius, size and speed. Radii are kept below
    the name's left edge, so the particles never cross the text."""
    out = []
    for _ in range(9):
        r = rnd.uniform(102, 112)
        dur = rnd.uniform(6, 14)
        ang = rnd.uniform(0, 360)
        size = rnd.uniform(1.6, 3.4)
        col = rnd.choice([CYAN, SKY, "#60A5FA"])
        path = (f"M0,0 a{r:.1f},{r:.1f} 0 1,0 {2 * r:.1f},0 "
                f"a{r:.1f},{r:.1f} 0 1,0 {-2 * r:.1f},0")
        out.append(
            f'<g transform="rotate({ang:.0f} {cx} {cy})">'
            f'<circle cx="{cx - r:.1f}" cy="{cy}" r="{size:.1f}" fill="{col}" opacity="0.85" filter="url(#pglow)">'
            f'<animateMotion dur="{dur:.1f}s" repeatCount="indefinite" path="{path}"/></circle></g>')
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

  <g transform="translate(-30 -2) scale(1.05)">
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
    c.header("02 // EXPERIENCE & LEADERSHIP")
    c.p.append(text(PAD, c.y + TITLE, "Annexra Private Limited", TITLE, ICE, bold=True))
    c.y += round(TITLE * 1.5)
    c.badge("Backend Developer Intern")
    c.para("August 2026 – November 2026 (4 months)", SMALL + 3, MUTED, gap=12)
    c.bullets(["Worked on backend development and software engineering responsibilities."])
    return c, "Experience and leadership"


def education():
    c = Card(640)
    c.header("04 // EDUCATION")
    c.para("B.E. Computer Science and Engineering", TITLE, ICE, gap=6, bold=True)
    c.para("Chennai Institute of Technology, Chennai", BODY, MUTED, gap=12)
    c.chips(["CGPA: 8.75"], bold=True)
    return c, "Education"


def exploring():
    c = Card(640)
    c.header("03 // CURRENTLY EXPLORING")
    c.bullets([
        "Advanced Machine Learning",
        "AI Agents and Multi-Agent Systems",
        "Retrieval-Augmented Generation (RAG)",
        "Advanced Data Structures and Algorithms",
        "Scalable Backend Architecture",
        "Blockchain and Web3 Development",
    ])
    return c, "Currently exploring"


def about():
    c = Card(640)
    c.header("05 // ABOUT")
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
    c.header("06 // TECHNICAL SKILLS")
    for group, items in SKILLS:
        c.p.append(text(PAD, c.y + SMALL + 4, group.upper(), SMALL, CYAN, bold=True, ls=1.5))
        c.y += SMALL + 14
        c.chips(items)
    return c, "Technical skills"


def connect():
    c = Card(1280)
    c.header("07 // LET'S CONNECT")
    c.para("Always open to learning, collaborating on interesting projects, contributing to open "
           "source, and connecting with developers.", BODY, MUTED)
    return c, "Let's connect"


PROJECT_GAP = 14  # spacing between project entries; tuned so both README columns end level

CARDS = {
    "card-experience": experience,
    "card-education": education,
    "card-exploring": exploring,
    "card-about": about,
    "card-skills": skills,
    "card-connect": connect,
}


# ---------------------------------------------------------------- featured project cards
# Six identical glass cards. Every card goes through the same function with the same size,
# so their glow, border, depth and shadow match exactly. The README wraps each card in a link.
PROJECTS = [
    ("Golden Hour", "Golden-Hour",
     "AI-powered emergency assistance platform featuring intelligent voice interaction and real-time emergency support."),
    ("FrostGuard", "Frost-Guard",
     "Winter emergency management platform for Toronto, providing weather intelligence, risk monitoring and emergency coordination."),
    ("Multi-Agent AI Design", "Multi-Agent-AI-design-Review",
     "An AI-powered multi-agent system designed to review software architecture and engineering decisions. Uses coordinated AI agents to analyze designs, identify issues and provide actionable recommendations."),
    ("CodePulse", "code-pulse",
     "AI-powered GitHub repository analyzer that evaluates code quality, security, and project health. Get instant insights and recommendations to improve your codebase."),
    ("Second Brain", "SecondbrainAgent",
     "AI-powered GitLab scanner that identifies TODOs, FIXMEs and HACKs, using Groq AI to prioritize technical debt."),
    ("Bitcoin Price Prediction", "Bit-Coin-Price-Prediction",
     "Machine learning project predicting Bitcoin prices using historical data, feature engineering and Ridge Regression."),
]
PROJ_W = 640
PROJ_INNER_W = 612 - 2 * 30
PROJ_DESC_SIZE, PROJ_DESC_LEAD = 21, 31


def project_card_height():
    lines = max(len(wrap(desc, PROJ_INNER_W, PROJ_DESC_SIZE)) for _, _, desc in PROJECTS)
    return 30 + 26 + 22 + 3 + 26 + lines * PROJ_DESC_LEAD + 30


def project_card_svg(title, desc, card_h):
    x, y, w = 14, 14, 612
    h = card_h
    svg_h = h + 40
    lines = wrap(desc, PROJ_INNER_W, PROJ_DESC_SIZE)
    body = [
        f'<rect x="{x + 6}" y="{y + 14}" width="{w - 12}" height="{h - 10}" rx="22" fill="#000000" opacity="0.55" filter="url(#pshadow)"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="url(#pbg)"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h * 0.5:.0f}" rx="22" fill="url(#psheen)"/>',
        f'<rect x="{x - 1}" y="{y - 1}" width="{w + 2}" height="{h + 2}" rx="23" fill="none" stroke="url(#pedge)" stroke-width="3" opacity="0.6" filter="url(#pglow)"/>',
        f'<rect x="{x + 0.75}" y="{y + 0.75}" width="{w - 1.5}" height="{h - 1.5}" rx="22" fill="none" stroke="url(#pedge)" stroke-width="1.5"/>',
        f'<line x1="{x + 22}" y1="{y + 1.5}" x2="{x + w - 22}" y2="{y + 1.5}" stroke="#E6FBFF" stroke-opacity="0.35" stroke-width="1"/>',
        text(x + 30, y + 30 + 26, title, 26, ICE, bold=True),
        f'<rect x="{x + 30}" y="{y + 30 + 26 + 10}" width="56" height="3" rx="1.5" fill="{CYAN}"/>',
    ]
    dy = y + 30 + 26 + 22 + 3 + 26
    for i, line in enumerate(lines):
        body.append(text(x + 30, dy + i * PROJ_DESC_LEAD, line, PROJ_DESC_SIZE, MUTED))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PROJ_W} {svg_h}" width="{PROJ_W}" height="{svg_h}" role="img" aria-label="{esc(title)}">
  <defs>
    <linearGradient id="pbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0E2747"/><stop offset="1" stop-color="#061227"/></linearGradient>
    <linearGradient id="psheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.09"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
    <linearGradient id="pedge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
    <filter id="pglow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5"/></filter>
    <filter id="pshadow" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur stdDeviation="9"/></filter>
  </defs>
  <g font-family="{FAMILY}">
{chr(10).join(body)}
  </g>
</svg>
'''


def write_projects():
    h = project_card_height()
    for i, (title, repo, desc) in enumerate(PROJECTS, start=1):
        with open(os.path.join(ASSETS, f"project-{i}.svg"), "w", encoding="utf-8") as fh:
            fh.write(project_card_svg(title, desc, h))
    print(f"project-1..6.svg written at {PROJ_W}x{h + 40}")


def main():
    write_projects()
    with open(os.path.join(ASSETS, "hero.svg"), "w", encoding="utf-8") as fh:
        fh.write(hero())
    print("hero.svg written")
    with open(os.path.join(ASSETS, "blockchain-network.svg"), "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                 'viewBox="0 0 400 400" width="400" height="400" role="img" aria-label="Blockchain network">'
                 '<defs>' + visual_defs() + '</defs>\n' + visual_group(200, 200, 1.0) + '\n</svg>\n')
    print("blockchain-network.svg written")
    for name, fn in CARDS.items():
        card, aria = fn()
        with open(os.path.join(ASSETS, f"{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(card.svg(aria))
        print(f"{name}.svg  {card.w}x{int(round(card.y + PAD - 10))}")


if __name__ == "__main__":
    main()
