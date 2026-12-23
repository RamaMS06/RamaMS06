"""Build the animated showcase images on the profile README.

  assets/showcase/{slug}.svg            phone mockups: a vector phone frame (iPhone 16 Pro
                                        proportions) playing a demo, with a label chip
  assets/showcase/ajaia-walkthrough.svg a browser window stepping through Ajaia Docs
  assets/showcase/happyclip-studio.svg  a desktop window with HappyClip Studio's Episode Board

Demos are embedded as animated WebP inside the SVG. Frames and chips use Primer's
dark tokens on purpose: devices are dark, so one file reads on light and dark themes.

Run by hand when a demo changes; the nightly Action does not rebuild these:
  python scripts/build_showcase.py --fonts <dir with MonaSans-Regular/SemiBold.ttf>
Needs ffmpeg with libwebp on PATH, plus numpy and Pillow.
"""
from __future__ import annotations

import argparse
import base64
import io
import subprocess
import sys
import tempfile
import urllib.request
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_profile import Face, REDUCED_MOTION  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "media"

# slug, title, kind, source. A source is a screen-recording GIF in the project's own
# repo (URL), or a 9:16 video in media/ with (seconds to keep, frames per second).
PHONES = [
    ("ra_tooltip", "ra_tooltip", "pub.dev",
     "https://raw.githubusercontent.com/RamaMS06/ra_tooltip/HEAD/assets/readme/ra_tooltip.gif"),
    ("ra_segmented_switch", "ra_segmented_switch", "pub.dev",
     "https://raw.githubusercontent.com/RamaMS06/ra_segmented_switch/HEAD/assets/example/evidence_ra_segmented.gif"),
    ("atun-skills", "Pak Haji & Atun", "Claude Code skill", ("atun-preview.mp4", 7, 8)),
    ("hi-amar-skills", "Hi Amar", "Claude Code skill", ("hi-amar-preview.mp4", 12, 10)),
]

# Captured from the live demo at 1024x640, 2x; stored at 1600x1000.
AJAIA_URL = "ajaia-app-bice.vercel.app"
AJAIA_STEPS = [
    ("1-sign-in", "Sign in as a demo user", "Pick one of five seeded accounts. No password, so anyone can try it."),
    ("2-documents", "Your documents", "What you own, and what others shared with you, with role badges."),
    ("3-editor", "Write, and it saves itself", "Rich text with autosave. A stale save can't overwrite newer edits."),
    ("4-share", "Share by name or email", "Add people as viewer or editor, change a role, or revoke access."),
    ("5-view-only", "Viewers can only read", "Carol opens the same document: toolbar off, a View only banner."),
]

# Primer dark tokens, used on both themes (see module docstring)
BODY, LINE, RIM_HI, FG, MUTED = "#151b23", "#3d444d", "#6e7681", "#f0f6fc", "#9198a1"

# Octicons (MIT): arrow-up-right-16, lock-16
ARROW = ("M4.53 4.75A.75.75 0 0 1 5.28 4h6.01a.75.75 0 0 1 .75.75v6.01a.75.75 0 0 1-1.5 0v-4.2"
         "l-5.26 5.261a.749.749 0 0 1-1.275-.326.749.749 0 0 1 .215-.734L9.48 5.5h-4.2a.75.75 0 0 1-.75-.75Z")
LOCK = ("M4 4a4 4 0 0 1 8 0v2h.25c.966 0 1.75.784 1.75 1.75v5.5A1.75 1.75 0 0 1 12.25 15h-8.5"
        "A1.75 1.75 0 0 1 2 13.25v-5.5C2 6.784 2.784 6 3.75 6H4Zm8.25 3.5h-8.5a.25.25 0 0 0-.25.25"
        "v5.5c0 .138.112.25.25.25h8.5a.25.25 0 0 0 .25-.25v-5.5a.25.25 0 0 0-.25-.25ZM10.5 6V4a2.5 2.5 0 1 0-5 0v2Z")

SHADOW = """<filter id="shadow" x="-40%" y="-20%" width="180%" height="150%">
      <feDropShadow dx="0" dy="12" stdDeviation="12" flood-color="#010409" flood-opacity="0.20"/>
      <feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#010409" flood-opacity="0.16"/>
    </filter>"""


# ---------------------------------------------------------------- media

def frames_without_debug_ribbon(gif: Path):
    """Yield (RGB frame, duration ms) with Flutter's DEBUG ribbon painted out.

    The ribbon is a red band across the top-right corner. Everything between the
    corner and the band's inner edge is plain status-bar background, so that
    triangle is filled with the background sampled just left of it.
    """
    im = Image.open(gif)
    w = im.size[0]
    ys, xs = np.mgrid[0:int(w * 0.2), 0:w]
    d = (w - 1 - xs) + ys                       # distance from the corner along the diagonal
    tri = None
    for fr in ImageSequence.Iterator(im):
        a = np.asarray(fr.convert("RGB")).copy()
        top = a[: ys.shape[0]]
        if tri is None:
            red = (top[..., 0] > 150) & (top[..., 1] < 110) & (top[..., 2] < 110)
            if red.sum() < 50:
                raise SystemExit(f"{gif.name}: no DEBUG ribbon found")
            tri = d <= d[red].max() + int(w * 0.02)
        top[tri] = a[2, int(w * 0.72)]
        yield Image.fromarray(a), fr.info.get("duration", 100)


def recording_webp(gif: Path, out: Path):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lines = []
        for i, (fr, ms) in enumerate(frames_without_debug_ribbon(gif)):
            p = tmp / f"{i:04d}.png"
            fr.save(p)
            lines += [f"file '{p.as_posix()}'", f"duration {ms / 1000:.3f}"]
        lines.append(lines[-2])                 # concat demuxer: repeat the last file
        (tmp / "list.txt").write_text("\n".join(lines))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(tmp / "list.txt"), "-vf", "scale=480:-2:flags=lanczos",
                        "-c:v", "libwebp_anim", "-lossless", "0", "-q:v", "80",
                        "-loop", "0", str(out)], check=True)


def video_webp(src: Path, out: Path, seconds: float, fps: int):
    # rendered video is far busier than a UI recording: fewer frames, 400px, q60
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-t", str(seconds), "-i", str(src),
                    "-vf", f"fps={fps},scale=400:-2:flags=lanczos",
                    "-c:v", "libwebp_anim", "-lossless", "0", "-q:v", "60",
                    "-compression_level", "6", "-loop", "0", "-an", str(out)], check=True)


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


# ---------------------------------------------------------------- phone

# Geometry from the drawn screen width (iPhone 16 Pro: 402pt screen, ~62pt display
# corner radius, ~2.45mm side bezel on a 66.6mm wide display).
SW = 240.0
SCREEN_ASPECT = 2622 / 1206
BEZEL, R_SCREEN, RIM = SW * 0.037, SW * 0.154, 1.5
PPAD, CHIP_H = 28.0, 36.0


def phone(fonts, title, kind, webp: bytes, aspect: float) -> str:
    """aspect = media height / width. A full-screen recording fills the screen; a
    9:16 video is centred on black, the way a Reels player shows it."""
    semi, reg = fonts["semibold"], fonts["regular"]
    sh = SW * SCREEN_ASPECT
    mh = min(SW * aspect, sh)
    dw, dh = SW + 2 * BEZEL, sh + 2 * BEZEL
    vw = dw + 2 * PPAD
    x0, y0 = PPAD, PPAD * 0.5
    sx, sy = x0 + BEZEL, y0 + BEZEL
    r_body = R_SCREEN + BEZEL

    ts, ks = 13, 12                              # chip: "title  kind  ↗"
    tw, kw = semi.width(title, ts), reg.width(kind, ks)
    cw = 14 + tw + 8 + kw + 6 + 16 + 10
    cx, cy = (vw - cw) / 2, y0 + dh + PPAD * 0.5 + 4
    base = cy + CHIP_H / 2 + 4.5
    vh = cy + CHIP_H + 4

    iw, ih = SW * 0.31, SW * 0.09                # recordings include the Dynamic Island
    island = "" if mh >= sh - 1 else (
        f'<rect x="{sx + (SW - iw) / 2:.2f}" y="{sy + SW * 0.028:.2f}" width="{iw:.2f}" '
        f'height="{ih:.2f}" rx="{ih / 2:.2f}" fill="#000"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" viewBox="0 0 {vw:.1f} {vh:.1f}" role="img" aria-labelledby="t">
  <title id="t">{escape(title)} ({escape(kind)}) running on a phone</title>
  <defs>
    <clipPath id="screen"><rect x="{sx:.2f}" y="{sy:.2f}" width="{SW:.2f}" height="{sh:.2f}" rx="{R_SCREEN:.2f}"/></clipPath>
    {SHADOW}
    <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{RIM_HI}"/><stop offset="0.5" stop-color="{LINE}"/><stop offset="1" stop-color="{RIM_HI}"/>
    </linearGradient>
  </defs>
  <rect x="{x0:.2f}" y="{y0:.2f}" width="{dw:.2f}" height="{dh:.2f}" rx="{r_body:.2f}" fill="{BODY}" filter="url(#shadow)"/>
  <rect x="{x0 + RIM / 2:.2f}" y="{y0 + RIM / 2:.2f}" width="{dw - RIM:.2f}" height="{dh - RIM:.2f}" rx="{r_body - RIM / 2:.2f}" fill="none" stroke="url(#rim)" stroke-width="{RIM}"/>
  <g clip-path="url(#screen)">
    <rect x="{sx:.2f}" y="{sy:.2f}" width="{SW:.2f}" height="{sh:.2f}" fill="#000"/>
    <image x="{sx:.2f}" y="{sy + (sh - mh) / 2:.2f}" width="{SW:.2f}" height="{mh:.2f}" href="data:image/webp;base64,{b64(webp)}"/>
    {island}
  </g>
  <rect x="{sx:.2f}" y="{sy:.2f}" width="{SW:.2f}" height="{sh:.2f}" rx="{R_SCREEN:.2f}" fill="none" stroke="#010409" stroke-opacity="0.5"/>
  <rect x="{cx + 0.5:.2f}" y="{cy + 0.5:.2f}" width="{cw - 1:.2f}" height="{CHIP_H - 1:.2f}" rx="{(CHIP_H - 1) / 2:.2f}" fill="{BODY}" stroke="{LINE}"/>
  <path fill="{FG}" d="{semi.path(title, cx + 14, base, ts)}"/>
  <path fill="{MUTED}" d="{reg.path(kind, cx + 14 + tw + 8, base, ks)}"/>
  <path fill="{MUTED}" transform="translate({cx + cw - 26:.2f} {cy + (CHIP_H - 16) / 2:.2f})" d="{ARROW}"/>
</svg>
'''


# ---------------------------------------------------------------- walkthrough

STEP_S, FADE = 3.8, 0.45                         # seconds per step, crossfade
WW, WH, BAR, FOOT, WPAD, R = 800.0, 500.0, 36.0, 76.0, 24.0, 12.0


def walkthrough(fonts, url, steps, title) -> str:
    """Screens crossfade on a loop; a caption bar names each step, with a
    stories-style progress line. Without motion, step 1 shows."""
    semi, reg = fonts["semibold"], fonts["regular"]
    n, T = len(steps), len(steps) * STEP_S
    vw, vh = WW + 2 * WPAD, BAR + WH + FOOT + 2 * WPAD
    x0, y0 = WPAD, WPAD * 0.6
    sy, fy = y0 + BAR, y0 + BAR + WH
    f, s = FADE / T * 100, 100 / n

    css = [f".step {{ opacity: 0; animation: show {T}s linear infinite; }}",
           ".step.first { opacity: 1; }",
           f"@keyframes show {{ 0% {{ opacity: 1; }} {s - f:.3f}% {{ opacity: 1; }} {s:.3f}% {{ opacity: 0; }}"
           f" {100 - f:.3f}% {{ opacity: 0; }} 100% {{ opacity: 1; }} }}"]
    gap = 6.0
    seg_w = (WW - 32 - gap * (n - 1)) / n
    segs, screens, captions = [], [], []
    for i, (img, head, sub) in enumerate(steps):
        css.append(f".s{i} {{ animation-delay: {-((n - i) % n) * STEP_S:.2f}s; }}")
        a, b = i * s, (i + 1) * s
        css.append(f".p{i} {{ transform: scaleX(0); animation: p{i} {T}s linear infinite; }}")
        css.append(f"@keyframes p{i} {{ 0%, {a:.3f}% {{ transform: scaleX(0); }}"
                   f" {b:.3f}%, 99.99% {{ transform: scaleX(1); }} 100% {{ transform: scaleX(0); }} }}")
        px = x0 + 16 + i * (seg_w + gap)
        segs.append(f'<rect x="{px:.2f}" y="{fy + 14:.2f}" width="{seg_w:.2f}" height="3" rx="1.5" fill="{LINE}"/>'
                    f'<rect class="p{i}" style="transform-origin: {px:.2f}px 0" x="{px:.2f}" y="{fy + 14:.2f}" '
                    f'width="{seg_w:.2f}" height="3" rx="1.5" fill="{FG}"/>')
        cls = f"step s{i}" + (" first" if i == 0 else "")
        screens.append(f'<image class="{cls}" x="{x0:.2f}" y="{sy:.2f}" width="{WW:.2f}" height="{WH:.2f}" '
                       f'preserveAspectRatio="xMidYMin slice" href="data:image/webp;base64,{b64(img)}"/>')
        hx = x0 + 16 + reg.width(f"{n}/{n}", 12) + 12
        captions.append(f'<g class="{cls}"><path fill="{MUTED}" d="{reg.path(f"{i + 1}/{n}", x0 + 16, fy + 44, 12)}"/>'
                        f'<path fill="{FG}" d="{semi.path(head, hx, fy + 44, 14)}"/>'
                        f'<path fill="{MUTED}" d="{reg.path(sub, hx, fy + 63, 12)}"/></g>')
    css.append(REDUCED_MOTION)

    pill_w = reg.width(url, 12) + 36
    pill_x = x0 + (WW - pill_w) / 2
    body_h = BAR + WH + FOOT
    dots = "".join(f'<circle cx="{x0 + 18 + 16 * k}" cy="{y0 + BAR / 2}" r="5" fill="{LINE}"/>' for k in range(3))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" viewBox="0 0 {vw:.1f} {vh:.1f}" role="img" aria-labelledby="t">
  <title id="t">{escape(title)}</title>
  <style>
    {(chr(10) + "    ").join(css)}
  </style>
  <defs>
    <clipPath id="win"><rect x="{x0:.2f}" y="{y0:.2f}" width="{WW:.2f}" height="{body_h:.2f}" rx="{R}"/></clipPath>
    {SHADOW}
  </defs>
  <rect x="{x0:.2f}" y="{y0:.2f}" width="{WW:.2f}" height="{body_h:.2f}" rx="{R}" fill="{BODY}" filter="url(#shadow)"/>
  <g clip-path="url(#win)">
    {"".join(screens)}
    <line x1="{x0}" y1="{sy:.2f}" x2="{x0 + WW}" y2="{sy:.2f}" stroke="#010409" stroke-opacity="0.6"/>
  </g>
  {dots}
  <rect x="{pill_x:.2f}" y="{y0 + 7:.2f}" width="{pill_w:.2f}" height="{BAR - 14:.2f}" rx="{(BAR - 14) / 2:.2f}" fill="#0d1117" stroke="{LINE}"/>
  <path fill="{MUTED}" transform="translate({pill_x + 10:.2f} {y0 + BAR / 2 - 6:.2f}) scale(0.75)" d="{LOCK}"/>
  <path fill="{MUTED}" d="{reg.path(url, pill_x + 26, y0 + BAR / 2 + 4.2, 12)}"/>
  {"".join(segs)}
  {"".join(captions)}
  <rect x="{x0 + 0.5:.2f}" y="{y0 + 0.5:.2f}" width="{WW - 1:.2f}" height="{body_h - 1:.2f}" rx="{R - 0.5}" fill="none" stroke="{LINE}"/>
</svg>
'''


def app_window(fonts, title, img: bytes, aspect: float, alt: str) -> str:
    """A desktop-app window (dark chrome, title centred) around one screenshot."""
    reg = fonts["regular"]
    wh = WW * aspect
    vw, vh = WW + 2 * WPAD, BAR + wh + 2 * WPAD
    x0, y0 = WPAD, WPAD * 0.6
    body_h = BAR + wh
    dots = "".join(f'<circle cx="{x0 + 18 + 16 * k}" cy="{y0 + BAR / 2}" r="5" fill="{LINE}"/>' for k in range(3))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" viewBox="0 0 {vw:.1f} {vh:.1f}" role="img" aria-labelledby="t">
  <title id="t">{escape(alt)}</title>
  <style>
    .rise {{ animation: rise 700ms cubic-bezier(0.2, 0.8, 0.2, 1) both; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} }}
    {REDUCED_MOTION}
  </style>
  <defs>
    <clipPath id="win"><rect x="{x0:.2f}" y="{y0:.2f}" width="{WW:.2f}" height="{body_h:.2f}" rx="{R}"/></clipPath>
    {SHADOW}
  </defs>
  <g class="rise">
  <rect x="{x0:.2f}" y="{y0:.2f}" width="{WW:.2f}" height="{body_h:.2f}" rx="{R}" fill="{BODY}" filter="url(#shadow)"/>
  <g clip-path="url(#win)">
    <image x="{x0:.2f}" y="{y0 + BAR:.2f}" width="{WW:.2f}" height="{wh:.2f}" href="data:image/webp;base64,{b64(img)}"/>
    <line x1="{x0}" y1="{y0 + BAR:.2f}" x2="{x0 + WW}" y2="{y0 + BAR:.2f}" stroke="#010409" stroke-opacity="0.6"/>
  </g>
  {dots}
  <path fill="{MUTED}" d="{reg.path(title, x0 + (WW - reg.width(title, 12)) / 2, y0 + BAR / 2 + 4.2, 12)}"/>
  <rect x="{x0 + 0.5:.2f}" y="{y0 + 0.5:.2f}" width="{WW - 1:.2f}" height="{body_h - 1:.2f}" rx="{R - 0.5}" fill="none" stroke="{LINE}"/>
  </g>
</svg>
'''


def webp_bytes(path: Path) -> bytes:
    buf = io.BytesIO()
    Image.open(path).convert("RGB").save(buf, "WEBP", quality=82, method=6)
    return buf.getvalue()


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", required=True, type=Path)
    ap.add_argument("--only", help="build one slug (or 'ajaia-walkthrough')")
    args = ap.parse_args()
    fonts = {"semibold": Face(args.fonts / "MonaSans-SemiBold.ttf"),
             "regular": Face(args.fonts / "MonaSans-Regular.ttf")}
    out = ROOT / "assets/showcase"
    out.mkdir(parents=True, exist_ok=True)

    def save(name, svg):
        (out / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"{name}: {len(svg) // 1024} KB")

    with tempfile.TemporaryDirectory() as tmp:
        for slug, title, kind, src in PHONES:
            if args.only and args.only != slug:
                continue
            webp = Path(tmp) / f"{slug}.webp"
            if isinstance(src, tuple):
                video_webp(MEDIA / src[0], webp, src[1], src[2])
            else:
                gif = Path(tmp) / f"{slug}.gif"
                urllib.request.urlretrieve(src, gif)
                recording_webp(gif, webp)
            w, h = Image.open(webp).size
            save(slug, phone(fonts, title, kind, webp.read_bytes(), h / w))

    if not args.only or args.only == "happyclip-studio":
        src = MEDIA / "happyclip-episode-board.png"
        w, h = Image.open(src).size
        save("happyclip-studio", app_window(
            fonts, "HappyClip Studio", webp_bytes(src), h / w,
            "HappyClip Studio Episode Board: each short's progress through the workflow, with its next action"))

    if not args.only or args.only == "ajaia-walkthrough":
        steps = [(webp_bytes(MEDIA / "ajaia" / f"{name}.webp"), head, sub)
                 for name, head, sub in AJAIA_STEPS]
        save("ajaia-walkthrough", walkthrough(
            fonts, AJAIA_URL, steps,
            "Ajaia Docs walkthrough: sign in, documents, editor with autosave, sharing, view-only mode"))


if __name__ == "__main__":
    main()
