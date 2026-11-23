"""Turn a job's audio.wav into a tagged transcript and a shortlist of likely moments. Local, free, resumable.

usage: python3 transcribe.py <job> [--lang en] [--top 40]

Writes into <job>/:
  chunks/NN.json    whisper output per 30 minutes (finished chunks are kept, so re-run after an interruption)
  transcript.json   every word with start/end seconds
  transcript.txt    one line per minute, with tags a reader can scan for:
                      [LOUD +9dB @12:34]   a second much louder than the stream around it (screams, crashes, laughter)
                      [REPLAYED x3.1]      YouTube "most replayed" peak (needs info.json from fetch.py info)
                      [x]                  a phrase whisper repeated: a loop on a quiet stretch, not real speech
  candidates.txt    the --top hottest moments with the words around each, hottest first. Read this before the transcript.

For a long stream run it in the background and wait for chunks/DONE (macOS: nohup ... &; Windows: Start-Process, see SKILL.md).
"""
import json, re, subprocess, sys, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CHUNK = 1800


def transcribe(job, lang):
    wav = job / "audio.wav"
    if not wav.exists():
        sys.exit(f"{wav} missing: run fetch.py audio first")
    model = common.whisper_model()
    if not model:
        sys.exit(f"no whisper model found ({common.PY} env.py shows how to get one)")
    ch = job / "chunks"; ch.mkdir(exist_ok=True)
    n = int((common.duration(wav) + CHUNK - 1) // CHUNK)
    ff = common.ffmpeg()
    for i in range(n):
        out = ch / f"{i:02d}.json"
        if out.exists():
            continue
        part = ch / f"{i:02d}.wav"
        common.sh([ff, "-v", "error", "-y", "-ss", str(i * CHUNK), "-t", str(CHUNK), "-i", str(wav), str(part)])
        r = subprocess.run(["whisper-cli", "-m", model, "-f", str(part), "-l", lang, "-t", "8", "-ojf", "-of", str(ch / f"{i:02d}.tmp"), "-np"],
                           capture_output=True)
        part.unlink()
        if r.returncode:
            sys.exit(f"whisper failed on chunk {i}: {r.stderr[-300:].decode('utf-8', 'replace')}")
        (ch / f"{i:02d}.tmp.json").rename(out)
        print(f"chunk {i + 1}/{n} done", flush=True)
    (ch / "DONE").write_text("done\n", encoding="utf-8")


def merge(job):
    words = []
    for f in sorted((job / "chunks").glob("[0-9][0-9].json")):
        base = int(f.stem) * CHUNK
        for seg in json.loads(f.read_text(encoding="utf-8", errors="replace"))["transcription"]:
            cur = None
            for t in seg.get("tokens", []):
                tx = t["text"]
                if tx.startswith("[_") or tx.startswith("<|"):
                    continue
                a, b = base + t["offsets"]["from"] / 1000, base + t["offsets"]["to"] / 1000
                if tx.startswith(" ") or cur is None:   # a token that opens with a space starts a new word
                    if cur and cur["w"]:
                        words.append(cur)
                    cur = {"w": tx.strip(), "s": a, "e": b}
                else:
                    cur["w"] += tx; cur["e"] = b
            if cur and cur["w"]:
                words.append(cur)
    (job / "transcript.json").write_text(json.dumps({"words": words}), encoding="utf-8")
    return words


def loud_seconds(job):
    """Seconds that stand out from the stream around them. Relative, so it works on streams that are loud throughout:
    at or above the 97th percentile and 6 dB over the median, or 9 dB over the median of the previous 20 seconds."""
    import numpy as np
    with wave.open(str(job / "audio.wav")) as w:
        sr = w.getframerate(); n = w.getnframes()
        secs = n // sr; db = np.zeros(secs)
        for i in range(secs):
            a = np.frombuffer(w.readframes(sr), np.int16).astype(np.float32)
            db[i] = 20 * np.log10(max(1.0, float(np.sqrt((a * a).mean()))))
    if secs < 30:
        return {}
    med, p97 = float(np.median(db)), float(np.percentile(db, 97))
    out = {}
    for i in range(20, secs):
        prev = float(np.median(db[i - 20:i]))
        if (db[i] >= p97 and db[i] - med >= 6) or db[i] - prev >= 9:
            out[i] = round(float(db[i] - max(med, prev) if db[i] - prev >= 9 else db[i] - med), 1)
    return out


def replayed(job):
    f = job / "info.json"
    if not f.exists():
        return []
    hm = (json.loads(f.read_text(encoding="utf-8")).get("heatmap") or [])
    if not hm:
        return []
    vals = sorted(h["value"] for h in hm); med = vals[len(vals) // 2] or 0.01
    end = hm[-1]["end_time"]
    return [(h["start_time"], h["end_time"], round(h["value"] / med, 1)) for h in hm
            if h["value"] >= max(0.5, 3 * med) and h["start_time"] > 0.03 * end]


def write_text(job, words, loud, rep, top):
    blocks = {}
    for w in words:
        blocks.setdefault(int(w["s"]) // 60, []).append(w["w"])
    lines = []
    for k in sorted(blocks):
        tx = " ".join(blocks[k])
        tx = re.sub(r"\b(.{6,60}?)(?: \1){2,}", r"\1 [x]", tx)   # collapse whisper loops
        tags = ""
        hot = [(s, d) for s, d in loud.items() if s // 60 == k]
        if hot:
            s, d = max(hot, key=lambda x: x[1]); tags += f" [LOUD +{d:g}dB @{s // 60}:{s % 60:02d}]"
        for a, b, x in rep:
            if a < (k + 1) * 60 and b > k * 60:
                tags += f" [REPLAYED x{x:g}]"; break
        lines.append(f"[{k // 60}:{k % 60:02d}]{tags} {tx}")
    (job / "transcript.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # shortlist: each hot second scores by how far it stands out, plus a bonus inside a most-replayed stretch
    score = {}
    for s, d in loud.items():
        score[s] = d / 10
    for a, b, x in rep:
        mid = int((a + b) / 2); score[mid] = score.get(mid, 0) + min(1.0, x / 8) * 1.5
    picked = []
    for s in sorted(score, key=lambda k: -score[k]):
        if all(abs(s - p) > 45 for p in picked):
            picked.append(s)
        if len(picked) >= top:
            break
    out = ["# Hottest moments by audio (and most-replayed data when present), hottest first.",
           "# A hot second is a lead, not a clip: read the words, then check the picture with sheet.py before choosing.", ""]
    for s in picked:
        near = " ".join(w["w"] for w in words if s - 14 <= w["s"] <= s + 8)
        near = re.sub(r"\b(.{6,60}?)(?: \1){2,}", r"\1 [x]", near)
        tag = f"+{loud[s]:g}dB" if s in loud else "replayed"
        out.append(f"{s} ({common.hms(s)}) {tag} | {near[:260]}")
    (job / "candidates.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    return len(picked)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    job = Path(sys.argv[1]); a = sys.argv[2:]
    lang = a[a.index("--lang") + 1] if "--lang" in a else "en"
    top = int(a[a.index("--top") + 1]) if "--top" in a else 40
    transcribe(job, lang)
    words = merge(job)
    loud = loud_seconds(job); rep = replayed(job)
    n = write_text(job, words, loud, rep, top)
    print(f"{len(words)} words, {len(loud)} loud seconds, {len(rep)} most-replayed stretches, {n} candidates -> {job / 'candidates.txt'}")
