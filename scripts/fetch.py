"""Get a source ready in a job folder. Only what is needed is downloaded: long streams are never pulled whole.

usage (run from the project root; <job> is jobs/<id>):
  python3 fetch.py info <url> <job>                 title, channel, duration, chapters, "most replayed" heatmap -> info.json
  python3 fetch.py captions <url> <job>             the platform's own captions as captions.txt (seconds to get; a cheap first read)
  python3 fetch.py audio <url|file> <job>           16 kHz mono audio.wav for transcribe.py
  python3 fetch.py video <url> <job>                whole video (only for short sources) -> media/raw/<id>.mp4
  A local file works for info, audio and sections. It needs no `video` step: put its absolute path in the spec as "source".
  python3 fetch.py sections <url|file> <job> 120-180 3605-3660 ...
        just those stream seconds (pad a few seconds each side), joined into media/raw/<job>-sections.mp4, with
        sections.json (stream second -> offset in the joined file) and audio.wav replaced by the joined file's audio.
        Run it again with more ranges to add to what is already there.
"""
import json, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

FMT = "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b"


def is_url(s):
    return re.match(r"https?://", s) is not None


def info(url, job):
    if not is_url(url):   # a local file: record what can be known so the spec has something to point at
        keep = {"id": Path(url).stem, "title": Path(url).stem, "duration": common.duration(url), "webpage_url": "", "local_file": str(Path(url).resolve())}
        (job / "info.json").write_text(json.dumps(keep, indent=1), encoding="utf-8")
        print(f"local file, {common.hms(keep['duration'])}. Ask the user for the creator and the original link; they go in the spec and the credit line.")
        return
    r = common.sh(["yt-dlp", "--no-warnings", "-J", "--no-playlist", url], text=True)
    d = json.loads(r.stdout)
    keep = {k: d.get(k) for k in ["id", "title", "channel", "uploader", "duration", "webpage_url", "upload_date", "chapters", "heatmap", "was_live"]}
    (job / "info.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{keep['title']} | {keep.get('channel') or keep.get('uploader')} | {common.hms(keep.get('duration') or 0)} | "
          f"chapters: {len(keep.get('chapters') or [])} | most-replayed data: {'yes' if keep.get('heatmap') else 'no'}")


def captions(url, job):
    tmp = job / "_caps"
    tmp.mkdir(exist_ok=True)
    subprocess.run(["yt-dlp", "-q", "--no-warnings", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "en.*,en",
                    "--sub-format", "vtt", "-o", str(tmp / "c.%(ext)s"), url], capture_output=True)
    vtts = sorted(tmp.glob("*.vtt"))
    if not vtts:
        print("no captions on this video; use transcribe.py"); return
    out, last = [], None
    cue = None
    for ln in vtts[0].read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"(\d+):(\d+):(\d+)\.\d+ -->", ln)
        if m:
            cue = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)); continue
        txt = re.sub(r"<[^>]+>", "", ln).strip()
        if cue is None or not txt or txt == last:   # auto-captions repeat each line as it scrolls
            continue
        out.append(f"[{common.hms(cue)}] {txt}"); last = txt
    (job / "captions.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    for f in tmp.glob("*"):
        f.unlink()
    tmp.rmdir()
    print(f"captions.txt: {len(out)} lines (caption times are good to about a second; confirm cuts with tx.py peek)")


def audio(src, job):
    wav = job / "audio.wav"
    if is_url(src):
        tmp = job / "audio_src"
        common.sh(["yt-dlp", "-q", "--no-warnings", "-f", "ba[ext=m4a]/ba/Audio_Only/worst", "-o", str(tmp) + ".%(ext)s", src])
        got = sorted(job.glob("audio_src.*"))[0]
        common.sh([common.ffmpeg(), "-v", "error", "-y", "-i", str(got), "-ac", "1", "-ar", "16000", str(wav)])
        got.unlink()
    else:
        common.sh([common.ffmpeg(), "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", str(wav)])
    print(f"{wav} {common.hms(common.duration(wav))}")


def video(url, job):
    if not is_url(url):
        print(f"local file: nothing to download. Use its absolute path as \"source\" in the spec: {Path(url).resolve()}")
        return
    raw = common.project_root(job) / "media" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    common.sh(["yt-dlp", "-q", "--no-warnings", "-f", FMT, "--merge-output-format", "mp4", "-o", str(raw / "%(id)s.%(ext)s"), url])
    print("saved under", raw, "(file is named by video id, so titles with quotes or colons cannot break later commands)")


def sections(src, job, ranges):
    root = common.project_root(job); name = job.name
    raw = root / "media" / "raw" / f"{name}-parts"
    raw.mkdir(parents=True, exist_ok=True)
    ff = common.ffmpeg()
    for r in ranges:
        a, b = map(float, r.split("-"))
        out = raw / f"s-{int(a):06d}-{int(b):06d}.mp4"
        if out.exists():
            continue
        if is_url(src):
            for attempt in range(3):   # the video host now and then refuses a ranged request (HTTP 403); a second try usually works
                x = subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", FMT, "--download-sections", f"*{a:g}-{b:g}", "--force-keyframes-at-cuts",
                                    "--merge-output-format", "mp4", "-o", str(out), src], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if not x.returncode and out.exists():
                    break
                if out.exists():
                    out.unlink()   # a piece from a failed run cannot be trusted
                time.sleep(3 * (attempt + 1))
            if x.returncode or not out.exists():
                print(f"FAILED {r} after 3 tries (run the same command again to fetch only this piece): {x.stderr.strip()[-200:]}"); continue
        else:
            common.sh([ff, "-v", "error", "-y", "-ss", f"{a}", "-t", f"{b - a}", "-i", src, "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", str(out)])
        print("got", out.name)
    parts = sorted(raw.glob("s-*.mp4"))
    if not parts:
        sys.exit("nothing downloaded")
    # pieces from different downloads can differ in size or frame rate, so the join re-encodes to one shape
    p0 = common.probe(parts[0]); v = next(s for s in p0["streams"] if s.get("width"))
    w, h = v["width"], v["height"]
    norm = raw / "norm"; norm.mkdir(exist_ok=True)
    table, off, lst = [], 0.0, []
    for p in parts:
        n = norm / p.name
        if not n.exists():
            common.sh([ff, "-v", "error", "-y", "-i", str(p), "-vf", f"scale={w}:{h},fps=60", "-c:v", "libx264", "-crf", "17", "-preset", "fast",
                       "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(n)])
        d = common.duration(n); a = int(p.stem.split("-")[1])
        table.append({"stream": a, "off": round(off, 3), "dur": round(d, 3)}); off += d
        lst.append(f"file '{common.list_path(n)}'\n")
    (raw / "list.txt").write_text("".join(lst), encoding="utf-8")
    joined = root / "media" / "raw" / f"{name}-sections.mp4"
    common.sh([ff, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(raw / "list.txt"), "-c", "copy", str(joined)])
    (job / "sections.json").write_text(json.dumps(table, indent=0), encoding="utf-8")
    wav = job / "audio.wav"
    if wav.exists() and not (job / "full-stream.wav").exists() and common.duration(wav) > off + 60:
        wav.rename(job / "full-stream.wav")   # keep the whole stream's audio; audio.wav must match the render source
    common.sh([ff, "-v", "error", "-y", "-i", str(joined), "-ac", "1", "-ar", "16000", str(wav)])
    print(f"{joined} {off:.1f}s from {len(parts)} sections. sections.json maps stream seconds to offsets; use `tx.py at` to convert.")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    cmd, src, job = sys.argv[1], sys.argv[2], Path(sys.argv[3]); job.mkdir(parents=True, exist_ok=True)
    {"info": lambda: info(src, job), "captions": lambda: captions(src, job), "audio": lambda: audio(src, job),
     "video": lambda: video(src, job), "sections": lambda: sections(src, job, sys.argv[4:])}[cmd]()
