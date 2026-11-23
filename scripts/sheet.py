"""Look at the picture before choosing or approving anything. Makes one image of timestamped frames.

usage:
  python3 sheet.py <video> <start> <end> [--every 3] [--out sheet.jpg] [--grid]
      frames from <start> to <end>, one every N seconds, each stamped with its time
      --grid draws a 100-pixel grid over a single frame at <start>: read off the facecam box or a blur box as [x, y, w, h]
  python3 sheet.py <finished short.mp4>            whole file, one frame every 2.5 s: the review sheet for a rendered short

Sheets are written to jobs/_sheets/ in the project (or --out). Read the image with the Read tool.
A sheet costs seconds; a wrong render costs minutes.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    a = sys.argv[1:]; video = a[0]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    pos = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] not in ("--every", "--out")]
    ff = common.ffmpeg()
    import tempfile
    # In a project (a folder with jobs/), sheets go to jobs/_sheets/: inside the project, but out of media/ so they never get posted.
    d = Path("jobs/_sheets") if Path("jobs").is_dir() else Path(tempfile.gettempdir()) / "clip-studio-sheets"
    d.mkdir(parents=True, exist_ok=True)
    out = opt("--out", str(d / (Path(video).stem + ("-grid" if "--grid" in a else "-sheet") + ".jpg")))
    if "--grid" in a:
        common.sh([ff, "-v", "error", "-y", "-ss", pos[0], "-i", video, "-frames:v", "1",
                   "-vf", "drawgrid=w=100:h=100:t=1:c=red@0.6,drawtext=text='grid 100px':fontsize=24:fontcolor=yellow:box=1:boxcolor=black" + common.drawtext_font(), out])
    else:
        s = float(pos[0]) if pos else 0.0
        e = float(pos[1]) if len(pos) > 1 else common.duration(video)
        every = float(opt("--every", 3 if pos else 2.5))
        tall = any(st.get("height", 0) > st.get("width", 0) for st in common.probe(video).get("streams", []) if st.get("width"))
        n = max(1, int((e - s) / every) + 1); cols = min(6 if tall else 8, n); rows = (n + cols - 1) // cols
        scale = "324:-2" if tall else "400:-2"   # tall = a finished short: big enough to read the title box and captions
        vf = (f"fps=1/{every},scale={scale},drawtext=text='%{{pts\\:hms\\:{s}}}':fontsize=20:fontcolor=yellow:box=1:boxcolor=black{common.drawtext_font()},"
              f"tile={cols}x{rows}")
        common.sh([ff, "-v", "error", "-y", "-ss", f"{s}", "-t", f"{e - s}", "-i", video, "-vf", vf, "-frames:v", "1", out])
    print(out)
