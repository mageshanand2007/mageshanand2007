"""Build the profile README visuals.

Outputs (self-contained SVG: no scripts, no CSS files, no external images):
  assets/hero.svg      animated hero. SMIL animation only: rotating wireframe sphere,
                       orbit ring, floating particles, parallax grid, scan line.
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


# ---------------------------------------------------------------- hero (animated)
HERO_W, HERO_H = 1280, 440
SPHERE_CX, SPHERE_CY, SPHERE_R = 1070, 212, 146


def hero():
    rnd = random.Random(7)
    with open(os.path.join(ASSETS, "avatar.jpg"), "rb") as fh:
        avatar_b64 = base64.b64encode(fh.read()).decode()

    # Particles: two depth layers. The far layer drifts less, which reads as parallax.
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

    # Wireframe sphere. Meridians are ellipses whose rx follows |cos(angle)|, so
    # they sweep around the vertical axis: a 3D rotation without any per-frame paths.
    cx, cy, r = SPHERE_CX, SPHERE_CY, SPHERE_R
    meridians = []
    for i in range(12):
        phase = i * 15
        vals = [r * abs(math.cos(math.radians(phase + f * 5))) for f in range(37)]
        vs = ";".join(f"{v:.1f}" for v in vals)
        meridians.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{vals[0]:.1f}" ry="{r}" fill="none" '
            f'stroke="url(#ring)" stroke-width="1.3" opacity="0.85">'
            f'<animate attributeName="rx" values="{vs}" dur="12s" repeatCount="indefinite"/></ellipse>')

    # Latitude rings, drawn as tilted ellipses (viewed from slightly above).
    parallels = []
    for lat in (-60, -30, 0, 30, 60):
        rx = r * math.cos(math.radians(lat))
        ry = rx * 0.24
        py = cy - r * math.sin(math.radians(lat)) * 0.97
        parallels.append(
            f'<ellipse cx="{cx}" cy="{py:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="none" '
            f'stroke="{CYAN}" stroke-width="1" opacity="0.45"/>')

    orbit_rx = 190
    orbit_d = (f"M {cx - orbit_rx} {cy} a {orbit_rx} 60 0 1 0 {2 * orbit_rx} "
               f"a {orbit_rx} 60 0 1 0 {-2 * orbit_rx} 0")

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
    intro_lines = wrap(intro, 560, 18)
    intro_svg = [text(280, 244 + i * 26, line, 18, MUTED) for i, line in enumerate(intro_lines)]

    title = "Backend Developer | AI/ML Enthusiast | Blockchain Explorer"
    if tw(title, 21) > 600:
        print(f"warning: hero title is {tw(title, 21):.0f}px wide")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {HERO_W} {HERO_H}" width="{HERO_W}" height="{HERO_H}" role="img" aria-label="Magesh Anand U: Backend Developer, AI/ML Enthusiast, Blockchain Explorer">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{NAVY}"/><stop offset="0.55" stop-color="{NAVY2}"/><stop offset="1" stop-color="{NAVY}"/>
    </linearGradient>
    <radialGradient id="glowC" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.22"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowB" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{BLUE}" stop-opacity="0.18"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="body" cx="0.38" cy="0.32" r="0.75">
      <stop offset="0" stop-color="#0E3A63" stop-opacity="0.75"/><stop offset="1" stop-color="#040A1C" stop-opacity="0.55"/>
    </radialGradient>
    <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{ICE}"/><stop offset="1" stop-color="{CYAN}"/>
    </linearGradient>
    <linearGradient id="nm" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{ICE}"/><stop offset="1" stop-color="{CYAN}"/>
    </linearGradient>
    <linearGradient id="scan" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset="0.5" stop-color="{CYAN}" stop-opacity="0.5"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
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
      <feGaussianBlur stdDeviation="14"/>
    </filter>
  </defs>

  <rect width="{HERO_W}" height="{HERO_H}" fill="url(#bg)"/>
  <circle cx="{cx}" cy="{cy}" r="430" fill="url(#glowC)"/>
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

  <!-- scan line -->
  <rect x="0" y="0" width="{HERO_W}" height="2" fill="url(#scan)">
    <animate attributeName="y" values="0;{HERO_H}" dur="7s" repeatCount="indefinite"/>
  </rect>

  <!-- holographic sphere, floating -->
  <g>
    <animateTransform attributeName="transform" type="translate" values="0 0;0 -12;0 0" dur="6s" repeatCount="indefinite"/>
    <circle cx="{cx}" cy="{cy}" r="{r + 16}" fill="url(#glowC)" opacity="0.9"/>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#body)" stroke="{CYAN}" stroke-opacity="0.8" stroke-width="1.6" filter="url(#glow)"/>
    <g filter="url(#glow)">
      {chr(10).join(parallels)}
      {chr(10).join(meridians)}
    </g>
    <circle cx="{cx - 58}" cy="{cy - 62}" r="36" fill="{ICE}" opacity="0.12" filter="url(#soft)"/>
  </g>

  <!-- orbit ring with a travelling light -->
  <g transform="rotate(-18 {cx} {cy})">
    <path d="{orbit_d}" fill="none" stroke="{CYAN}" stroke-opacity="0.4" stroke-width="1.2" stroke-dasharray="4 7"/>
    <path id="orbit" d="{orbit_d}" fill="none" stroke="none"/>
    <circle r="6" fill="{ICE}" filter="url(#glow)">
      <animateMotion dur="9s" repeatCount="indefinite"><mpath xlink:href="#orbit"/></animateMotion>
    </circle>
  </g>

  <!-- avatar -->
  <circle cx="166" cy="166" r="104" fill="none" stroke="{CYAN}" stroke-dasharray="6 10" stroke-opacity="0.6" stroke-width="1.5">
    <animateTransform attributeName="transform" type="rotate" from="0 166 166" to="360 166 166" dur="30s" repeatCount="indefinite"/>
  </circle>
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

    def item(self, title, desc=None, tags=None):
        self.p.append(text(PAD, self.y + TITLE, title, TITLE, ICE, bold=True))
        self.y += round(TITLE * 1.5)
        if desc:
            self.para(desc, SMALL + 3, MUTED, gap=10)
        if tags:
            self.chips(tags)
        self.y += 14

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
    c.item("Hackathons", "2× National Hackathon Finalist, competing at national level.")
    c.item("Open Source", "Open source contributions and public projects on GitHub.")
    return c, "Experience and leadership"


def projects():
    c = Card(640)
    c.header("02 // FEATURED PROJECTS")
    c.item("SecondbrainAgent",
           "AI-powered GitLab code scanner that finds TODOs, FIXMEs and HACKs, ranks them with a "
           "Groq LLM and visualizes technical debt on a dashboard.",
           ["Groq", "AI", "HTML"])
    c.item("Bit-Coin-Price-Prediction",
           "Machine learning model that forecasts Bitcoin prices using feature engineering, "
           "Ridge Regression and interactive charts.",
           ["Python", "Machine Learning"])
    c.item("Paytrack",
           "Smart invoice and UPI payment manager for freelancers and small businesses, with revenue "
           "and outstanding-balance tracking.",
           ["JavaScript", "Fintech"])
    c.item("Blockchain-voting-system", "Blockchain-based voting system.", ["HTML", "Blockchain"])
    return c, "Featured projects"


def skills():
    c = Card(1280)
    c.header("03 // TECHNICAL SKILLS")
    for group, items in SKILLS:
        c.p.append(text(PAD, c.y + SMALL + 4, group.upper(), SMALL, CYAN, bold=True, ls=1.5))
        c.y += SMALL + 14
        c.chips(items)
    return c, "Technical skills"


def achievements():
    c = Card(640)
    c.header("04 // ACHIEVEMENTS")
    c.stats([("2×", "National Hackathon Finalist"),
             ("500+", "LeetCode problems solved"),
             ("1750+", "LeetCode contest rating")])
    return c, "Achievements"


def education():
    c = Card(640)
    c.header("05 // EDUCATION")
    c.para("B.E. Computer Science and Engineering", TITLE, ICE, gap=6, bold=True)
    c.para("Chennai Institute of Technology, Chennai", BODY, MUTED, gap=12)
    c.chips(["CGPA: 8.75"], bold=True)
    return c, "Education"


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


def exploring():
    c = Card(640)
    c.header("07 // CURRENTLY EXPLORING")
    c.bullets([
        "Advanced Machine Learning",
        "AI Agents and Multi-Agent Systems",
        "Retrieval-Augmented Generation (RAG)",
        "Advanced Data Structures and Algorithms",
        "Scalable Backend Architecture",
        "Blockchain and Web3 Development",
    ])
    return c, "Currently exploring"


def connect():
    c = Card(1280)
    c.header("08 // LET'S CONNECT")
    c.para("Always open to learning, collaborating on interesting projects, contributing to open "
           "source, and connecting with developers.", BODY, MUTED)
    return c, "Let's connect"


CARDS = {
    "card-experience": experience,
    "card-projects": projects,
    "card-skills": skills,
    "card-achievements": achievements,
    "card-education": education,
    "card-about": about,
    "card-exploring": exploring,
    "card-connect": connect,
}


def main():
    with open(os.path.join(ASSETS, "hero.svg"), "w", encoding="utf-8") as fh:
        fh.write(hero())
    print(f"hero.svg written")
    for name, fn in CARDS.items():
        card, aria = fn()
        with open(os.path.join(ASSETS, f"{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(card.svg(aria))
        print(f"{name}.svg  {card.w}x{int(round(card.y + PAD - 10))}")


if __name__ == "__main__":
    main()
