"""Check the machine before any work starts, so a missing tool fails here and not halfway through a render.

usage: python3 env.py
"""
import shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

ok = True


def line(good, name, detail, fix=""):
    global ok
    ok = ok and good
    print(f"{'OK  ' if good else 'MISS'} {name}: {detail}" + (f"\n     fix: {fix}" if not good and fix else ""))


ff = common.ffmpeg()
line(common._has_filters(ff, ["subtitles", "drawtext"]), "ffmpeg with burned-in text", ff,
     "macOS: brew install ffmpeg-full  (then it is picked up automatically, or set CLIP_FFMPEG)")
line(bool(shutil.which("ffprobe")), "ffprobe", shutil.which("ffprobe") or "not found", "comes with ffmpeg")
line(bool(shutil.which("yt-dlp")), "yt-dlp", shutil.which("yt-dlp") or "not found", "brew install yt-dlp")
line(bool(shutil.which("whisper-cli")), "whisper-cli", shutil.which("whisper-cli") or "not found", "brew install whisper-cpp")
m = common.whisper_model()
line(bool(m), "whisper model", m or "none in ~/.cache/whisper-cpp",
     "download ggml-large-v3-turbo-q5_0.bin from huggingface.co/ggerganov/whisper.cpp into ~/.cache/whisper-cpp/")
try:
    import numpy  # noqa
    line(True, "numpy", numpy.__version__)
except Exception:
    line(False, "numpy", "not importable", "python3 -m pip install numpy")
fonts = subprocess.run(["fc-list"], capture_output=True, text=True).stdout if shutil.which("fc-list") else ""
for f in ["Impact", "Arial Black"]:
    line(f in fonts or not fonts, f"font {f}", "found" if f in fonts else ("fc-list unavailable, not checked" if not fonts else "missing"),
         "install the font, or captions fall back to a default face")
print("READY" if ok else "NOT READY")
sys.exit(0 if ok else 1)
