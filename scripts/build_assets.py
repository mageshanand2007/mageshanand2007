"""Build the README visual assets from assets/theme-reference.png.

Outputs:
  assets/github-banner.png     1280x400 banner with the profile photo in the ring
  assets/bg/*.jpg              background crops (never stretched) for each card
  assets/*.svg                 text cards (850 viewBox), background embedded as base64

Run from the repo root:  python scripts/build_assets.py <avatar.jpg>
"""
import base64
import io
import itertools
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")
BG_DIR = os.path.join(ASSETS, "bg")
THEME = os.path.join(ASSETS, "theme-reference.png")
AVATAR = sys.argv[1] if len(sys.argv) > 1 else None

FONT_R = "C:/Windows/Fonts/segoeui.ttf"
FONT_B = "C:/Windows/Fonts/segoeuib.ttf"

# Palette taken from the theme image
ACCENT = "#2EE6C5"   # aqua ring colour
ACCENT2 = "#38BDF8"  # blue corner glow
TEXT = "#F0FFFB"
MUTED = "#A9E8DC"
OVERLAY = "#021417"
FAMILY = "Segoe UI, Helvetica Neue, Arial, sans-serif"

W = 850
PAD = 40
BODY = 26
SMALL = 24
HEAD = 40
BIG = 72

theme = Image.open(THEME).convert("RGB")
TW, TH = theme.size  # 2172 x 724

# ---------------------------------------------------------------- measuring
_font_cache = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_B if bold else FONT_R, size)
    return _font_cache[key]


def text_w(s, size=BODY, bold=False):
    return font(size, bold).getlength(s)


# ---------------------------------------------------------------- banner
def build_banner():
    scale = 1280 / TW
    big = theme.resize((1280, round(TH * scale)), Image.LANCZOS)
    top = (big.height - 400) // 2
    base = big.crop((0, top, 1280, top + 400)).convert("RGBA")

    # Ring centre in theme coordinates is (291, 335), radius ~124 (measured)
    cx, cy = 291 * scale, 335 * scale - top
    photo_r = 62  # inside the ring line (~73px) with a visible gap

    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    if AVATAR and os.path.exists(AVATAR):
        av = Image.open(AVATAR).convert("RGB").resize((photo_r * 2 * 4,) * 2, Image.LANCZOS)
        mask = Image.new("L", av.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, av.size[0] - 1, av.size[1] - 1), fill=255)
        av = av.resize((photo_r * 2, photo_r * 2), Image.LANCZOS)
        mask = mask.resize((photo_r * 2, photo_r * 2), Image.LANCZOS)
        layer.paste(av, (round(cx - photo_r), round(cy - photo_r)), mask)

    d = ImageDraw.Draw(layer)
    title = "MAGESH ANAND U"
    sub = "Full-Stack Developer | AI/ML Enthusiast | Blockchain Explorer"
    x = 300
    f_t = ImageFont.truetype(FONT_B, 84)
    f_s = ImageFont.truetype(FONT_R, 30)

    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((x, 150), title, font=f_t, fill=(46, 230, 197, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    base = Image.alpha_composite(base, glow)

    d.text((x, 150), title, font=f_t, fill=TEXT)
    d.rectangle((x, 258, x + 120, 261), fill=ACCENT)
    d.text((x, 280), sub, font=f_s, fill=MUTED)
    out = Image.alpha_composite(base, layer).convert("RGB")
    out.save(os.path.join(ASSETS, "github-banner.png"), optimize=True)
    print("banner width check", f_s.getlength(sub), "max", 1280 - x - 40)


# ---------------------------------------------------------------- backgrounds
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


# ---------------------------------------------------------------- svg helpers
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t(x, y, s, size=BODY, fill=TEXT, bold=False, anchor="start", ls=None):
    weight = ' font-weight="700"' if bold else ""
    spacing = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}"'
            f'{weight}{spacing} text-anchor="{anchor}">{esc(s)}</text>')


def label(y, s):
    return t(PAD, y, s.upper(), size=SMALL, fill=ACCENT, bold=True, ls=3)


def chip_row(x0, y, items, max_x, size=SMALL, h=44, gap=12, pad=18, fill="#0B3B3B", stroke=ACCENT):
    """Lay out chips left-to-right, wrapping; returns (svg, last_baseline_y)."""
    out = []
    x, row_y = x0, y
    for s in items:
        w = text_w(s, size) + pad * 2
        if x + w > max_x and x > x0:
            x = x0
            row_y += h + 12
        out.append(f'<rect x="{x:.1f}" y="{row_y}" width="{w:.1f}" height="{h}" rx="{h // 2}" '
                   f'fill="{fill}" fill-opacity="0.85" stroke="{stroke}" stroke-opacity="0.55" stroke-width="1.5"/>')
        out.append(t(round(x + w / 2, 1), row_y + h / 2 + size * 0.36, s, size=size, fill=TEXT, anchor="middle"))
        x += w + gap
    return "".join(out), row_y + h


def wrap(s, max_w, size=BODY, bold=False):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        if text_w(trial, size, bold) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- cards
CARDS = []  # (name, label, build_fn, (x0, y0))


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
    size_kb = len(svg.encode()) / 1024
    print(f"{name}.svg  {W}x{H}  {size_kb:.0f} KB")


def intro():
    y = PAD + SMALL
    parts = [label(y, "Introduction")]
    y += 46
    parts.append(t(PAD, y, "Hi, I'm Magesh Anand U", size=HEAD, bold=True))
    y += 44
    parts.append(t(PAD, y, "Computer Science Undergraduate | Full-Stack Developer", size=BODY, fill=ACCENT))
    y += 38
    parts.append(t(PAD, y, "AI/ML Enthusiast | Blockchain Explorer", size=BODY, fill=ACCENT))
    y += 52
    for line in ["I build scalable applications and explore how AI and Web3",
                 "can solve real problems, one commit at a time."]:
        parts.append(t(PAD, y, line, size=BODY, fill=MUTED))
        y += 38
    return "\n".join(parts), y - 38 + PAD + 14


def achievements():
    y = PAD + SMALL
    parts = [label(y, "Achievements")]
    y += 60
    cols = [("500+", ["LeetCode problems", "solved"]),
            ("1750+", ["LeetCode contest", "rating"]),
            ("8.75", ["CGPA", "B.E. CSE"])]
    col_w = (W - 2 * PAD) / 3
    for i, (num, lab) in enumerate(cols):
        cx = PAD + col_w * i + col_w / 2
        parts.append(t(round(cx, 1), y + 40, num, size=BIG, fill=ACCENT, bold=True, anchor="middle"))
        for j, line in enumerate(lab):
            parts.append(t(round(cx, 1), y + 98 + j * 34, line, size=SMALL, fill=TEXT, anchor="middle"))
    yy = y + 98 + 34 * (len(cols[0][1]) - 1)
    return "\n".join(parts), yy + PAD + 4


def about():
    y = PAD + SMALL
    parts = [label(y, "About")]
    y += 56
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
        parts.append(t(PAD, y, "\u25B8", size=BODY, fill=ACCENT))
        parts.append(t(PAD + 34, y, it, size=BODY, fill=TEXT))
        y += 44
    return "\n".join(parts), y - 44 + PAD + 10


SKILLS = [
    ("Languages", ["C++", "Java", "JavaScript", "Python", "SQL", "Solidity"]),
    ("Frontend", ["React.js", "HTML5", "CSS3", "Tailwind CSS", "Vite"]),
    ("Backend", ["Node.js", "Express.js", "REST APIs"]),
    ("Databases", ["PostgreSQL", "Supabase", "Firebase", "MongoDB", "SQLite"]),
    ("AI/ML", ["OpenAI", "Google Gemini", "Groq", "Anthropic Claude", "Machine Learning", "LLMs", "AI Agents"]),
    ("Blockchain", ["Solidity", "Ethereum", "Tezos", "Smart Contracts"]),
    ("Tools", ["Git", "GitHub", "VS Code", "Postman", "npm", "pnpm", "Render"]),
]


def balanced_rows(items, size=SMALL, avail=0, gap=12, pad=18):
    """Split chips into the fewest rows that fit, with rows of similar width
    and at least two chips per row (when there are four or more chips)."""
    widths = [text_w(s, size) + pad * 2 for s in items]
    n = len(items)
    for k in range(1, n + 1):
        best = None
        for cuts in itertools.combinations(range(1, n), k - 1):
            bounds = [0, *cuts, n]
            rows = [list(range(bounds[i], bounds[i + 1])) for i in range(k)]
            widths_row = [sum(widths[j] for j in r) + gap * (len(r) - 1) for r in rows]
            if max(widths_row) > avail:
                continue
            if n >= 4 and k > 1 and min(len(r) for r in rows) < 2:
                continue
            score = max(widths_row) - min(widths_row)
            if best is None or score < best[0]:
                best = (score, rows)
        if best:
            return [[items[j] for j in r] for r in best[1]]
    raise ValueError("chips do not fit")


def skills():
    y = PAD + SMALL
    parts = [label(y, "Technical Skills")]
    y += 30
    label_w = 200
    chip_x = PAD + label_w
    avail = W - PAD - chip_x
    chip_h, row_step, gap = 44, 56, 12
    for group, items in SKILLS:
        rows = balanced_rows(items, SMALL, avail, gap=gap)
        first_baseline = y + 52
        parts.append(t(PAD, first_baseline, group, size=BODY, fill=ACCENT, bold=True))
        row_y = first_baseline - SMALL * 0.36 - chip_h / 2 - 2
        for row in rows:
            x = chip_x
            for s in row:
                w = text_w(s, SMALL) + 36
                parts.append(f'<rect x="{x:.1f}" y="{row_y:.1f}" width="{w:.1f}" height="{chip_h}" rx="{chip_h // 2}" '
                             f'fill="#0B3B3B" fill-opacity="0.85" stroke="{ACCENT}" stroke-opacity="0.55" stroke-width="1.5"/>')
                parts.append(t(round(x + w / 2, 1), round(row_y + chip_h / 2 + SMALL * 0.36, 1), s,
                               size=SMALL, fill=TEXT, anchor="middle"))
                x += w + gap
            row_y += row_step
        y = row_y - row_step + chip_h + 26
    return "\n".join(parts), y + PAD - 26


def education():
    y = PAD + SMALL
    parts = [label(y, "Education")]
    y += 56
    parts.append(t(PAD, y, "B.E. Computer Science and Engineering", size=HEAD - 4, bold=True))
    y += 44
    parts.append(t(PAD, y, "Chennai Institute of Technology, Chennai", size=BODY, fill=MUTED))
    y += 50
    svg, last = chip_row(PAD, y - 30, ["CGPA: 8.75"], W - PAD, size=SMALL, h=48, pad=22)
    parts.append(svg)
    return "\n".join(parts), last + PAD


def exploring():
    y = PAD + SMALL
    parts = [label(y, "Currently Exploring")]
    y += 56
    items = [
        "Advanced Machine Learning",
        "AI Agents and Multi-Agent Systems",
        "Retrieval-Augmented Generation (RAG)",
        "Advanced Data Structures and Algorithms",
        "Scalable Backend Architecture",
        "Blockchain and Web3 Development",
    ]
    for it in items:
        parts.append(f'<circle cx="{PAD + 8}" cy="{y - 9}" r="6" fill="{ACCENT}"/>')
        parts.append(t(PAD + 34, y, it, size=BODY, fill=TEXT))
        y += 44
    return "\n".join(parts), y - 44 + PAD + 10


def connect():
    y = PAD + SMALL
    parts = [label(y, "Let's Connect")]
    y += 52
    for line in wrap("Always open to learning, collaborating on interesting projects, "
                     "contributing to open source, and connecting with developers.", W - 2 * PAD):
        parts.append(t(PAD, y, line, size=BODY, fill=MUTED))
        y += 38
    return "\n".join(parts), y - 38 + PAD + 4


def footer():
    y = 64
    parts = [t(W / 2, y, "Building. Learning. Innovating.", size=HEAD, fill=TEXT, bold=True, anchor="middle")]
    parts.append(f'<rect x="{W / 2 - 60}" y="{y + 18}" width="120" height="4" rx="2" fill="{ACCENT}"/>')
    return "\n".join(parts), y + 18 + 4 + 40


def main():
    os.makedirs(BG_DIR, exist_ok=True)
    build_banner()
    # (name, aria label, builder, crop x0, crop y0) - x0 >= 480 keeps the profile ring out of the cards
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

    # Backgrounds for the GitHub stats cards, which scripts/generate-stats.mjs fills in.
    # Heights must match STATS_H in that script.
    stats_bg = [
        ("stats-profile", 420, 1000, 0),
        ("stats-streak", 250, 560, 420),
        ("stats-langs", 480, 1200, 120),
        ("stats-contrib", 260, 520, 200),
    ]
    for name, H, x0, y0 in stats_bg:
        crop_bg(name, H, x0, y0)
        print(f"{name} background ready ({H} px tall)")


if __name__ == "__main__":
    main()
