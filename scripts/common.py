"""Shared helpers for the clip-studio scripts: tool discovery, shell runner, caption masking."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

W, H = 1080, 1920


def _has_filters(ff, names):
    try:
        out = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return False
    return all(re.search(rf"\s{n}\s", out) for n in names)


def ffmpeg():
    """An ffmpeg that can burn text. Homebrew's default build has no libass, so prefer ffmpeg-full when it exists."""
    cands = [os.environ.get("CLIP_FFMPEG"), "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", "/usr/local/opt/ffmpeg-full/bin/ffmpeg", shutil.which("ffmpeg")]
    cands = [c for c in cands if c and Path(c).exists()]
    for c in cands:
        if _has_filters(c, ["subtitles", "drawtext"]):
            return c
    if cands:
        return cands[-1]
    sys.exit("ffmpeg not found. Install one with libass (macOS: brew install ffmpeg-full).")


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
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode:
        err = r.stderr if isinstance(r.stderr, str) else r.stderr.decode("utf-8", "replace")
        sys.exit(f"failed: {' '.join(map(str, cmd))[:300]}\n{err[-1500:]}")
    return r


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
                        "-of", "json", str(path)], capture_output=True, text=True)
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
