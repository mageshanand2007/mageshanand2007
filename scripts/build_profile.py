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


# ---------------------------------------------------------------- 3D crystal
# A crystal cluster: a central hexagonal crystal, two smaller satellites and an inner
# octahedral energy core. Geometry is real 3D. Each frame is projected orthographically,
# back faces are culled, and each facet is shaded with one key light plus a Fresnel
# term (edges glow). Frames are baked into SMIL `values`, so the motion is a slow,
# looping yaw and pitch sway with no script and no CSS.
CRYSTAL_BOX = 400           # local viewBox of the crystal, in px
CRYSTAL_UNIT = 118          # px per object unit
CRYSTAL_FRAMES = 24         # keyframes per loop (linear between frames)
CRYSTAL_LOOP_S = 48         # seconds per loop
YAW0, PITCH0 = -0.42, 0.18  # base three-quarter view
YAW_AMP, PITCH_AMP = 0.40, 0.14


def _rot_x(p, a):
    x, y, z = p
    return (x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a))


def _rot_y(p, a):
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def _rot_z(p, a):
    x, y, z = p
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(v):
    m = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / m, v[1] / m, v[2] / m)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    t = max(0.0, min(1.0, t))
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * t):02X}" for i in range(3))


def _hex_bipyramid(rad, top, bot):
    """Triangles of a hexagonal bipyramid around the origin, pointed top and bottom."""
    g = [(rad * math.cos(math.radians(60 * k)), 0.0, rad * math.sin(math.radians(60 * k)))
         for k in range(6)]
    T, B = (0.0, -top, 0.0), (0.0, bot, 0.0)
    tris = []
    for k in range(6):
        g0, g1 = g[k], g[(k + 1) % 6]
        tris.append((T, g0, g1))
        tris.append((B, g1, g0))
    return tris


def _octahedron(a):
    tris = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                tris.append(((sx * a, 0.0, 0.0), (0.0, sy * a, 0.0), (0.0, 0.0, sz * a)))
    return tris


def _place(tris, tilt, offset):
    return [tuple(_add(_rot_z(p, tilt), offset) for p in t) for t in tris]


def _faces(tris, center, tag):
    """Attach an outward unit normal (object space) to each triangle."""
    out = []
    for t in tris:
        n = _norm(_cross(_sub(t[1], t[0]), _sub(t[2], t[0])))
        cen = tuple(sum(p[i] for p in t) / 3 for i in range(3))
        if _dot(n, _sub(cen, center)) < 0:
            n = (-n[0], -n[1], -n[2])
        out.append({"v": t, "n": n, "tag": tag})
    return out


def _scene():
    faces = []
    faces += _faces(_hex_bipyramid(0.95, 1.35, 1.05), (0.0, 0.0, 0.0), "main")
    for offset, tilt in [((-0.80, 0.42, 0.22), -0.35), ((0.74, 0.52, -0.30), 0.45)]:
        tris = _place(_hex_bipyramid(0.95 * 0.42, 1.35 * 0.42, 1.05 * 0.42), tilt, offset)
        faces += _faces(tris, offset, "sat")
    core = _octahedron(0.40)
    faces = _faces(core, (0.0, 0.0, 0.0), "core") + faces   # core is drawn first (underneath)
    return faces


def _frame_pose(k):
    th = 2 * math.pi * k / CRYSTAL_FRAMES
    return YAW0 + YAW_AMP * math.sin(th), PITCH0 + PITCH_AMP * math.sin(2 * th)


_LIGHT = _norm((-0.5, -0.75, 0.8))
_HALF = _norm(_add(_LIGHT, (0.0, 0.0, 1.0)))


def _pose_points(faces):
    """For each face, the projected points, colours and opacities for every frame."""
    data = {id(f): {"pts": [], "fill": [], "fo": [], "so": []} for f in faces}
    for k in range(CRYSTAL_FRAMES):
        yaw, pitch = _frame_pose(k)

        def world(p):
            return _rot_x(_rot_y(p, yaw), pitch)

        for f in faces:
            vs = [world(p) for p in f["v"]]
            n = world(f["n"])
            d = max(0.0, _dot(n, _LIGHT))
            spec = max(0.0, _dot(n, _HALF)) ** 28
            fres = (1.0 - n[2]) ** 2
            front = n[2] > 0.02
            if f["tag"] == "core":
                col = _mix("#0EA5E9", ICE, 0.25 + 0.6 * spec)
                fo = (0.55 + 0.35 * d) if front else 0.0
                so = 0.0
            else:
                col = _mix(_mix(DEEP, CYAN, 0.12 + 0.88 * d), ICE, min(1.0, 0.85 * spec + 0.2 * fres))
                fo = (0.18 + 0.42 * fres + 0.18 * d) if front else 0.0
                so = (0.25 + 0.45 * fres) if front else 0.0
            pts = " ".join(f"{200 + CRYSTAL_UNIT * v[0]:.0f},{200 + CRYSTAL_UNIT * v[1]:.0f}" for v in vs)
            rec = data[id(f)]
            rec["pts"].append(pts)
            rec["fill"].append(col)
            rec["fo"].append(f"{fo:.2f}")
            rec["so"].append(f"{so:.2f}")
            if k == 0:
                f["depth0"] = sum(v[2] for v in vs) / 3
    return data


def _crystal_polys(faces):
    data = _pose_points(faces)
    order = sorted(faces, key=lambda f: (f["tag"] != "core", f.get("depth0", 0.0)))
    dur = f"{CRYSTAL_LOOP_S}s"
    polys = []
    for f in order:
        rec = data[id(f)]
        if f["tag"] == "core":
            group = "core"
        else:
            group = "glass"
        polys.append(
            f'<polygon points="{rec["pts"][0]}" fill="{rec["fill"][0]}" fill-opacity="{rec["fo"][0]}" '
            f'stroke="{ICE}" stroke-opacity="{rec["so"][0]}" stroke-width="1" stroke-linejoin="round" data-g="{group}">'
            f'<animate attributeName="points" values="{";".join(rec["pts"])}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="fill" values="{";".join(rec["fill"])}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="fill-opacity" values="{";".join(rec["fo"])}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="stroke-opacity" values="{";".join(rec["so"])}" dur="{dur}" repeatCount="indefinite"/>'
            f'</polygon>')
    core = [p for p, f in zip(polys, order) if f["tag"] == "core"]
    glass = [p for p, f in zip(polys, order) if f["tag"] != "core"]
    core_group = ('<g filter="url(#cglow)"><animate attributeName="opacity" values="0.72;1;0.72" '
                  'dur="4s" repeatCount="indefinite"/>' + "\n".join(core) + "</g>")
    return core_group + "\n" + "\n".join(glass)


_CRYSTAL_CACHE = {}


def _crystal_inner():
    if "inner" not in _CRYSTAL_CACHE:
        _CRYSTAL_CACHE["inner"] = _crystal_polys(_scene())
    return _CRYSTAL_CACHE["inner"]


def crystal_defs():
    return ('<filter id="cglow" x="-50%" y="-50%" width="200%" height="200%">'
            '<feGaussianBlur stdDeviation="6" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')


def crystal_group(cx, cy, k):
    """The crystal placed with its centre at (cx, cy) on the page, scaled by k, with a gentle float."""
    tx, ty = cx - CRYSTAL_BOX / 2 * k, cy - CRYSTAL_BOX / 2 * k
    return (f'<g transform="translate({tx:.1f} {ty:.1f}) scale({k})">\n'
            '<g>'
            '<animateTransform attributeName="transform" type="translate" values="0 0;0 -10;0 0" '
            'keyTimes="0;0.5;1" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1" '
            'dur="6s" repeatCount="indefinite"/>\n'
            + _crystal_inner() +
            '\n</g></g>')



# ---------------------------------------------------------------- hero (animated)
HERO_W, HERO_H = 1280, 440
CRYSTAL_CX, CRYSTAL_CY, CRYSTAL_SCALE = 1040, 215, 1.2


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

    crystal_svg = crystal_group(CRYSTAL_CX, CRYSTAL_CY, CRYSTAL_SCALE)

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
    {crystal_defs()}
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

  <!-- 3D crystal: transparent glass facets, glowing core, gentle float -->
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
    c.para("4 Months (August 2026 – November 2026)", SMALL + 3, MUTED, gap=12)
    c.bullets([
        "Worked on backend development and software engineering tasks.",
        "Contributed to projects including Banya, Dr. Praveena Thalluru's Portfolio and Rental Space.",
    ])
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


PROJECT_GAP = 35  # spacing between project entries; tuned so both README columns end level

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
    with open(os.path.join(ASSETS, "crystal.svg"), "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                 'viewBox="0 0 400 400" width="400" height="400" role="img" aria-label="Holographic crystal">'
                 '<defs>' + crystal_defs() + '</defs>\n' + crystal_group(200, 200, 1.0) + '\n</svg>\n')
    print("crystal.svg written")
    for name, fn in CARDS.items():
        card, aria = fn()
        with open(os.path.join(ASSETS, f"{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(card.svg(aria))
        print(f"{name}.svg  {card.w}x{int(round(card.y + PAD - 10))}")


if __name__ == "__main__":
    main()
