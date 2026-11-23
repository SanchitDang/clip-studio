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
     "a full build from gyan.dev (winget install Gyan.FFmpeg), on PATH or named in CLIP_FFMPEG" if common.WIN else
     "macOS: brew install ffmpeg-full  (then it is picked up automatically, or set CLIP_FFMPEG)")
line(bool(shutil.which("ffprobe")), "ffprobe", shutil.which("ffprobe") or "not found", "comes with ffmpeg")
line(bool(shutil.which("yt-dlp")), "yt-dlp", shutil.which("yt-dlp") or "not found",
     "winget install yt-dlp.yt-dlp, or yt-dlp.exe from github.com/yt-dlp/yt-dlp/releases in a folder on PATH" if common.WIN else "brew install yt-dlp")
line(bool(shutil.which("whisper-cli")), "whisper-cli", shutil.which("whisper-cli") or "not found",
     "unzip a whisper-bin-win-cuda-*-x64.zip (NVIDIA) or whisper-bin-x64.zip from github.com/ggml-org/whisper.cpp/releases and add its folder to PATH"
     if common.WIN else "brew install whisper-cpp")
m = common.whisper_model()
line(bool(m), "whisper model", m or "none in ~/.cache/whisper-cpp",
     "download ggml-large-v3-turbo-q5_0.bin from huggingface.co/ggerganov/whisper.cpp into ~/.cache/whisper-cpp/"
     + (f"  (that is {Path.home() / '.cache' / 'whisper-cpp'})" if common.WIN else ""))
try:
    import numpy  # noqa
    line(True, "numpy", numpy.__version__)
except Exception:
    line(False, "numpy", "not importable", f"{common.PY} -m pip install numpy")
if common.WIN:
    # No fc-list on Windows: look for the font files themselves, system-wide and per-user. ffmpeg's libass finds them by name.
    import os
    dirs = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts"]
    for f, files in [("Impact", ["impact.ttf"]), ("Arial Black", ["ariblk.ttf"])]:
        hit = next((d / n for d in dirs for n in files if (d / n).exists()), None)
        line(bool(hit), f"font {f}", str(hit) if hit else f"{files[0]} not in {dirs[0]}",
             "install the font (Settings > Personalisation > Fonts), or captions fall back to a default face")
else:
    fonts = subprocess.run(["fc-list"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout if shutil.which("fc-list") else ""
    for f in ["Impact", "Arial Black"]:
        line(f in fonts or not fonts, f"font {f}", "found" if f in fonts else ("fc-list unavailable, not checked" if not fonts else "missing"),
             "install the font, or captions fall back to a default face")
print("READY" if ok else "NOT READY")
sys.exit(0 if ok else 1)
