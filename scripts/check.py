"""Check a finished short before it is shown to anyone. Prints one PASS / WARN / FAIL line per check.

usage: python3 check.py <short.mp4> [--min 7] [--max 60] [--banned "word,word"]
Reads <short>.json beside the clip (written by render.py) for the title and post text. Exit code 1 on any FAIL.

FAIL means fix and re-render. WARN means look at it and decide; say so when handing the short over.
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

BANNED = ["leak", "leaked build", "play early", "early access download", "free download", "crack", "piracy", "mod menu", "money glitch", "afk bot"]


def run(args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    clip = Path(a[0])
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    lo, hi = float(opt("--min", 7)), float(opt("--max", 60))
    banned = BANNED + [w.strip().lower() for w in opt("--banned", "").split(",") if w.strip()]
    res = []
    add = lambda level, name, detail="": res.append((level, name, detail))
    if not clip.exists():
        sys.exit(f"FAIL file not found: {clip}")
    ff = common.ffmpeg()
    p = common.probe(clip); st = p.get("streams", [])
    v = next((s for s in st if s.get("codec_type") == "video"), None)
    au = next((s for s in st if s.get("codec_type") == "audio"), None)
    dur = float(p.get("format", {}).get("duration", 0) or 0)
    add("PASS" if v and (v["width"], v["height"]) == (1080, 1920) else "FAIL", "resolution 1080x1920", f"{v['width']}x{v['height']}" if v else "no video")
    try:
        n, d = v["r_frame_rate"].split("/"); fps = float(n) / float(d)
    except Exception:
        fps = 0
    add("PASS" if 29 <= fps <= 31 else "FAIL", "fps about 30", f"{fps:.2f}")
    add("PASS" if au else "FAIL", "has audio")
    add("PASS" if lo <= dur <= hi else "FAIL", f"duration {lo:g}-{hi:g}s", f"{dur:.1f}s")

    # loudness and peaks, measured on the finished file: the AAC encode can add overs the mix did not have
    err = run([ff, "-hide_banner", "-nostats", "-i", str(clip), "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = err[err.rfind("Summary:"):] if "Summary:" in err else ""
    mi = re.search(r"I:\s+(-?[\d.]+) LUFS", tail); mp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    if mi:
        lufs = float(mi.group(1))
        add("PASS" if abs(lufs + 14) <= 2 else "FAIL", "loudness within 2 LU of -14 LUFS", f"{lufs:.1f} LUFS")
    if mp:
        pk = float(mp.group(1))
        add("PASS" if pk <= -1.0 else "WARN", "true peak at or under -1 dBTP", f"{pk:.1f} dBTP")

    # picture and sound problems a viewer notices in the first second
    err = run([ff, "-hide_banner", "-nostats", "-i", str(clip), "-vf", "blackdetect=d=0.3:pix_th=0.10", "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)
    add("PASS" if not blacks else "WARN", "no black frames", ", ".join(f"{float(s):.1f}-{float(e):.1f}s" for s, e in blacks[:3]))
    err = run([ff, "-hide_banner", "-nostats", "-i", str(clip), "-af", "silencedetect=n=-35dB:d=0.25", "-vn", "-f", "null", "-"])
    sil = sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", err))
    frac = sil / dur if dur else 0
    add("FAIL" if frac > 0.40 else "WARN" if frac > 0.25 else "PASS", "not mostly silence", f"{frac * 100:.0f}% quiet")
    first = re.search(r"silence_start: 0(\.0+)?\b[\s\S]*?silence_end: ([\d.]+)", err)
    if first and float(first.group(2)) > 1.0:
        add("WARN", "sound in the first second", f"silent until {float(first.group(2)):.1f}s")
    else:
        add("PASS", "sound in the first second")

    # words
    side = clip.with_suffix(".json")
    meta = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
    post = meta.get("post") or {}
    text = " ".join([meta.get("hook", ""), json.dumps(post, ensure_ascii=False)])
    hits = [b for b in banned if b in text.lower()]
    add("PASS" if not hits else "FAIL", "no banned terms in title or post text", ", ".join(hits))
    if post:
        yt = (post.get("youtube") or {}).get("title", "")
        add("PASS" if 0 < len(yt) <= 100 else "FAIL", "YouTube title 1-100 characters", f"{len(yt)}")
        ig = (post.get("instagram") or {}).get("caption", "")
        tags = len(re.findall(r"#\w+", ig))
        add("PASS" if 3 <= tags <= 5 else "WARN", "Instagram caption has 3-5 hashtags", f"{tags}")
        credited = all("@" in json.dumps(post.get(k, {}), ensure_ascii=False) for k in ("youtube", "instagram", "tiktok") if post.get(k))
        add("PASS" if credited else "WARN", "creator credited (@handle) on every platform")
    else:
        add("WARN", "post text", "none in the spec")

    for level, name, detail in res:
        print(f"{level}  {name}" + (f"  [{detail}]" if detail else ""))
    bad = [r for r in res if r[0] == "FAIL"]; warn = [r for r in res if r[0] == "WARN"]
    print("RESULT: " + ("FAIL" if bad else "PASS" + (f" with {len(warn)} warning(s)" if warn else "")))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
