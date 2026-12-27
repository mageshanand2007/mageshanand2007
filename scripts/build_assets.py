"""Build the README visual assets from assets/theme-reference.png.

Outputs:
  assets/github-banner.png     1280x400 banner with the profile photo inside the ring
  assets/bg/*.jpg              background crops (never stretched) for each card
  assets/*.svg                 text cards (850 viewBox); backgrounds and skill icons
                               are embedded, so the SVGs load nothing external

Run from the repo root:  python scripts/build_assets.py <avatar.jpg>
Requires network access to skillicons.dev to inline the skill icons.
"""
import base64
import itertools
import os
import re
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")
BG_DIR = os.path.join(ASSETS, "bg")
THEME = os.path.join(ASSETS, "theme-reference.png")
AVATAR = sys.argv[1] if len(sys.argv) > 1 else None

FONT_R = "C:/Windows/Fonts/segoeui.ttf"
FONT_B = "C:/Windows/Fonts/segoeuib.ttf"

ACCENT = "#2EE6C5"   # aqua ring colour from the theme
ACCENT2 = "#38BDF8"  # blue corner glow from the theme
TEXT = "#F0FFFB"
MUTED = "#A9E8DC"
OVERLAY = "#021417"
FAMILY = "Segoe UI, Helvetica Neue, Arial, sans-serif"

W = 850
PAD = 40
INNER = W - 2 * PAD          # 770 px usable width
BODY = 34                    # ~15.6 px when the card is shown at 390 px wide
SMALL = 30                   # labels and chips (~13.8 px at 390 px)
HEAD = 50
BIG = 76

# ------------------------------------------------------------------ theme + measuring
theme = Image.open(THEME).convert("RGB")
TW, TH = theme.size  # 2172 x 724

_font_cache = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_B if bold else FONT_R, size)
    return _font_cache[key]


def text_w(s, size=BODY, bold=False):
    return font(size, bold).getlength(s)


def wrap(s, max_w, size=BODY, bold=False):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        if text_w(trial, size, bold) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    for line in lines:
        if text_w(line, size, bold) > max_w:
            raise ValueError(f"single word too wide for {max_w}px: {line!r}")
    return lines


# ------------------------------------------------------------------ banner
def build_banner():
    scale = 1280 / TW
    big = theme.resize((1280, round(TH * scale)), Image.LANCZOS)
    top = (big.height - 400) // 2
    base = big.crop((0, top, 1280, top + 400)).convert("RGBA")

    # Ring fitted from the theme image: centre (171.1, 184.2), stroke radius ~73.4 (banner px)
    cx, cy = 171.1, 184.2
    photo_r = 66  # fills the ring; ~5 px gap to the inner edge of the stroke

    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    if AVATAR and os.path.exists(AVATAR):
        size = photo_r * 2
        av = Image.open(AVATAR).convert("RGB").resize((size * 4, size * 4), Image.LANCZOS)
        mask = Image.new("L", av.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, av.size[0] - 1, av.size[1] - 1), fill=255)
        av = av.resize((size, size), Image.LANCZOS)
        mask = mask.resize((size, size), Image.LANCZOS)
        layer.paste(av, (round(cx - photo_r), round(cy - photo_r)), mask)

    d = ImageDraw.Draw(layer)
    title = "MAGESH ANAND U"
    sub_lines = ["Full-Stack Developer | AI/ML Enthusiast", "Blockchain Explorer"]
    x = 300
    f_t = ImageFont.truetype(FONT_B, 84)
    f_s = ImageFont.truetype(FONT_R, 36)

    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((x, 136), title, font=f_t, fill=(46, 230, 197, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    base = Image.alpha_composite(base, glow)

    d.text((x, 136), title, font=f_t, fill=TEXT)
    d.rectangle((x, 244, x + 120, 247), fill=ACCENT)
    for i, line in enumerate(sub_lines):
        d.text((x, 262 + i * 40), line, font=f_s, fill=MUTED)
    out = Image.alpha_composite(base, layer).convert("RGB")
    out.save(os.path.join(ASSETS, "github-banner.png"), optimize=True)
    print("banner subtitle widths", [round(f_s.getlength(l)) for l in sub_lines], "max", 1280 - x - 40)


# ------------------------------------------------------------------ backgrounds
def crop_bg(name, H, x0, y0):
    """Crop a region of the theme with the card's exact aspect ratio (no stretch)."""
    sw = min(TW - x0, 1700)
    sh = sw * H / W
    if sh > TH - y0:
        sh = TH - y0
        sw = sh * W / H
    box = (round(x0), round(y0), round(x0 + sw), round(y0 + sh))
    img = theme.crop(box).resize((1020, round(1020 * H / W)), Image.LANCZOS)
    path = os.path.join(BG_DIR, f"{name}.jpg")
    img.save(path, quality=74, optimize=True, progressive=True)
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode()


# ------------------------------------------------------------------ icons
ICON_CACHE = {}


def skill_icon(icon_id, n):
    """Fetch a skillicons.dev icon and return inner SVG markup with unique ids."""
    if icon_id not in ICON_CACHE:
        url = f"https://skillicons.dev/icons?i={icon_id}&theme=dark"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            ICON_CACHE[icon_id] = r.read().decode("utf-8")
    svg = ICON_CACHE[icon_id]
    m = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S)
    if not m:
        raise ValueError(f"unexpected icon response for {icon_id}")
    inner = m.group(1)
    prefix = f"i{n}-"
    inner = re.sub(r'id="([^"]+)"', lambda mm: f'id="{prefix}{mm.group(1)}"', inner)
    inner = re.sub(r"url\(#([^)]+)\)", lambda mm: f"url(#{prefix}{mm.group(1)})", inner)
    inner = re.sub(r'href="#([^"]+)"', lambda mm: f'href="#{prefix}{mm.group(1)}"', inner)
    return inner


# ------------------------------------------------------------------ svg helpers
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t(x, y, s, size=BODY, fill=TEXT, bold=False, anchor="start", ls=None):
    weight = ' font-weight="700"' if bold else ""
    spacing = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}"'
            f'{weight}{spacing} text-anchor="{anchor}">{esc(s)}</text>')


def label(y, s):
    return t(PAD, y, s.upper(), size=SMALL, fill=ACCENT, bold=True, ls=3)


# ------------------------------------------------------------------ cards
def card(name, aria, builder, x0, y0):
    body, height = builder()
    H = int(round(height))
    b64 = crop_bg(name, H, x0, y0)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(aria)}">
  <defs>
    <clipPath id="clip-{name}"><rect width="{W}" height="{H}" rx="22"/></clipPath>
    <linearGradient id="edge-{name}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{ACCENT}"/>
      <stop offset="1" stop-color="{ACCENT2}"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#clip-{name})">
    <image x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="none" xlink:href="data:image/jpeg;base64,{b64}"/>
    <rect width="{W}" height="{H}" fill="{OVERLAY}" fill-opacity="0.74"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="url(#edge-{name})" stroke-opacity="0.7" stroke-width="2"/>
  <g font-family="{FAMILY}">
{body}
  </g>
</svg>
'''
    with open(os.path.join(ASSETS, f"{name}.svg"), "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"{name}.svg  {W}x{H}  {len(svg.encode()) / 1024:.0f} KB")


def intro():
    y = PAD + SMALL
    parts = [label(y, "Introduction")]
    y += 60
    parts.append(t(PAD, y, "Hi, I'm Magesh Anand U", size=HEAD, bold=True))
    y += 56
    for line in wrap("Computer Science Undergraduate | Full-Stack Developer | AI/ML Enthusiast | Blockchain Explorer", INNER, BODY):
        parts.append(t(PAD, y, line, size=BODY, fill=ACCENT))
        y += 46
    y += 14
    for line in wrap("I build scalable applications and explore how AI and Web3 can solve real problems, one commit at a time.", INNER, BODY):
        parts.append(t(PAD, y, line, size=BODY, fill=MUTED))
        y += 46
    return "\n".join(parts), y - 46 + PAD + 6


def achievements():
    y = PAD + SMALL
    parts = [label(y, "Achievements")]
    y += 70
    cols = [("500+", ["LeetCode", "problems solved"]),
            ("1750+", ["LeetCode", "contest rating"]),
            ("8.75", ["CGPA", "B.E. CSE"])]
    col_w = INNER / 3
    for i, (num, lab) in enumerate(cols):
        cx = round(PAD + col_w * i + col_w / 2, 1)
        parts.append(t(cx, y + 56, num, size=BIG, fill=ACCENT, bold=True, anchor="middle"))
        for j, line in enumerate(lab):
            if text_w(line, SMALL) > col_w - 16:
                raise ValueError(f"achievement label too wide: {line}")
            parts.append(t(cx, y + 118 + j * 42, line, size=SMALL, fill=TEXT, anchor="middle"))
    yy = y + 118 + 42 * (len(cols[0][1]) - 1)
    return "\n".join(parts), yy + PAD


def about():
    y = PAD + SMALL
    parts = [label(y, "About")]
    y += 62
    items = [
        "CSE undergraduate at Chennai Institute of Technology",
        "Full-stack development and software engineering",
        "AI, machine learning and Generative AI",
        "Blockchain and Web3",
        "Data structures and algorithms in C++",
        "Open source contributions and hackathons",
        "Building scalable, real-world applications",
    ]
    for it in items:
        lines = wrap(it, INNER - 44, BODY)
        parts.append(t(PAD, y, "\u25B8", size=BODY, fill=ACCENT))
        for line in lines:
            parts.append(t(PAD + 44, y, line, size=BODY, fill=TEXT))
            y += 46
        y += 12
    return "\n".join(parts), y - 12 + PAD - 6


# (group, [(skill name, skillicons id or None)])
SKILLS = [
    ("Languages", [("C++", "cpp"), ("Java", "java"), ("JavaScript", "js"), ("Python", "python"),
                   ("SQL", None), ("Solidity", "solidity")]),
    ("Frontend", [("React.js", "react"), ("HTML5", "html"), ("CSS3", "css"),
                  ("Tailwind CSS", "tailwind"), ("Vite", "vite")]),
    ("Backend", [("Node.js", "nodejs"), ("Express.js", "express"), ("Flask", "flask"),
                 ("REST APIs", None)]),
    ("Databases", [("PostgreSQL", "postgresql"), ("Supabase", "supabase"), ("Firebase", "firebase"),
                   ("MongoDB", "mongodb"), ("SQLite", "sqlite")]),
    ("AI/ML", [("OpenAI", None), ("Google Gemini", None), ("Groq", None), ("Anthropic Claude", None),
               ("Machine Learning", None), ("LLMs", None), ("AI Agents", None)]),
    ("Blockchain", [("Solidity", "solidity"), ("Ethereum", None), ("Tezos", None),
                    ("Smart Contracts", None)]),
    ("Tools", [("Git", "git"), ("GitHub", "github"), ("VS Code", "vscode"), ("Postman", "postman"),
               ("Docker", "docker"), ("npm", "npm"), ("pnpm", "pnpm"), ("Render", None)]),
]

CHIP_H = 56
ICON = 36
CHIP_GAP = 12
CHIP_PAD = 20
CHIP_ICON_GAP = 10


def chip_width(name, has_icon):
    return text_w(name, SMALL) + CHIP_PAD * 2 + ((ICON + CHIP_ICON_GAP) if has_icon else 0)


def balanced_rows(items, avail, min_per_row=2):
    """Split chips into the fewest rows that fit, with rows of similar width.
    Rows get at least `min_per_row` chips when the count allows it."""
    widths = [chip_width(name, icon is not None) for name, icon in items]
    n = len(items)
    for k in range(1, n + 1):
        best = None
        for cuts in itertools.combinations(range(1, n), k - 1):
            bounds = [0, *cuts, n]
            rows = [list(range(bounds[i], bounds[i + 1])) for i in range(k)]
            row_w = [sum(widths[j] for j in r) + CHIP_GAP * (len(r) - 1) for r in rows]
            if max(row_w) > avail:
                continue
            if k > 1 and min(len(r) for r in rows) < min_per_row:
                continue
            score = max(row_w) - min(row_w)
            if best is None or score < best[0]:
                best = (score, rows)
        if best:
            return [[items[j] for j in r] for r in best[1]]
    raise ValueError("chips do not fit")


def skills():
    y = PAD + SMALL
    parts = [label(y, "Technical Skills")]
    y += 44
    avail = INNER
    row_step = CHIP_H + 14
    icon_n = 0
    for group, items in SKILLS:
        try:
            rows = balanced_rows(items, avail, min_per_row=2)
        except ValueError:
            rows = balanced_rows(items, avail, min_per_row=1)
            print(f"note: {group} has a single-chip row (no 2-chip split fits)")
        parts.append(t(PAD, y + 26, group, size=SMALL, fill=ACCENT, bold=True))
        row_y = y + 44
        for row in rows:
            x = PAD
            for name, icon in row:
                w = chip_width(name, icon is not None)
                parts.append(f'<rect x="{x:.1f}" y="{row_y}" width="{w:.1f}" height="{CHIP_H}" rx="{CHIP_H // 2}" '
                             f'fill="#0B3B3B" fill-opacity="0.85" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.5"/>')
                text_x = x + CHIP_PAD
                if icon:
                    icon_n += 1
                    inner = skill_icon(icon, icon_n)
                    parts.append(f'<svg x="{x + CHIP_PAD:.1f}" y="{row_y + (CHIP_H - ICON) / 2}" width="{ICON}" height="{ICON}" viewBox="0 0 256 256">{inner}</svg>')
                    text_x = x + CHIP_PAD + ICON + CHIP_ICON_GAP
                parts.append(t(round(text_x, 1), round(row_y + CHIP_H / 2 + SMALL * 0.36, 1), name, size=SMALL, fill=TEXT))
                x += w + CHIP_GAP
            row_y += row_step
        y = row_y - row_step + CHIP_H + 30
    return "\n".join(parts), y + PAD - 30


def education():
    y = PAD + SMALL
    parts = [label(y, "Education")]
    y += 60
    for line in wrap("B.E. Computer Science and Engineering", INNER, HEAD - 4, bold=True):
        parts.append(t(PAD, y, line, size=HEAD - 4, bold=True))
        y += 56
    for line in wrap("Chennai Institute of Technology, Chennai", INNER, BODY):
        parts.append(t(PAD, y, line, size=BODY, fill=MUTED))
        y += 46
    y += 10
    chip = "CGPA: 8.75"
    parts.append(f'<rect x="{PAD}" y="{y}" width="{chip_width(chip, False) + 16:.1f}" height="{CHIP_H}" rx="{CHIP_H // 2}" '
                 f'fill="#0B3B3B" fill-opacity="0.85" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.5"/>')
    parts.append(t(PAD + 24, round(y + CHIP_H / 2 + SMALL * 0.36, 1), chip, size=SMALL, fill=TEXT, bold=True))
    return "\n".join(parts), y + CHIP_H + PAD


def exploring():
    y = PAD + SMALL
    parts = [label(y, "Currently Exploring")]
    y += 62
    items = [
        "Advanced Machine Learning",
        "AI Agents and Multi-Agent Systems",
        "Retrieval-Augmented Generation (RAG)",
        "Advanced Data Structures and Algorithms",
        "Scalable Backend Architecture",
        "Blockchain and Web3 Development",
    ]
    for it in items:
        lines = wrap(it, INNER - 44, BODY)
        parts.append(f'<circle cx="{PAD + 8}" cy="{y - 11}" r="7" fill="{ACCENT}"/>')
        for line in lines:
            parts.append(t(PAD + 44, y, line, size=BODY, fill=TEXT))
            y += 46
        y += 12
    return "\n".join(parts), y - 12 + PAD - 6


def connect():
    y = PAD + SMALL
    parts = [label(y, "Let's Connect")]
    y += 60
    for line in wrap("Always open to learning, collaborating on interesting projects, "
                     "contributing to open source, and connecting with developers.", INNER, BODY):
        parts.append(t(PAD, y, line, size=BODY, fill=MUTED))
        y += 46
    return "\n".join(parts), y - 46 + PAD + 6


def footer():
    y = 70
    text = "Building. Learning. Innovating."
    if text_w(text, 44, bold=True) > INNER:
        raise ValueError("footer text too wide")
    parts = [t(W / 2, y, text, size=44, fill=TEXT, bold=True, anchor="middle")]
    parts.append(f'<rect x="{W / 2 - 60}" y="{y + 20}" width="120" height="4" rx="2" fill="{ACCENT}"/>')
    return "\n".join(parts), y + 20 + 4 + 40


# Heights of the GitHub stats backgrounds. scripts/generate-stats.mjs uses the same values.
STATS_BG = [
    ("stats-profile", 420, 1000, 0),
    ("stats-streak", 260, 560, 420),
    ("stats-langs", 500, 1200, 120),
    ("stats-contrib", 260, 520, 200),
]


def main():
    os.makedirs(BG_DIR, exist_ok=True)
    build_banner()
    # (name, aria label, builder, crop x0, crop y0). x0 >= 480 keeps the profile ring out of the cards.
    specs = [
        ("intro", "Introduction", intro, 1000, 40),
        ("achievements", "Achievements", achievements, 520, 260),
        ("about", "About", about, 1100, 0),
        ("skills", "Technical skills", skills, 480, 200),
        ("education", "Education", education, 1500, 300),
        ("exploring", "Currently exploring", exploring, 620, 120),
        ("connect", "Connect", connect, 1300, 380),
        ("footer", "Footer", footer, 560, 0),
    ]
    for name, aria, fn, x0, y0 in specs:
        card(name, aria, fn, x0, y0)
    for name, H, x0, y0 in STATS_BG:
        crop_bg(name, H, x0, y0)
        print(f"{name} background ready ({H} px tall)")


if __name__ == "__main__":
    main()
