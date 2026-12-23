"""Build the animated showcase images on the profile README.

  assets/showcase/{slug}.svg            phone mockups: a vector phone frame (iPhone 16 Pro
                                        proportions) playing a demo, with a label chip
  assets/showcase/ajaia-walkthrough.svg a browser window stepping through Ajaia Docs
  assets/showcase/happyclip-studio.svg  HappyClip Studio recorded from the running app, captioned
                                        per scene, with the stack it is built with
  assets/showcase/buma-ui-docs.svg      the same for the two BUMA design-system sites, in a browser
  assets/showcase/widgetbook.svg        window (scripts/buma/record.mjs records them)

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
import json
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

# Recorded from the running app (scripts/happyclip/record.mjs): three takes in
# media/happyclip/, joined with a short crossfade. Scene marks come from timeline.json.
HAPPYCLIP_SCENES = {
    "welcome": ("Open HappyClip Studio", "A Tauri desktop app: Rust underneath, React and TypeScript on screen."),
    "connect": ("Bring your own agent", "Claude Code, Codex, Gemini CLI or any ACP agent runs the pipeline."),
    "board": ("Every episode, every gate", "Progress comes from the files the pipeline writes, so it matches the repo."),
    "episode": ("One gate at a time", "Each step stops for approval. The voice-over speaks in my own voice."),
    "new": ("Start from a niche", "Topic, hook, research and script for up to ten videos at once."),
    "styles": ("107 animation styles", "Named looks and a catalog the plugin renders with Remotion."),
    "hotclip": ("Cut the hottest moments", "Long videos and streams become vertical shorts with word-by-word subtitles."),
}
HAPPYCLIP_STACK = ["Tauri", "Rust", "React", "TypeScript", "Remotion", "Claude Code plugin"]

# The BUMA design-system sites, recorded the same way (scripts/buma/record.mjs). Both repos
# are internal: they run locally with login off, and only the recording is published.
# slug: (media folder, address bar text, lock icon, captions per scene mark, stack, title)
WORK_SITES = {
    "buma-ui-docs": ("buma-ui-docs", "BUMA-UI Docs · internal", False, {
        "home": ("BSpace Design System docs", "The docs site for BUMA's design system, built in React with MDX pages."),
        "components": ("Every component in one place", "Web and mobile components, each with guidelines, usage and status."),
        "button": ("Guidelines first", "Anatomy and variants, with the Design, Vue and Flutter status on top."),
        "platforms": ("A tab per platform", "Resources, usage and attributes for the Web and Mobile code."),
        "tokens": ("Design tokens", "Colour, type, spacing and more, shared by web and mobile."),
        "i18n": ("English and Bahasa Indonesia", "Every page switches language in place."),
        "search": ("Search everything", "Ctrl+K finds a component and each section inside it."),
    }, ["React", "TypeScript", "Vite", "MDX", "SCSS tokens", "Azure Pipelines"],
        "BUMA-UI Docs, recorded from the site: the home page, the components, the Button guidelines and "
        "its Web tab, design tokens, switching to Bahasa Indonesia, and search. Built with React, "
        "TypeScript, Vite, MDX, SCSS tokens and Azure Pipelines."),
    "widgetbook": ("widgetbook", "buma-ui-widgetbook.web.app", True, {
        "components": ("54 Flutter components", "A React docs site for the Flutter library, grouped by atomic level."),
        "preview": ("The real widget, live", "Each page runs the component in Flutter web, in portrait or landscape."),
        "code": ("Code to copy", "The same variant as Dart, ready to paste."),
        "color": ("Colour from the tokens", "Palettes come from the design tokens; click one to copy its Flutter token."),
        "wireframe": ("Wireframe to code", "Paste a Figma frame and get the matching BUMA components with code."),
        "search": ("Search, then preview", "Ctrl+K finds a component; UIChartDonut opens with its live chart."),
    }, ["Flutter web", "React", "TypeScript", "Vite", "Design tokens", "Firebase Hosting"],
        "BUMA Widgetbook, recorded from the site: 54 Flutter components, UIButton running live in "
        "Flutter web with its code, the colour palette, wireframe to code, and search opening "
        "UIChartDonut. Built with Flutter web, React, TypeScript, Vite, design tokens and Firebase Hosting."),
}
XFADE, REC_FPS = 0.4, 20          # 20 fps: every frame is exactly 50 ms, so captions never drift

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


def join_takes(folder: Path, out_webp: Path, width: int, quality: int, captions, font_dir: Path):
    """Crossfade the takes into one loop with the caption bar drawn into every frame.

    The captions used to be SVG text timed with CSS, but a browser pauses an animated
    image while it is scrolled out of view and keeps CSS time running, so the two drifted
    apart. Drawn into the frames, they cannot. Returns the scene count and loop length."""
    takes = json.loads((folder / "timeline.json").read_text())
    inputs, filters, scenes = [], [], []
    offset, prev = 0.0, "[0:v]"
    for k, t in enumerate(takes):
        inputs += ["-i", str(folder / t["file"])]
        start = offset - (XFADE if k else 0)
        scenes += [(m["label"], max(start + m["at"], 0) if (k or j) else 0.0)
                   for j, m in enumerate(t["marks"])]
        if k:
            filters.append(f"{prev}[{k}:v]xfade=transition=fade:duration={XFADE}:offset={start:.3f}[v{k}]")
            prev = f"[v{k}]"
        offset = start + t["duration"]
    total = round(offset * REC_FPS) / REC_FPS
    vh = round(width * WH / WW / 2) * 2
    filters.append(f"{prev}fps={REC_FPS},scale={width}:{vh}:flags=lanczos,trim=duration={total},format=rgb24[out]")
    k = width / WW
    fh = round(FOOT * k)
    n, fade = len(scenes), 0.25
    bounds = [(s, scenes[i + 1][1] if i + 1 < n else total) for i, (_, s) in enumerate(scenes)]

    # One caption image per scene (the progress line is drawn per frame on top)
    from PIL import ImageDraw, ImageFont
    semi = lambda px: ImageFont.truetype(str(font_dir / "MonaSans-SemiBold.ttf"), round(px * k))
    reg = lambda px: ImageFont.truetype(str(font_dir / "MonaSans-Regular.ttf"), round(px * k))
    hx = (16 + reg(12).getlength(f"{n}/{n}") / k + 12) * k
    cards = []
    for i, (label, _) in enumerate(scenes):
        head, sub = captions[label]
        im = Image.new("RGB", (width, fh), BODY)
        d = ImageDraw.Draw(im)
        d.text((16 * k, 44 * k), f"{i + 1}/{n}", font=reg(12), fill=MUTED, anchor="ls")
        d.text((hx, 44 * k), head, font=semi(14), fill=FG, anchor="ls")
        d.text((hx, 63 * k), sub, font=reg(12), fill=MUTED, anchor="ls")
        cards.append(np.asarray(im, dtype=np.float32))
    gap = 6.0
    seg_w = (WW - 32 - gap * (n - 1)) / n
    line_rgb, fg_rgb = (np.array(Image.new("RGB", (1, 1), c)).reshape(3) for c in (LINE, FG))

    def footer(t: float) -> np.ndarray:
        i = max(j for j, (a, _) in enumerate(bounds) if t >= a - 1e-6)
        a, b = bounds[i]
        img = cards[i]
        if t > b - fade:                       # crossfade into the next caption (or the first, at the loop)
            w = (t - (b - fade)) / fade
            img = img * (1 - w) + cards[(i + 1) % n] * w
        img = img.astype(np.uint8).copy()
        y0, y1 = round(14 * k), round(17 * k)
        for j, (sa, sb) in enumerate(bounds):
            x = round((16 + j * (seg_w + gap)) * k)
            w = round(seg_w * k)
            img[y0:y1, x:x + w] = line_rgb
            done = 1.0 if t >= sb else max(0.0, (t - sa) / (sb - sa))
            if done > 0:
                img[y0:y1, x:x + round(w * done)] = fg_rgb
        img[0:max(1, round(k))] = (img[0:max(1, round(k))] * 0.4).astype(np.uint8)   # hairline under the video
        return img

    dec = subprocess.Popen(["ffmpeg", "-v", "error", *inputs, "-filter_complex", ";".join(filters),
                            "-map", "[out]", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{width}x{vh + fh}", "-r", str(REC_FPS), "-i", "-",
                            "-c:v", "libwebp_anim", "-lossless", "0", "-q:v", str(quality),
                            "-compression_level", "6", "-loop", "0", str(out_webp)], stdin=subprocess.PIPE)
    size, f = width * vh * 3, 0
    while (buf := dec.stdout.read(size)) and len(buf) == size:
        frame = np.frombuffer(buf, np.uint8).reshape(vh, width, 3)
        enc.stdin.write(np.vstack([frame, footer(f / REC_FPS)]).tobytes())
        f += 1
    enc.stdin.close()
    if dec.wait() or enc.wait():
        raise SystemExit("ffmpeg failed while building " + out_webp.name)
    return scenes, total


def app_recording(fonts, webp: bytes, stack, title, url=None, lock=True) -> str:
    """A recording (with its caption bar drawn in, see join_takes) in a window, and the
    stack it is built with underneath. A desktop app draws its own title bar; a website
    (url given) gets a browser bar with that address."""
    semi, reg = fonts["semibold"], fonts["regular"]
    x0, y0 = WPAD, WPAD * 0.6
    bar = BAR if url else 0.0
    sy = y0 + bar
    body_h = bar + WH + FOOT

    # "Built with" row of chips, centred under the window
    ch, cpad, cgap = 26.0, 11.0, 8.0
    label = "Built with"
    widths = [semi.width(s, 12) + 2 * cpad for s in stack]
    row_w = reg.width(label, 12) + 12 + sum(widths) + cgap * (len(stack) - 1)
    cx = x0 + (WW - row_w) / 2
    cy = y0 + body_h + 18
    chips = [f'<path fill="{MUTED}" d="{reg.path(label, cx, cy + 17, 12)}"/>']
    cx += reg.width(label, 12) + 12
    for s, w in zip(stack, widths):
        chips.append(f'<rect x="{cx:.2f}" y="{cy:.2f}" width="{w:.2f}" height="{ch}" rx="{ch / 2}" fill="{BODY}" stroke="{LINE}"/>'
                     f'<path fill="{FG}" d="{semi.path(s, cx + cpad, cy + 17, 12)}"/>')
        cx += w + cgap
    vw, vh = WW + 2 * WPAD, cy + ch + WPAD

    chrome = ""
    if url:   # browser bar: three dots and a centred address pill, as in walkthrough()
        icon_w = 16 if lock else 0
        pill_w = reg.width(url, 12) + 20 + icon_w
        pill_x = x0 + (WW - pill_w) / 2
        chrome = "".join(f'<circle cx="{x0 + 18 + 16 * k}" cy="{y0 + BAR / 2}" r="5" fill="{LINE}"/>' for k in range(3))
        chrome += (f'<rect x="{pill_x:.2f}" y="{y0 + 7:.2f}" width="{pill_w:.2f}" height="{BAR - 14:.2f}" '
                   f'rx="{(BAR - 14) / 2:.2f}" fill="#0d1117" stroke="{LINE}"/>')
        if lock:
            chrome += f'<path fill="{MUTED}" transform="translate({pill_x + 10:.2f} {y0 + BAR / 2 - 6:.2f}) scale(0.75)" d="{LOCK}"/>'
        chrome += f'<path fill="{MUTED}" d="{reg.path(url, pill_x + 10 + icon_w, y0 + BAR / 2 + 4.2, 12)}"/>'
        chrome += f'<line x1="{x0}" y1="{sy:.2f}" x2="{x0 + WW}" y2="{sy:.2f}" stroke="#010409" stroke-opacity="0.6"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" viewBox="0 0 {vw:.1f} {vh:.1f}" role="img" aria-labelledby="t">
  <title id="t">{escape(title)}</title>
  <defs>
    <clipPath id="win"><rect x="{x0:.2f}" y="{y0:.2f}" width="{WW:.2f}" height="{body_h:.2f}" rx="{R}"/></clipPath>
    {SHADOW}
  </defs>
  <rect x="{x0:.2f}" y="{y0:.2f}" width="{WW:.2f}" height="{body_h:.2f}" rx="{R}" fill="{BODY}" filter="url(#shadow)"/>
  <g clip-path="url(#win)">
    <image x="{x0:.2f}" y="{sy:.2f}" width="{WW:.2f}" height="{WH + FOOT:.2f}" preserveAspectRatio="none" href="data:image/webp;base64,{b64(webp)}"/>
  </g>
  {chrome}
  <rect x="{x0 + 0.5:.2f}" y="{y0 + 0.5:.2f}" width="{WW - 1:.2f}" height="{body_h - 1:.2f}" rx="{R - 0.5}" fill="none" stroke="{LINE}"/>
  {"".join(chips)}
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
    ap.add_argument("--only", help="build one slug (or 'ajaia-walkthrough', 'happyclip-studio')")
    ap.add_argument("--width", type=int, default=1000, help="HappyClip recording width in px")
    ap.add_argument("--quality", type=int, default=82, help="HappyClip recording WebP quality")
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
        with tempfile.TemporaryDirectory() as tmp:
            webp = Path(tmp) / "happyclip.webp"
            scenes, total = join_takes(MEDIA / "happyclip", webp, args.width, args.quality,
                                       HAPPYCLIP_SCENES, args.fonts)
            print("happyclip scenes:", [(l, round(s, 2)) for l, s in scenes], f"loop {total}s")
            save("happyclip-studio", app_recording(
                fonts, webp.read_bytes(), HAPPYCLIP_STACK,
                "HappyClip Studio walkthrough: welcome, connect an agent, the episode board, an episode's "
                "voice-over gate, new episodes, 107 animation styles and Hot-Clip. Built with Tauri, Rust, "
                "React, TypeScript, Remotion and a Claude Code plugin."))

    for slug, (folder, url, lock, captions, stack, title) in WORK_SITES.items():
        if args.only and args.only != slug:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            webp = Path(tmp) / f"{slug}.webp"
            scenes, total = join_takes(MEDIA / folder, webp, args.width, args.quality, captions, args.fonts)
            print(f"{slug} scenes:", [(l, round(s, 2)) for l, s in scenes], f"loop {total}s")
            save(slug, app_recording(fonts, webp.read_bytes(), stack, title, url=url, lock=lock))

    if not args.only or args.only == "ajaia-walkthrough":
        steps = [(webp_bytes(MEDIA / "ajaia" / f"{name}.webp"), head, sub)
                 for name, head, sub in AJAIA_STEPS]
        save("ajaia-walkthrough", walkthrough(
            fonts, AJAIA_URL, steps,
            "Ajaia Docs walkthrough: sign in, documents, editor with autosave, sharing, view-only mode"))


if __name__ == "__main__":
    main()
