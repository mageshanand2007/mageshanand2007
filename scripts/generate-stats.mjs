// Generates the GitHub statistics cards for the profile README.
//
// Writes assets/stats-profile.svg, assets/stats-streak.svg, assets/stats-langs.svg
// and assets/stats-contrib.svg. Each card embeds its background (assets/bg/*.jpg)
// as base64 so the SVG needs no external images, fonts or scripts.
//
// Data sources (no third-party stats service):
//   - api.github.com REST API (profile, owned non-fork repos, repo languages)
//   - github.com/users/<login>/contributions (public contribution calendar)
// Set GITHUB_TOKEN to raise the API rate limit (the GitHub Action does this).
// The script exits non-zero if any source fails, so the Action run shows the failure.

import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const ASSETS = join(ROOT, "assets");
const LOGIN = "mageshanand2007";
const TOKEN = process.env.GITHUB_TOKEN;
const API_HEADERS = {
  "User-Agent": "profile-readme-stats",
  Accept: "application/vnd.github+json",
  ...(TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {}),
};

// Card heights must match the backgrounds made by scripts/build_assets.py
const CARD_H = { profile: 420, streak: 260, langs: 500, contrib: 260 };

const W = 850;
const PAD = 40;
const ACCENT = "#2EE6C5";
const ACCENT2 = "#38BDF8";
const TEXT = "#F0FFFB";
const MUTED = "#A9E8DC";
const FAMILY = "Segoe UI, Helvetica Neue, Arial, sans-serif";

// GitHub language colours (linguist) for the languages used in these repos.
const LANG_COLORS = {
  "C++": "#f34b7d", C: "#555555", Java: "#b07219", JavaScript: "#f1e05a",
  TypeScript: "#3178c6", Python: "#3572A5", Solidity: "#AA6746", HTML: "#e34c26",
  CSS: "#563d7c", Shell: "#89e051", "Jupyter Notebook": "#DA5B0B", Go: "#00ADD8",
  Rust: "#dea584", Vue: "#41b883", Svelte: "#ff3e00", PowerShell: "#012456",
  Dockerfile: "#384d54", Dart: "#00B4AB", Kotlin: "#A97BFF", Swift: "#F05138",
};
const FALLBACK_COLORS = [ACCENT, ACCENT2, "#A7F3D0", "#7DD3FC", "#5EEAD4", "#67E8F9"];

function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

async function getJson(url) {
  const res = await fetch(url, { headers: API_HEADERS });
  if (!res.ok) throw new Error(`GET ${url} failed with ${res.status}`);
  return res.json();
}

async function getText(url) {
  const res = await fetch(url, { headers: { "User-Agent": "profile-readme-stats" } });
  if (!res.ok) throw new Error(`GET ${url} failed with ${res.status}`);
  return res.text();
}

async function fetchRepos() {
  const repos = [];
  for (let page = 1; ; page++) {
    const batch = await getJson(
      `https://api.github.com/users/${LOGIN}/repos?per_page=100&type=owner&page=${page}`
    );
    repos.push(...batch);
    if (batch.length < 100) break;
  }
  return repos.filter((r) => !r.fork);
}

async function fetchLanguages(repos) {
  const totals = new Map();
  for (const repo of repos) {
    const langs = await getJson(repo.languages_url);
    for (const [name, bytes] of Object.entries(langs)) {
      totals.set(name, (totals.get(name) || 0) + bytes);
    }
  }
  return [...totals.entries()].sort((a, b) => b[1] - a[1]);
}

// Parses the public contribution calendar: one <td> per day with data-date and data-level (0-4).
function parseCalendar(html) {
  const days = [];
  for (const tag of html.match(/<td[^>]*>/g) || []) {
    const date = tag.match(/data-date="(\d{4}-\d{2}-\d{2})"/);
    const level = tag.match(/data-level="(\d)"/);
    if (date && level) days.push({ date: date[1], level: Number(level[1]) });
  }
  days.sort((a, b) => (a.date < b.date ? -1 : 1));
  const total = html.match(/([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year/i);
  return { days, totalLastYear: total ? Number(total[1].replace(/,/g, "")) : null };
}

function streaks(days) {
  let longest = 0;
  let run = 0;
  for (const d of days) {
    run = d.level > 0 ? run + 1 : 0;
    longest = Math.max(longest, run);
  }
  // Current streak counts back from today; if today has no contributions yet, start at yesterday.
  let current = 0;
  for (let i = days.length - 1; i >= 0; i--) {
    if (days[i].level > 0) current++;
    else if (i === days.length - 1) continue;
    else break;
  }
  return { current, longest };
}

// ---------------------------------------------------------------- svg helpers
function cardOpen(name, H, label) {
  const bg = readFileSync(join(ASSETS, "bg", `${name}.jpg`)).toString("base64");
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(label)}">
  <defs>
    <clipPath id="clip-${name}"><rect width="${W}" height="${H}" rx="22"/></clipPath>
    <linearGradient id="edge-${name}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="${ACCENT}"/>
      <stop offset="1" stop-color="${ACCENT2}"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#clip-${name})">
    <image x="0" y="0" width="${W}" height="${H}" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,${bg}"/>
    <rect width="${W}" height="${H}" fill="#021417" fill-opacity="0.74"/>
  </g>
  <rect x="1" y="1" width="${W - 2}" height="${H - 2}" rx="22" fill="none" stroke="url(#edge-${name})" stroke-opacity="0.7" stroke-width="2"/>
  <g font-family="${FAMILY}">`;
}

const cardClose = "  </g>\n</svg>\n";

function t(x, y, s, { size = 26, fill = TEXT, bold = false, anchor = "start", ls } = {}) {
  return `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}"${bold ? ' font-weight="700"' : ""}${ls ? ` letter-spacing="${ls}"` : ""} text-anchor="${anchor}">${esc(s)}</text>`;
}

function label(s) {
  return t(PAD, PAD + 30, s.toUpperCase(), { size: 30, fill: ACCENT, bold: true, ls: 3 });
}

function writeCard(name, body, H, label_) {
  const svg = cardOpen(name, H, label_) + "\n" + body + "\n" + cardClose;
  writeFileSync(join(ASSETS, `${name}.svg`), svg, "utf8");
  console.log(`${name}.svg written (${Math.round(Buffer.byteLength(svg) / 1024)} KB)`);
}

function tile(x, y, w, h, value, caption) {
  return [
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="16" fill="#021417" fill-opacity="0.55" stroke="${ACCENT}" stroke-opacity="0.35" stroke-width="1.5"/>`,
    t(x + w / 2, y + 60, value, { size: 64, fill: ACCENT, bold: true, anchor: "middle" }),
    t(x + w / 2, y + 104, caption, { size: 28, fill: TEXT, anchor: "middle" }),
  ].join("\n");
}

// ---------------------------------------------------------------- cards
function profileCard({ followers, publicRepos, stars, contributions }) {
  const body = [
    label("GitHub Statistics"),
    t(PAD, 106, `@${LOGIN}`, { size: 30, fill: MUTED }),
    tile(PAD, 140, 375, 120, String(publicRepos), "Public repositories"),
    tile(PAD + 395, 140, 375, 120, String(followers), "Followers"),
    tile(PAD, 280, 375, 120, String(stars), "Stars earned"),
    tile(PAD + 395, 280, 375, 120, contributions == null ? "-" : contributions.toLocaleString("en-US"), "Contributions, last year"),
  ].join("\n");
  writeCard("stats-profile", body, CARD_H.profile, "GitHub profile statistics");
}

function streakCard({ current, longest, total }) {
  const cols = [
    [String(current), ["Current", "streak (days)"]],
    [String(longest), ["Longest", "streak (days)"]],
    [total == null ? "-" : total.toLocaleString("en-US"), ["Contributions", "last year"]],
  ];
  const colW = (W - 2 * PAD) / 3;
  const body = [
    label("Contribution Streak"),
    ...cols.map(([v, c], i) => {
      const cx = PAD + colW * i + colW / 2;
      return [
        t(cx, 150, v, { size: 64, fill: ACCENT, bold: true, anchor: "middle" }),
        t(cx, 196, c[0], { size: 28, fill: TEXT, anchor: "middle" }),
        t(cx, 232, c[1], { size: 28, fill: TEXT, anchor: "middle" }),
      ].join("\n");
    }),
  ].join("\n");
  writeCard("stats-streak", body, CARD_H.streak, "GitHub contribution streak");
}

function langsCard(langs) {
  const total = langs.reduce((s, [, b]) => s + b, 0) || 1;
  const top = langs.slice(0, 6);
  const rows = top.map(([name, bytes], i) => {
    const pct = (bytes / total) * 100;
    const color = LANG_COLORS[name] || FALLBACK_COLORS[i % FALLBACK_COLORS.length];
    const y = 130 + i * 62;
    const barW = Math.max(6, ((W - 2 * PAD) * pct) / 100);
    return [
      `<circle cx="${PAD + 8}" cy="${y - 9}" r="8" fill="${color}"/>`,
      t(PAD + 30, y, name, { size: 30, fill: TEXT, bold: true }),
      t(W - PAD, y, `${pct.toFixed(1)}%`, { size: 28, fill: MUTED, anchor: "end" }),
      `<rect x="${PAD}" y="${y + 16}" width="${W - 2 * PAD}" height="12" rx="6" fill="#0B3B3B" fill-opacity="0.9"/>`,
      `<rect x="${PAD}" y="${y + 16}" width="${barW.toFixed(1)}" height="12" rx="6" fill="${color}"/>`,
    ].join("\n");
  });
  const body = [label("Top Languages"), ...rows].join("\n");
  writeCard("stats-langs", body, CARD_H.langs, "Most used languages on GitHub");
}

const LEVEL_COLORS = ["#0C2A2D", "#0F5F5A", "#14958A", "#2EE6C5", "#B6FFF1"];

function contribCard(days) {
  const cell = 11;
  const gap = 3;
  const start = days.length ? new Date(days[0].date + "T00:00:00Z") : new Date();
  const lead = start.getUTCDay(); // calendar columns start on Sunday
  const gridW = 53 * (cell + gap) - gap;
  const x0 = (W - gridW) / 2;
  const y0 = 110;
  const rects = days.map((d, i) => {
    const idx = i + lead;
    const col = Math.floor(idx / 7);
    const row = idx % 7;
    return `<rect x="${(x0 + col * (cell + gap)).toFixed(1)}" y="${y0 + row * (cell + gap)}" width="${cell}" height="${cell}" rx="2" fill="${LEVEL_COLORS[d.level]}"/>`;
  });
  const legend = [
    t(x0, 236, "Less", { size: 26, fill: MUTED }),
    ...LEVEL_COLORS.map((c, i) => `<rect x="${x0 + 62 + i * 24}" y="218" width="18" height="18" rx="3" fill="${c}"/>`),
    t(x0 + 62 + 5 * 24 + 8, 236, "More", { size: 26, fill: MUTED }),
  ].join("\n");
  const body = [label("Contribution Graph"), ...rects, legend].join("\n");
  writeCard("stats-contrib", body, CARD_H.contrib, "GitHub contribution graph for the last year");
}

// ---------------------------------------------------------------- main
const repos = await fetchRepos();
const user = await getJson(`https://api.github.com/users/${LOGIN}`);
const stars = repos.reduce((s, r) => s + r.stargazers_count, 0);
const langs = await fetchLanguages(repos);
const calendar = parseCalendar(await getText(`https://github.com/users/${LOGIN}/contributions`));
if (calendar.days.length < 300) {
  throw new Error(`contribution calendar looks incomplete (${calendar.days.length} days)`);
}
const { current, longest } = streaks(calendar.days);

profileCard({
  followers: user.followers,
  publicRepos: user.public_repos,
  stars,
  contributions: calendar.totalLastYear,
});
streakCard({ current, longest, total: calendar.totalLastYear });
langsCard(langs);
contribCard(calendar.days);
console.log(`repos=${repos.length} stars=${stars} languages=${langs.length} days=${calendar.days.length} current=${current} longest=${longest}`);
