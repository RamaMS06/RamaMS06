"""Turn screencast frames (sent only on paint) into constant-fps clips.

python assemble.py rec out   ->  out/t1.mp4 ... (1920x1200, 30 fps, h264) + out/timeline.json
"""
import json
import subprocess
import sys
from pathlib import Path

rec, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(exist_ok=True)
FPS = 30
markers = json.loads((rec / "markers.json").read_text())
timeline = []
for take in sorted(p.name for p in rec.iterdir() if p.is_dir()):
    meta = json.loads((rec / take / "frames.json").read_text())
    frames = meta["frames"]
    t_start, t_end = frames[0]["t"], meta["end"]
    lst = out / f"{take}.txt"
    lines = []
    for i, f in enumerate(frames):
        nxt = frames[i + 1]["t"] if i + 1 < len(frames) else t_end
        lines.append(f"file '{Path(f['file']).resolve().as_posix()}'\nduration {max(nxt - f['t'], 0.001):.4f}")
    lines.append(f"file '{Path(frames[-1]['file']).resolve().as_posix()}'")
    lst.write_text("\n".join(lines) + "\n")
    mp4 = out / f"{take}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"fps={FPS},scale=1920:1200:flags=lanczos,format=yuv420p",
                    "-c:v", "libx264", "-crf", "16", "-preset", "slow", str(mp4)], check=True)
    dur = t_end - t_start
    timeline.append({"take": take, "duration": round(dur, 3),
                     "marks": [{"label": m["label"], "at": round(m["t"] - t_start, 3)} for m in markers if m["take"] == take]})
    print(take, f"{dur:.2f}s")
(out / "timeline.json").write_text(json.dumps(timeline, indent=1))
