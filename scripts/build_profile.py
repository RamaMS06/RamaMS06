"""Build every image on the profile README, and refresh its live sections.

Outputs (light + dark for each, from GitHub's Primer tokens):
  assets/header-{theme}.svg        animated header with the real contribution graph
  assets/cards/{slug}-{theme}.svg  one clickable card per project
  assets/work/{slug}-{theme}.svg   one card per work project
  assets/experience-{theme}.svg    headline numbers and the timeline of roles
  assets/stack-{theme}.svg         most used languages (live) and the tech stack
  assets/social/{name}.svg         one button per social link, icon on the left (same
                                   file on both themes); new: download-cv.svg, the green
                                   primary button for the CV
  assets/pub/{package}-{theme}.svg new: version, pub points and likes of each pub.dev
                                   package (live), shown under its phone
and rewrites the <!-- writing:start --> ... <!-- writing:end --> block in README.md.
The animated showcase (phones, walkthrough) is built by build_showcase.py.

Text is shaped with HarfBuzz and turned into outlines with fontTools, so the SVGs
need no web font when GitHub serves them as <img>.

Usage: python scripts/build_profile.py --fonts <dir with MonaSans-Regular/SemiBold.ttf>
Set GITHUB_TOKEN to read contributions through the GraphQL API; without it the
public contributions page is read instead.
"""
from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
LOGIN = "RamaMS06"
MEDIUM_FEED = "https://medium.com/feed/@ramamuhammads08"
# Repos left out of "Now" and of the language bar: this profile repo, and the old
# pages site (an exported site, all HTML).
NOT_NOW = {"RamaMS06", "ramams06.github.io"}
FALLBACK_NOW = "Building design systems and AI agents"
# Availability line in the header: a pill, then what and where
OPEN_TO = ("Open to work", "Senior Mobile & AI Engineer roles · Remote or Bandung · UTC+7")
SUCCESS_MUTED = {"light": "#dafbe1", "dark": "#2ea04326"}   # Primer bgColor-success-muted

# Primer functional tokens, @primer/primitives 11.10.1
TOKENS = {
    "light": {
        "bg": "#ffffff", "border": "#d1d9e0", "fg": "#1f2328", "muted": "#59636e",
        "accent": "#0969da", "success": "#1a7f37",
        "subtle": "#f6f8fa", "accentSubtle": "#ddf4ff", "neutral": "#818b98",
        "cells": ["#eff2f5", "#aceebb", "#4ac26b", "#2da44e", "#116329"],
        "cellBorder": "#1f23280d",
    },
    "dark": {
        "bg": "#0d1117", "border": "#3d444d", "fg": "#f0f6fc", "muted": "#9198a1",
        "accent": "#4493f8", "success": "#3fb950",
        "subtle": "#151b23", "accentSubtle": "#388bfd1a", "neutral": "#656c76",
        "cells": ["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"],
        "cellBorder": "#0104090d",
    },
}

# GitHub linguist colours
LANG = {"Dart": "#00b4ab", "Kotlin": "#a97bff", "TypeScript": "#3178c6", "Python": "#3572a5",
        "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#663399", "Java": "#b07219",
        "Swift": "#f05138", "Vue": "#41b883", "Shell": "#89e051", "Rust": "#dea584",
        "Go": "#00add8", "C#": "#178600", "Dockerfile": "#384d54"}

# Personal repo cards. Empty for now: personal work is shown by the showcase instead,
# and smaller repos are text links in the README.
PROJECTS: list[tuple[str, str, str, str, str]] = []

# Work projects (from the portfolio). Internal, so no repo icon; only BTech-DS has
# public code (btech-token), which the README links.
WORK = [
    ("btech-ds", "BTech-DS",
     "Multi-tenant design system: one Figma token pipeline for Vue, React and Flutter, with 3 MCP servers for AI agents",
     "TypeScript", "BUMA · TypeScript · Dart"),
    ("buma-ui", "BUMA-UI Design System",
     "51 token-based Flutter components, each mapped to Figma Code Connect and described for AI agents",
     "Dart", "BUMA · Flutter"),
    ("skillset-plugin-sdlc", "Skillset Plugin SDLC",
     "Claude Code plugin with ten skills that takes a Figma screen to verified Vue and Flutter code",
     "Vue", "BUMA · Claude Code"),
    ("oren-app", "Oren App",
     "Finance app for savings, loans and payments, rebuilt in Flutter with Clean Architecture",
     "Dart", "Kopnuspos · Flutter"),
]

# From the portfolio's about page (CV facts)
STATS = [("6+", "years shipping products"), ("3", "frameworks from one token pipeline"),
         ("51", "Flutter components in Code Connect")]
EXPERIENCE = [
    ("Dec 2025 – now", "UI Engineer | AI Engineer", "BUMA",
     "A multi-tenant design system for Vue, React and Flutter, plus CLI tools, MCP servers and agentic workflows that turn Figma specs into reviewed code.",
     ["BTech-DS", "BUMA-UI Design System"]),
    ("Apr 2024 – Dec 2025", "Senior UI Engineer", "BUMA",
     "Tooling that turns designers' UI components into reusable Flutter and Vue code, with modular design-system docs.",
     ["Skillset Plugin SDLC"]),
    ("Feb 2020 – Apr 2024", "Mobile Engineer", "Kopnuspos",
     "Rebuilt the app from scratch in Flutter with a clean architecture, alongside native Android (Kotlin) and iOS (Swift).",
     ["Oren App"]),
]

# Flutter's generated platform runners show up as these languages in any Dart repo;
# they are not code anyone wrote, so they are dropped from Dart repos.
FLUTTER_SCAFFOLD = {"C++", "CMake", "C", "Ruby", "Swift", "Objective-C", "Kotlin", "Java", "HTML"}
LANG_TOP = 6

STACK = [
    ("Mobile", ["Flutter", "Dart", "Riverpod", "GetX", "Kotlin", "Jetpack Compose", "Kotlin Multiplatform", "Swift"]),
    ("AI", ["Claude Code", "Agent skills", "MCP servers", "RAG", "Python", "FastAPI", "Gemini TTS", "Remotion"]),
    ("Web", ["TypeScript", "Vue", "React", "Next.js", "Tauri", "Rust", "TipTap", "Drizzle"]),
    ("Design", ["Figma", "Design tokens", "Style Dictionary", "Code Connect", "Widgetbook"]),
    ("Delivery", ["Azure Pipelines", "GitHub Actions", "Vercel"]),
]

# label, url, icon (all open in a new page on GitHub)
SOCIALS = [
    ("Portfolio", "https://ramams.netlify.app/", "globe"),
    ("LinkedIn", "https://linkedin.com/in/rama-muhammad-sugiyanto-411899195", "linkedin"),
    ("Medium", "https://medium.com/@ramamuhammads08", "medium"),
    ("Stack Overflow", "https://stackoverflow.com/users/19972539", "stackoverflow"),
    ("Instagram", "https://instagram.com/ramams09", "instagram"),
    ("Email", "mailto:ramamuhammads08@gmail.com", "mail"),
]
CV_URL = "assets/cv/CV-Rama-AI-Engineer.pdf"  # the Download CV button links here (file in this repo)

# Flutter packages on pub.dev, one badge each under its phone in the showcase
PUB_PACKAGES = ["ra_tooltip", "ra_segmented_switch"]

# Octicon repo-16 (MIT, github/primer octicons)
REPO_ICON = ("M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5"
             "a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495"
             " 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25"
             " 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0"
             " 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z")

REDUCED_MOTION = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"
EASE = "cubic-bezier(0.2, 0.8, 0.2, 1)"


# ---------------------------------------------------------------- text

class Face:
    def __init__(self, path: Path):
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def _shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True, "liga": True})
        return buf

    def width(self, text, size, tracking=0.0):
        buf = self._shape(text)
        return sum(p.x_advance + tracking * self.upem for p in buf.glyph_positions) * size / self.upem

    def path(self, text, x, baseline, size, tracking=0.0):
        """SVG path data for one line of text, starting at x on the baseline."""
        buf = self._shape(text)
        scale = size / self.upem
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        cursor = 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            gx = x + (cursor + pos.x_offset) * scale
            gy = baseline - pos.y_offset * scale
            self.glyphs[self.order[info.codepoint]].draw(
                TransformPen(pen, (scale, 0, 0, -scale, gx, gy)))
            cursor += pos.x_advance + tracking * self.upem
        return pen.getCommands()

    def wrap(self, text, size, max_width, max_lines):
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and self.width(trial, size) > max_width:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        if len(lines) > max_lines:
            raise SystemExit(f"Text needs more than {max_lines} lines: {text!r}")
        return lines


def svg_open(w, h, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">\n'
            f'  <title id="t">{escape(title)}</title>\n')


# ---------------------------------------------------------------- data

def http_get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": f"{LOGIN}-profile-builder", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def contributions():
    """{date: level 0-4} for the past year."""
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        query = ("query($login:String!){user(login:$login){contributionsCollection{"
                 "contributionCalendar{weeks{contributionDays{date contributionLevel}}}}}}")
        body = json.dumps({"query": query, "variables": {"login": LOGIN}}).encode()
        data = json.loads(http_get("https://api.github.com/graphql", body,
                                   {"Authorization": f"bearer {token}"}))
        if "errors" not in data:
            levels = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
                      "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
            weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            return {dt.date.fromisoformat(d["date"]): levels[d["contributionLevel"]]
                    for w in weeks for d in w["contributionDays"]}
        print("GraphQL failed, reading the public page instead:", data["errors"], file=sys.stderr)
    html = http_get(f"https://github.com/users/{LOGIN}/contributions")
    days = {dt.date.fromisoformat(d): int(l) for d, l in
            re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*?data-level="(\d)"', html)}
    if not days:
        raise SystemExit("No contribution data found")
    return days


def now_repo():
    try:
        headers = {}
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"bearer {os.environ['GITHUB_TOKEN']}"
        repos = json.loads(http_get(
            f"https://api.github.com/users/{LOGIN}/repos?sort=pushed&per_page=20", headers=headers))
        for repo in repos:
            if not repo["fork"] and repo["name"] not in NOT_NOW:
                return repo["name"]
    except Exception as exc:  # the header still builds without it
        print("Could not read repos:", exc, file=sys.stderr)
    return None


def latest_post():
    try:
        root = ET.fromstring(http_get(MEDIUM_FEED))
        item = root.find("channel/item")
        if item is None:
            return None
        link = item.findtext("link", "").split("?")[0]
        date = email.utils.parsedate_to_datetime(item.findtext("pubDate"))
        return item.findtext("title", "").strip(), link, date
    except Exception as exc:
        print("Could not read Medium feed:", exc, file=sys.stderr)
        return None


def api_json(path):
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"bearer {os.environ['GITHUB_TOKEN']}"
    return json.loads(http_get(f"https://api.github.com{path}", headers=headers))


def languages():
    """[(language, share 0-1)] by bytes across public source repos, top LANG_TOP plus
    "Other". None if the API cannot be read (the last image is kept)."""
    try:
        totals = {}
        for repo in api_json(f"/users/{LOGIN}/repos?type=owner&per_page=100"):
            if repo["fork"] or repo["archived"] or repo["name"] in NOT_NOW:
                continue
            langs = api_json(f"/repos/{LOGIN}/{repo['name']}/languages")
            if "Dart" in langs:
                langs = {k: v for k, v in langs.items() if k not in FLUTTER_SCAFFOLD}
            for lang, size in langs.items():
                totals[lang] = totals.get(lang, 0) + size
    except Exception as exc:
        print("Could not read languages:", exc, file=sys.stderr)
        return None
    total = sum(totals.values())
    if not total:
        return None
    ranked = sorted(totals.items(), key=lambda kv: -kv[1])
    top = [(k, v / total) for k, v in ranked[:LANG_TOP]]
    rest = sum(v for _, v in ranked[LANG_TOP:]) / total
    return top + ([("Other", rest)] if rest >= 0.001 else [])


def pub_stats(package):
    """{version, points, max_points, likes} from the pub.dev API: /api/packages/<name>
    (latest.version) and /api/packages/<name>/score (grantedPoints, maxPoints,
    likeCount). None if either cannot be read (the last image is kept)."""
    try:
        info = json.loads(http_get(f"https://pub.dev/api/packages/{package}"))
        score = json.loads(http_get(f"https://pub.dev/api/packages/{package}/score"))
        return {"version": info["latest"]["version"], "points": int(score["grantedPoints"]),
                "max_points": int(score["maxPoints"]), "likes": int(score["likeCount"])}
    except Exception as exc:
        print(f"Could not read pub.dev for {package}:", exc, file=sys.stderr)
        return None


# ---------------------------------------------------------------- header

W, H, PAD = 840, 224, 32
CELL, GAP, ROWS, COLS = 12, 3, 7, 16


def weeks_grid(days):
    """The last COLS weeks, Sunday-first like GitHub: [(col, row, level)]."""
    last = max(days)
    last_sunday = last - dt.timedelta(days=(last.weekday() + 1) % 7)
    start = last_sunday - dt.timedelta(weeks=COLS - 1)
    cells = []
    for day, level in sorted(days.items()):
        if start <= day <= last:
            cells.append(((day - start).days // 7, (day.weekday() + 1) % 7, level))
    return cells


def header(theme, fonts, cells, now):
    t = TOKENS[theme]
    semi, reg = fonts["semibold"], fonts["regular"]
    grid_w = COLS * CELL + (COLS - 1) * GAP
    gx, base = W - PAD - grid_w, H - PAD - 8        # legend + status share this baseline
    gy = base - 20 - (ROWS * CELL + (ROWS - 1) * GAP)
    status = f"Now · working on {now}" if now else FALLBACK_NOW

    rects = []
    for col, row, level in cells:
        delay = 350 + col * 45 + row * 12
        rects.append(
            f'<rect class="cell" style="animation-delay:{delay}ms" x="{gx + col * (CELL + GAP)}" '
            f'y="{gy + row * (CELL + GAP)}" width="{CELL}" height="{CELL}" rx="2" '
            f'fill="{t["cells"][level]}" stroke="{t["cellBorder"]}"/>')

    legend_y = base
    more_w = reg.width("More", 11)
    lx = W - PAD - more_w
    swatches = []
    sx = lx - 6 - 5 * 10 - 4 * 3
    for i in range(5):
        swatches.append(f'<rect x="{sx + i * 13}" y="{legend_y - 9}" width="10" height="10" rx="2" '
                        f'fill="{t["cells"][i]}" stroke="{t["cellBorder"]}"/>')
    less_x = sx - 6 - reg.width("Less", 11)
    dot_y = base - 5

    # availability: pill + detail, between the title block and the status line
    pill_label, detail = OPEN_TO
    ph, pp = 24, 10
    pw = semi.width(pill_label, 12) + 2 * pp
    py = 120
    detail_x = PAD + pw + 10
    if detail_x + reg.width(detail, 14) > gx - 24:
        raise SystemExit("OPEN_TO detail runs into the contribution graph; shorten it")
    open_to = (f'<rect x="{PAD}" y="{py}" width="{pw:.2f}" height="{ph}" rx="{ph / 2}" fill="{SUCCESS_MUTED[theme]}"/>'
               f'<path fill="{t["success"]}" d="{semi.path(pill_label, PAD + pp, py + 16.5, 12)}"/>'
               f'<path fill="{t["fg"]}" d="{reg.path(detail, detail_x, py + 17, 14)}"/>')

    return svg_open(W, H, f"Rama Muhammad Sugiyanto. Mobile and AI Engineer. {pill_label}: {detail}. {status}.") + f"""  <style>
    .rise {{ animation: rise 700ms {EASE} both; }}
    .cell {{ animation: pop 420ms {EASE} both; transform-box: fill-box; transform-origin: center; }}
    .pulse {{ animation: pulse 2400ms ease-out 1200ms infinite; transform-box: fill-box; transform-origin: center; opacity: 0; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} }}
    @keyframes pop {{ from {{ opacity: 0; transform: scale(0.4); }} }}
    @keyframes pulse {{ 0% {{ opacity: 0.45; transform: scale(1); }} 70%, 100% {{ opacity: 0; transform: scale(2.8); }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <path class="rise" fill="{t["fg"]}" d="{semi.path("Rama Muhammad Sugiyanto", PAD, 68, 32, tracking=-0.01)}"/>
  <path class="rise" style="animation-delay:120ms" fill="{t["muted"]}" d="{reg.path("Mobile & AI Engineer · Bandung, Indonesia", PAD, 100, 16)}"/>
  <g class="rise" style="animation-delay:200ms">{open_to}</g>
  <g class="rise" style="animation-delay:280ms">
    <circle class="pulse" cx="{PAD + 4}" cy="{dot_y}" r="4" fill="{t["success"]}"/>
    <circle cx="{PAD + 4}" cy="{dot_y}" r="4" fill="{t["success"]}"/>
    <path fill="{t["muted"]}" d="{reg.path(status, PAD + 16, base, 14)}"/>
  </g>
  <g>
    {chr(10).join("    " + r for r in rects).strip()}
  </g>
  <g class="rise" style="animation-delay:900ms" fill="{t["muted"]}">
    <path d="{reg.path("Last 16 weeks", gx, legend_y, 11)}"/>
    <path d="{reg.path("Less", less_x, legend_y, 11)}"/>
    {"".join(swatches)}
    <path d="{reg.path("More", lx, legend_y, 11)}"/>
  </g>
</svg>
"""


# ---------------------------------------------------------------- cards

CW, CH, CP = 410, 116, 16


def card(theme, fonts, title, desc, lang, label, repo=True, linked=True):
    """repo: draw the repo icon. linked: title in the link colour (it opens something)."""
    t = TOKENS[theme]
    semi, reg = fonts["semibold"], fonts["regular"]
    lines = reg.wrap(desc, 12, CW - 2 * CP, 2)
    icon = f'<path transform="translate({CP} {CP})" fill="{t["muted"]}" d="{REPO_ICON}"/>' if repo else ""
    title_x = CP + 24 if repo else CP
    desc_paths = "".join(
        f'<path d="{reg.path(line, CP, 56 + i * 18, 12)}"/>' for i, line in enumerate(lines))
    return svg_open(CW, CH, f"{title}: {desc}. {label}.") + f"""  <style>
    .rise {{ animation: rise 600ms {EASE} both; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(6px); }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{CW - 1}" height="{CH - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <g class="rise">
    {icon}
    <path fill="{t["accent"] if linked else t["fg"]}" d="{semi.path(title, title_x, 29, 14)}"/>
    <g fill="{t["muted"]}">{desc_paths}</g>
    <circle cx="{CP + 6}" cy="{CH - CP - 4}" r="6" fill="{LANG[lang]}"/>
    <path fill="{t["muted"]}" d="{reg.path(label, CP + 18, CH - CP, 12)}"/>
  </g>
</svg>
"""


# ---------------------------------------------------------------- stack

SP = 24                       # panel padding
PILL_H, PILL_PAD, PILL_GAP = 24, 10, 6
LABEL_COL = 72


def stack(theme, fonts, langs):
    """Languages bar (like a repo page's) over the tech stack as topic pills."""
    t = TOKENS[theme]
    semi, reg = fonts["semibold"], fonts["regular"]
    inner = W - 2 * SP

    # languages: header, bar, legend
    out = [f'<g class="rise"><path fill="{t["fg"]}" d="{semi.path("Most used languages", SP, SP + 14, 14)}"/>']
    note = "by code size, public repos"
    out.append(f'<path fill="{t["muted"]}" d="{reg.path(note, W - SP - reg.width(note, 12), SP + 14, 12)}"/></g>')
    bar_y, bar_h = SP + 28, 8
    segs, x = [], float(SP)
    for i, (lang, share) in enumerate(langs):
        w = share * inner
        color = LANG.get(lang, t["neutral"])
        segs.append(f'<rect x="{x:.2f}" y="{bar_y}" width="{w:.2f}" height="{bar_h}" fill="{color}"/>')
        if i:  # 2px gap in the page colour, as GitHub draws it
            segs.append(f'<rect x="{x - 1:.2f}" y="{bar_y}" width="2" height="{bar_h}" fill="{t["bg"]}"/>')
        x += w
    out.append(f'<clipPath id="bar"><rect x="{SP}" y="{bar_y}" width="{inner}" height="{bar_h}" rx="{bar_h / 2}"/></clipPath>'
               f'<g class="grow" clip-path="url(#bar)">{"".join(segs)}</g>')

    lx, ly = float(SP), bar_y + bar_h + 24
    legend = []
    for lang, share in langs:
        pct = f"{share * 100:.1f}%"
        item_w = 12 + semi.width(lang, 12) + 4 + reg.width(pct, 12)
        if lx + item_w > W - SP:
            lx, ly = float(SP), ly + 20
        legend.append(f'<circle cx="{lx + 4:.2f}" cy="{ly - 4}" r="4" fill="{LANG.get(lang, t["neutral"])}"/>'
                      f'<path fill="{t["fg"]}" d="{semi.path(lang, lx + 12, ly, 12)}"/>'
                      f'<path fill="{t["muted"]}" d="{reg.path(pct, lx + 12 + semi.width(lang, 12) + 4, ly, 12)}"/>')
        lx += item_w + 16
    out.append(f'<g class="rise" style="animation-delay:200ms">{"".join(legend)}</g>')

    # divider, then the stack rows
    div_y = ly + 20
    out.append(f'<line x1="{SP}" y1="{div_y}" x2="{W - SP}" y2="{div_y}" stroke="{t["border"]}"/>')
    title_y = div_y + 20 + 14
    out.append(f'<path class="rise" style="animation-delay:300ms" fill="{t["fg"]}" d="{semi.path("Tech stack", SP, title_y, 14)}"/>')
    y = title_y + 16
    for r, (group, items) in enumerate(STACK):
        row = [f'<path fill="{t["muted"]}" d="{reg.path(group, SP, y + 16, 12)}"/>']
        px = SP + LABEL_COL
        for item in items:
            pw = semi.width(item, 12) + 2 * PILL_PAD
            if px + pw > W - SP:
                px, y = SP + LABEL_COL, y + PILL_H + 8
            row.append(f'<rect x="{px:.2f}" y="{y}" width="{pw:.2f}" height="{PILL_H}" rx="{PILL_H / 2}" fill="{t["accentSubtle"]}"/>'
                       f'<path fill="{t["accent"]}" d="{semi.path(item, px + PILL_PAD, y + 16, 12)}"/>')
            px += pw + PILL_GAP
        out.append(f'<g class="rise" style="animation-delay:{380 + r * 80}ms">{"".join(row)}</g>')
        y += PILL_H + 12
    h = y - 12 + SP

    title = "Most used languages: " + ", ".join(f"{l} {s * 100:.0f}%" for l, s in langs) + ". Tech stack: " + \
        "; ".join(f"{g}: {', '.join(i)}" for g, i in STACK) + "."
    return svg_open(W, h, title) + f"""  <style>
    .rise {{ animation: rise 600ms {EASE} both; }}
    .grow {{ animation: grow 900ms {EASE} 150ms both; transform-box: fill-box; transform-origin: left center; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(6px); }} }}
    @keyframes grow {{ from {{ transform: scaleX(0); }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
  {chr(10).join("  " + o for o in out).strip()}
</svg>
"""


def pill(t, semi, text, x, y):
    """GitHub topic-style label; returns (svg, width)."""
    w = semi.width(text, 12) + 2 * PILL_PAD
    return (f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{PILL_H}" rx="{PILL_H / 2}" fill="{t["accentSubtle"]}"/>'
            f'<path fill="{t["accent"]}" d="{semi.path(text, x + PILL_PAD, y + 16, 12)}"/>'), w


def experience(theme, fonts):
    """Headline numbers over a timeline of roles, with the projects of each role."""
    t = TOKENS[theme]
    semi, reg = fonts["semibold"], fonts["regular"]
    out = []

    # numbers: three equal columns split by hairlines
    col = (W - 2 * SP) / len(STATS)
    for i, (value, label) in enumerate(STATS):
        x = SP + i * col + (16 if i else 0)
        out.append(f'<g class="rise" style="animation-delay:{i * 80}ms">'
                   f'<path fill="{t["fg"]}" d="{semi.path(value, x, SP + 24, 28, tracking=-0.01)}"/>'
                   f'<path fill="{t["muted"]}" d="{reg.path(label, x, SP + 46, 12)}"/></g>')
        if i:
            out.append(f'<line x1="{SP + i * col}" y1="{SP}" x2="{SP + i * col}" y2="{SP + 48}" stroke="{t["border"]}"/>')
    y = SP + 48 + 24
    out.append(f'<line x1="{SP}" y1="{y}" x2="{W - SP}" y2="{y}" stroke="{t["border"]}"/>')
    y += 28

    # timeline: period | dot and rail | role, text, projects
    period_w, rail_x = 132, SP + 140
    cx = rail_x + 20
    text_w = W - SP - cx
    dots, rows = [], []
    for i, (period, role, place, text, projects) in enumerate(EXPERIENCE):
        top = y
        dot_y = top + 9
        current = i == 0
        dots.append((dot_y, current))
        g = [f'<path fill="{t["muted"]}" d="{reg.path(period, SP, top + 14, 12)}"/>',
             f'<path fill="{t["fg"]}" d="{semi.path(role, cx, top + 14, 14)}"/>',
             f'<path fill="{t["muted"]}" d="{reg.path("· " + place, cx + semi.width(role, 14) + 6, top + 14, 14)}"/>']
        ly = top + 36
        for line in reg.wrap(text, 12, text_w, 2):
            g.append(f'<path fill="{t["muted"]}" d="{reg.path(line, cx, ly, 12)}"/>')
            ly += 18
        px = cx
        for name in projects:
            svg, w = pill(t, semi, name, px, ly - 6)
            g.append(svg)
            px += w + PILL_GAP
        rows.append(f'<g class="rise" style="animation-delay:{240 + i * 100}ms">{"".join(g)}</g>')
        y = ly - 6 + PILL_H + 24
    h = y - 24 + SP

    rail = (f'<line x1="{rail_x}" y1="{dots[0][0]}" x2="{rail_x}" y2="{dots[-1][0]}" '
            f'stroke="{t["border"]}" stroke-width="2"/>')
    dot_svg = "".join(
        (f'<circle class="pulse" cx="{rail_x}" cy="{dy}" r="5" fill="{t["success"]}"/>'
         f'<circle cx="{rail_x}" cy="{dy}" r="5" fill="{t["success"]}"/>') if cur else
        f'<circle cx="{rail_x}" cy="{dy}" r="5" fill="{t["bg"]}" stroke="{t["neutral"]}" stroke-width="2"/>'
        for dy, cur in dots)

    title = "Experience. " + "; ".join(f"{v} {l}" for v, l in STATS) + ". " + " ".join(
        f"{r} at {p}, {d}: {txt}" for d, r, p, txt, _ in EXPERIENCE)
    return svg_open(W, h, title) + f"""  <style>
    .rise {{ animation: rise 600ms {EASE} both; }}
    .pulse {{ animation: pulse 2400ms ease-out 1200ms infinite; transform-box: fill-box; transform-origin: center; opacity: 0; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(6px); }} }}
    @keyframes pulse {{ 0% {{ opacity: 0.45; transform: scale(1); }} 70%, 100% {{ opacity: 0; transform: scale(2.6); }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
  {chr(10).join("  " + o for o in out).strip()}
  {rail}
  {dot_svg}
  {chr(10).join("  " + r for r in rows).strip()}
</svg>
"""


# Button icons: name -> (path data, the glyph's box in its own units: x, y, w, h).
# Each is scaled to fit a 16px square and drawn in the label colour.
ICONS = {
    # Octicons globe-16, mail-16, download-16, @primer/octicons 19.44.0 (MIT,
    # github.com/primer/octicons), from cdn.jsdelivr.net/npm/@primer/octicons/build/svg
    "globe": ("M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM5.78 8.75a9.64 9.64 0 0 0 1.363 4.177c.255.426"
              ".542.832.857 1.215.245-.296.551-.705.857-1.215A9.64 9.64 0 0 0 10.22 8.75Zm4.44-1.5a9.64"
              " 9.64 0 0 0-1.363-4.177c-.307-.51-.612-.919-.857-1.215a9.927 9.927 0 0 0-.857 1.215A9.64"
              " 9.64 0 0 0 5.78 7.25Zm-5.944 1.5H1.543a6.507 6.507 0 0 0 4.666 5.5c-.123-.181-.24-.365"
              "-.352-.552-.715-1.192-1.437-2.874-1.581-4.948Zm-2.733-1.5h2.733c.144-2.074.866-3.756"
              " 1.58-4.948.12-.197.237-.381.353-.552a6.507 6.507 0 0 0-4.666 5.5Zm10.181 1.5c-.144"
              " 2.074-.866 3.756-1.58 4.948-.12.197-.237.381-.353.552a6.507 6.507 0 0 0 4.666-5.5Zm2.733"
              "-1.5a6.507 6.507 0 0 0-4.666-5.5c.123.181.24.365.353.552.714 1.192 1.436 2.874 1.58 4.948Z",
              (0, 0, 16, 16)),
    "mail": ("M1.75 2h12.5c.966 0 1.75.784 1.75 1.75v8.5A1.75 1.75 0 0 1 14.25 14H1.75A1.75 1.75 0"
             " 0 1 0 12.25v-8.5C0 2.784.784 2 1.75 2ZM1.5 12.251c0 .138.112.25.25.25h12.5a.25.25 0 0 0"
             " .25-.25V5.809L8.38 9.397a.75.75 0 0 1-.76 0L1.5 5.809v6.442Zm13-8.181v-.32a.25.25 0 0"
             " 0-.25-.25H1.75a.25.25 0 0 0-.25.25v.32L8 7.88Z", (0, 0, 16, 16)),
    "download": ("M2.75 14A1.75 1.75 0 0 1 1 12.25v-2.5a.75.75 0 0 1 1.5 0v2.5c0 .138.112.25.25.25"
                 "h10.5a.25.25 0 0 0 .25-.25v-2.5a.75.75 0 0 1 1.5 0v2.5A1.75 1.75 0 0 1 13.25 14Z"
                 "M7.25 7.689V2a.75.75 0 0 1 1.5 0v5.689l1.97-1.969a.749.749 0 1 1 1.06 1.06l-3.25"
                 " 3.25a.749.749 0 0 1-1.06 0L4.22 6.78a.749.749 0 1 1 1.06-1.06l1.97 1.969Z",
                 (0, 0, 16, 16)),
    # Simple Icons medium, stackoverflow, instagram, simple-icons 16.41.0 (CC0 1.0,
    # simpleicons.org), from cdn.jsdelivr.net/npm/simple-icons/icons
    "medium": ("M4.21 0A4.201 4.201 0 0 0 0 4.21v15.58A4.201 4.201 0 0 0 4.21 24h15.58A4.201 4.201"
               " 0 0 0 24 19.79v-1.093c-.137.013-.278.02-.422.02-2.577 0-4.027-2.146-4.09-4.832a7.592"
               " 7.592 0 0 1 .022-.708c.093-1.186.475-2.241 1.105-3.022a3.885 3.885 0 0 1 1.395-1.1c"
               ".468-.237 1.127-.367 1.664-.367h.023c.101 0 .202.004.303.01V4.211A4.201 4.201 0 0 0"
               " 19.79 0Zm.198 5.583h4.165l3.588 8.435 3.59-8.435h3.864v.146l-.019.004c-.705.16-1.063"
               ".397-1.063 1.254h-.003l.003 10.274c.06.676.424.885 1.063 1.03l.02.004v.145h-4.923v-.145"
               "l.019-.005c.639-.144.994-.353 1.054-1.03V7.267l-4.745 11.15h-.261L6.15 7.569v9.445c0"
               " .857.358 1.094 1.063 1.253l.02.004v.147H4.405v-.147l.019-.004c.705-.16 1.065-.397"
               " 1.065-1.253V6.987c0-.857-.358-1.094-1.064-1.254l-.018-.004zm19.25 3.668c-1.086.023"
               "-1.733 1.323-1.813 3.124H24V9.298a1.378 1.378 0 0 0-.342-.047Zm-1.862 3.632c-.1 1.756"
               ".86 3.239 2.204 3.634v-3.634z", (0, 0, 24, 24)),
    "stackoverflow": ("M15.725 0l-1.72 1.277 6.39 8.588 1.716-1.277L15.725 0zm-3.94 3.418l-1.369"
                      " 1.644 8.225 6.85 1.369-1.644-8.225-6.85zm-3.15 4.465l-.905 1.94 9.702 4.517"
                      ".904-1.94-9.701-4.517zm-1.85 4.86l-.44 2.093 10.473 2.201.44-2.092-10.473"
                      "-2.203zM1.89 15.47V24h19.19v-8.53h-2.133v6.397H4.021v-6.396H1.89zm4.265 2.133"
                      "v2.13h10.66v-2.13H6.154Z", (0, 0, 24, 24)),
    "instagram": ("M7.0301.084c-1.2768.0602-2.1487.264-2.911.5634-.7888.3075-1.4575.72-2.1228"
                  " 1.3877-.6652.6677-1.075 1.3368-1.3802 2.127-.2954.7638-.4956 1.6365-.552 2.914"
                  "-.0564 1.2775-.0689 1.6882-.0626 4.947.0062 3.2586.0206 3.6671.0825 4.9473.061"
                  " 1.2765.264 2.1482.5635 2.9107.308.7889.72 1.4573 1.388 2.1228.6679.6655 1.3365"
                  " 1.0743 2.1285 1.38.7632.295 1.6361.4961 2.9134.552 1.2773.056 1.6884.069 4.9462"
                  ".0627 3.2578-.0062 3.668-.0207 4.9478-.0814 1.28-.0607 2.147-.2652 2.9098-.5633"
                  ".7889-.3086 1.4578-.72 2.1228-1.3881.665-.6682 1.0745-1.3378 1.3795-2.1284.2957"
                  "-.7632.4966-1.636.552-2.9124.056-1.2809.0692-1.6898.063-4.948-.0063-3.2583-.021"
                  "-3.6668-.0817-4.9465-.0607-1.2797-.264-2.1487-.5633-2.9117-.3084-.7889-.72-1.4568"
                  "-1.3876-2.1228C21.2982 1.33 20.628.9208 19.8378.6165 19.074.321 18.2017.1197"
                  " 16.9244.0645 15.6471.0093 15.236-.005 11.977.0014 8.718.0076 8.31.0215 7.0301"
                  ".0839m.1402 21.6932c-1.17-.0509-1.8053-.2453-2.2287-.408-.5606-.216-.96-.4771"
                  "-1.3819-.895-.422-.4178-.6811-.8186-.9-1.378-.1644-.4234-.3624-1.058-.4171-2.228"
                  "-.0595-1.2645-.072-1.6442-.079-4.848-.007-3.2037.0053-3.583.0607-4.848.05-1.169"
                  ".2456-1.805.408-2.2282.216-.5613.4762-.96.895-1.3816.4188-.4217.8184-.6814 1.3783"
                  "-.9003.423-.1651 1.0575-.3614 2.227-.4171 1.2655-.06 1.6447-.072 4.848-.079"
                  " 3.2033-.007 3.5835.005 4.8495.0608 1.169.0508 1.8053.2445 2.228.408.5608.216.96"
                  ".4754 1.3816.895.4217.4194.6816.8176.9005 1.3787.1653.4217.3617 1.056.4169 2.2263"
                  ".0602 1.2655.0739 1.645.0796 4.848.0058 3.203-.0055 3.5834-.061 4.848-.051 1.17"
                  "-.245 1.8055-.408 2.2294-.216.5604-.4763.96-.8954 1.3814-.419.4215-.8181.6811"
                  "-1.3783.9-.4224.1649-1.0577.3617-2.2262.4174-1.2656.0595-1.6448.072-4.8493.079"
                  "-3.2045.007-3.5825-.006-4.848-.0608M16.953 5.5864A1.44 1.44 0 1 0 18.39 4.144a1.44"
                  " 1.44 0 0 0-1.437 1.4424M5.8385 12.012c.0067 3.4032 2.7706 6.1557 6.173 6.1493"
                  " 3.4026-.0065 6.157-2.7701 6.1506-6.1733-.0065-3.4032-2.771-6.1565-6.174-6.1498"
                  "-3.403.0067-6.156 2.771-6.1496 6.1738M8 12.0077a4 4 0 1 1 4.008 3.9921A3.9996"
                  " 3.9996 0 0 1 8 12.0077", (0, 0, 24, 24)),
    # LinkedIn was removed from Simple Icons, so this is Font Awesome Free 7.3.1
    # brands/linkedin by Fonticons, Inc. (icons CC BY 4.0, fontawesome.com/license/free),
    # from cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free/svgs/brands
    "linkedin": ("M416 32L31.9 32C14.3 32 0 46.5 0 64.3L0 447.7C0 465.5 14.3 480 31.9 480L416 480"
                 "c17.6 0 32-14.5 32-32.3l0-383.4C448 46.5 433.6 32 416 32zM135.4 416l-66.4 0 0-213.8"
                 " 66.5 0 0 213.8-.1 0zM102.2 96a38.5 38.5 0 1 1 0 77 38.5 38.5 0 1 1 0-77zM384.3"
                 " 416l-66.4 0 0-104c0-24.8-.5-56.7-34.5-56.7-34.6 0-39.9 27-39.9 54.9l0 105.8-66.4"
                 " 0 0-213.8 63.7 0 0 29.2 .9 0c8.9-16.8 30.6-34.5 62.9-34.5 67.2 0 79.7 44.3 79.7"
                 " 101.9l0 117.2z", (0, 32, 448, 448)),
}
ICON = 16                                  # icon slot in a 32px button
# Solid square logos read heavier than outline icons at the same size, so they are
# drawn smaller, centred in the same 16px slot.
ICON_OPTICAL = {"linkedin": 14, "medium": 14}
BTN_H, BTN_PAD_L, BTN_GAP, BTN_PAD_R = 32, 12, 8, 14
# Primer dark btn-primary (button.primary.bgColor.rest / borderColor.rest / fgColor.rest)
PRIMARY = {"bg": "#238636", "border": "#f0f6fc1a", "fg": "#ffffff"}


def icon(name, x, y, fill, size=ICON):
    """One of ICONS centred in a size x size slot at (x, y), at its optical size."""
    d, (bx, by, bw, bh) = ICONS[name]
    s = ICON_OPTICAL.get(name, size) / max(bw, bh)
    ox, oy = x - bx * s + (size - bw * s) / 2, y - by * s + (size - bh * s) / 2
    return f'<path fill="{fill}" transform="translate({ox:.2f} {oy:.2f}) scale({s:.4g})" d="{d}"/>'


def button(fonts, label, icon_name, primary=False):
    """A pill in the showcase chips' style (Primer dark tokens on both themes) with a
    leading icon: one file and one plain link per button, so mailto: links stay clean.
    primary: Primer's green primary button, for the one main action."""
    t = TOKENS["dark"]
    bg, border, fg = ((PRIMARY["bg"], PRIMARY["border"], PRIMARY["fg"]) if primary
                      else (t["subtle"], t["border"], t["fg"]))
    semi = fonts["semibold"]
    text_x = BTN_PAD_L + ICON + BTN_GAP
    bw = round(text_x + semi.width(label, 13) + BTN_PAD_R)
    return svg_open(bw, BTN_H, label) + f"""  <rect x="0.5" y="0.5" width="{bw - 1}" height="{BTN_H - 1}" rx="{(BTN_H - 1) / 2}" fill="{bg}" stroke="{border}"/>
  {icon(icon_name, BTN_PAD_L, (BTN_H - ICON) / 2, fg)}
  <path fill="{fg}" d="{semi.path(label, text_x, 20.5, 13)}"/>
</svg>
"""


# ---------------------------------------------------------------- pub.dev

PUB_W, PUB_H = 270, 56


def pub_badge(theme, fonts, package, stats):
    """Version, pub points and likes in three columns, quiet enough to sit under a phone."""
    t = TOKENS[theme]
    semi, reg = fonts["semibold"], fonts["regular"]
    likes = stats["likes"]
    cols = [([(stats["version"], t["fg"])], "version"),
            ([(str(stats["points"]), t["fg"]), (f"/{stats['max_points']}", t["muted"])], "pub points"),
            ([(str(likes), t["fg"])], "like" if likes == 1 else "likes")]
    col = PUB_W / len(cols)
    out = []
    for i, (parts, label) in enumerate(cols):
        cx = i * col + col / 2
        x = cx - sum(semi.width(s, 14) for s, _ in parts) / 2
        for s, color in parts:
            out.append(f'<path fill="{color}" d="{semi.path(s, x, 25, 14)}"/>')
            x += semi.width(s, 14)
        out.append(f'<path fill="{t["muted"]}" d="{reg.path(label, cx - reg.width(label, 11) / 2, 42, 11)}"/>')
        if i:
            out.append(f'<line x1="{i * col:.2f}" y1="12" x2="{i * col:.2f}" y2="{PUB_H - 12}" stroke="{t["border"]}"/>')
    title = (f"{package} on pub.dev: version {stats['version']}, {stats['points']} of "
             f"{stats['max_points']} pub points, {likes} {'like' if likes == 1 else 'likes'}.")
    return svg_open(PUB_W, PUB_H, title) + f"""  <style>
    .rise {{ animation: rise 600ms {EASE} both; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(6px); }} }}
    {REDUCED_MOTION}
  </style>
  <rect x="0.5" y="0.5" width="{PUB_W - 1}" height="{PUB_H - 1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <g class="rise">{"".join(out)}</g>
</svg>
"""


def slug_of(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


# ---------------------------------------------------------------- README

def update_writing(post):
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if post is None:
        return  # keep whatever is there
    title, link, date = post
    block = f"- [{title}]({link}) · {date:%b %Y}"
    new = re.sub(r"(<!-- writing:start -->\n).*?(\n<!-- writing:end -->)",
                 lambda m: m.group(1) + block + m.group(2), text, flags=re.S)
    if new != text:
        readme.write_text(new, encoding="utf-8")


def write(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")
        print("wrote", path.relative_to(ROOT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", required=True, type=Path)
    args = ap.parse_args()
    fonts = {"semibold": Face(args.fonts / "MonaSans-SemiBold.ttf"),
             "regular": Face(args.fonts / "MonaSans-Regular.ttf")}

    cells, now, langs = weeks_grid(contributions()), now_repo(), languages()
    for theme in TOKENS:
        write(ROOT / f"assets/header-{theme}.svg", header(theme, fonts, cells, now))
        for slug, title, desc, lang, label in PROJECTS:
            write(ROOT / f"assets/cards/{slug}-{theme}.svg",
                  card(theme, fonts, title, desc, lang, label))
        for slug, title, desc, lang, label in WORK:
            write(ROOT / f"assets/work/{slug}-{theme}.svg",
                  card(theme, fonts, title, desc, lang, label, repo=False))   # each opens docs/work/<slug>.md
        write(ROOT / f"assets/experience-{theme}.svg", experience(theme, fonts))
        if langs:  # keep the last image when the API cannot be read
            write(ROOT / f"assets/stack-{theme}.svg", stack(theme, fonts, langs))
    for label, _, icon_name in SOCIALS:
        write(ROOT / f"assets/social/{slug_of(label)}.svg", button(fonts, label, icon_name))
    write(ROOT / "assets/social/download-cv.svg", button(fonts, "Download CV", "download", primary=True))
    for package in PUB_PACKAGES:
        stats = pub_stats(package)
        if stats:  # keep the last image when pub.dev cannot be read
            for theme in TOKENS:
                write(ROOT / f"assets/pub/{package}-{theme}.svg", pub_badge(theme, fonts, package, stats))
    update_writing(latest_post())


if __name__ == "__main__":
    main()
