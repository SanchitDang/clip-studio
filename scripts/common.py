"""Shared helpers for the clip-studio scripts: tool discovery, shell runner, caption masking."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

W, H = 1080, 1920
WIN = sys.platform == "win32"
PY = "python" if WIN else "python3"   # what launches Python here; used in the hints the scripts print

if WIN:
    # Windows consoles and redirected logs default to a legacy code page; titles, captions and post text contain emoji.
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _has_filters(ff, names):
    try:
        out = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10).stdout
    except Exception:
        return False
    return all(re.search(rf"\s{n}\s", out) for n in names)


def _win_ffmpegs():
    """Usual places a full ffmpeg build lands on Windows, for when the one on PATH is missing or cannot burn text."""
    env = os.environ.get
    dirs = [Path(env("LOCALAPPDATA", "")) / "Microsoft/WinGet/Links", Path(env("ProgramData", "C:/ProgramData")) / "chocolatey/bin",
            Path.home() / "scoop/shims", Path(env("ProgramFiles", "C:/Program Files")) / "ffmpeg/bin", Path("C:/ffmpeg/bin")]
    return [str(d / "ffmpeg.exe") for d in dirs]


def ffmpeg():
    """An ffmpeg that can burn text. Homebrew's default build has no libass, so prefer ffmpeg-full when it exists.
    On Windows the one on PATH is tried first, then the usual install folders."""
    if WIN:
        cands = [os.environ.get("CLIP_FFMPEG"), shutil.which("ffmpeg")] + _win_ffmpegs()
    else:
        cands = [os.environ.get("CLIP_FFMPEG"), "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", "/usr/local/opt/ffmpeg-full/bin/ffmpeg", shutil.which("ffmpeg")]
    cands = [c for c in cands if c and Path(c).exists()]
    for c in cands:
        if _has_filters(c, ["subtitles", "drawtext"]):
            return c
    if cands:
        return (shutil.which("ffmpeg") or cands[0]) if WIN else cands[-1]
    sys.exit("ffmpeg not found. Install one with libass (macOS: brew install ffmpeg-full; Windows: a full build such as gyan.dev's, e.g. winget install Gyan.FFmpeg).")


def filter_path(p):
    """A file path as it must be written inside an ffmpeg filter string (subtitles='...', fontfile='...').
    The filter parser reads ':' as an option separator and a backslash as an escape, so on Windows
    C:\\clips\\x.ass has to be written C\\:/clips/x.ass. Backslashes are path separators only on Windows, so only there are they turned."""
    s = str(p)
    if WIN:
        s = s.replace("\\", "/")
    return s.replace(":", "\\:")


def list_path(p):
    """A file path as it must be written in an ffmpeg concat list: forward slashes on Windows (a backslash is an escape there)."""
    return Path(p).as_posix() if WIN else str(p)


def drawtext_font():
    """Extra drawtext option naming a font file. macOS and Linux builds find a default face through fontconfig;
    Windows builds usually have no fontconfig set up, so point drawtext at a font that ships with Windows."""
    if not WIN:
        return ""
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in ["arial.ttf", "segoeui.ttf", "tahoma.ttf", "verdana.ttf"]:
        if (fonts / name).exists():
            return f":fontfile='{filter_path(fonts / name)}'"
    return ""


def whisper_model():
    env = os.environ.get("CLIP_WHISPER_MODEL")
    if env and Path(env).exists():
        return env
    d = Path.home() / ".cache/whisper-cpp"
    for name in ["ggml-large-v3-turbo-q5_0.bin", "ggml-large-v3-turbo.bin", "ggml-medium.bin", "ggml-small.bin", "ggml-base.bin"]:
        if (d / name).exists():
            return str(d / name)
    found = sorted(d.glob("ggml-*.bin")) if d.exists() else []
    return str(found[0]) if found else None


def sh(cmd, **kw):
    if kw.get("text"):   # tool output is UTF-8 (titles with emoji, whisper words); the Windows default code page is not
        kw.setdefault("encoding", "utf-8"); kw.setdefault("errors", "replace")
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode:
        err = r.stderr if isinstance(r.stderr, str) else r.stderr.decode("utf-8", "replace")
        sys.exit(f"failed: {' '.join(map(str, cmd))[:300]}\n{err[-1500:]}")
    return r


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
                        "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return json.loads(r.stdout or "{}")


def duration(path):
    return float(probe(path).get("format", {}).get("duration", 0) or 0)


def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def hms(t):
    t = int(t); return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


# Caption masking. Slurs are always masked on screen and silenced in the audio; hard swears are masked on screen only.
# The word lists follow the GTA 6 Clip Desk plugin (MIT, Bodila51), which this pipeline grew out of.
SLURS = re.compile(r"\b(nigg\w*|n[i1]gg?a\w*|f[a@]gg?\w*|retard\w*|tranny\w*|chink\w*|spic\w*|kike\w*)\b", re.I)
SWEARS = re.compile(r"\b(fuck\w*|motherfuck\w*|shit\w*|bitch\w*|cunt\w*|dick\w*|pussy\w*|asshole\w*|bastard\w*|whore\w*|slut\w*)\b", re.I)


def _mask(m):
    w = m.group(0)
    return w[0] + "*" * (len(w) - 1)


def clean(s, profanity=False):
    s = SLURS.sub(_mask, s)
    return s if profanity else SWEARS.sub(_mask, s)


def esc(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def project_root(job):
    """jobs/<id>/ lives in the project root; media/ sits beside jobs/."""
    return Path(job).resolve().parent.parent
