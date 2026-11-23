"""Look things up in a job's transcript.

usage:
  python3 tx.py find <job> '<regex>'         every word matching the regex, with time and 20 words of context
  python3 tx.py words <job> <start> <end>    the transcript between two seconds, 10 seconds per line
  python3 tx.py peek <job> <start> <end> [<start> <end> ...]
        re-transcribes just that window for exact word times. Times in transcript.json drift on long audio and where
        whisper looped, so always peek a window before cutting it. Keep each window under about 25 seconds.
  python3 tx.py bounds <job> <start> <end>
        where sound actually starts and stops in that window (from the audio itself, not from whisper), plus a loudness
        strip. Use it to settle a cut point when two peeks disagree, and to time captions for quiet lines whisper missed.
  python3 tx.py at <job> <stream second> [...]   for a job built with `fetch.py sections`: stream second -> joined-file second
"""
import json, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common


def words(job):
    return json.loads((Path(job) / "transcript.json").read_text(encoding="utf-8"))["words"]


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    cmd, job, a = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    if cmd == "find":
        W = words(job); last = -99
        for i, w in enumerate(W):
            if re.search(a[0], w["w"], re.I) and w["s"] - last > 20:
                last = w["s"]; t = int(w["s"])
                print(f"{t} ({common.hms(t)})", " ".join(x["w"] for x in W[max(0, i - 9):i + 12]))
    elif cmd == "words":
        s, e = float(a[0]), float(a[1]); line = []; t0 = None
        for w in words(job):
            if s <= w["s"] <= e:
                if t0 is None or w["s"] - t0 >= 10:
                    if line:
                        print(" ".join(line))
                    t0 = w["s"]; line = [f"[{int(t0)}]"]
                line.append(w["w"])
        print(" ".join(line))
    elif cmd == "peek":
        from render import words_for
        for s, e in zip(map(float, a[::2]), map(float, a[1::2])):
            with tempfile.TemporaryDirectory() as d:
                ws = words_for(job / "audio.wav", s, e, Path(d))
            print(f"{s}-{e} |", " ".join(f"{s + w['s']:.1f}:{w['w']}" for w in ws))
    elif cmd == "bounds":
        import wave
        import numpy as np
        s, e = float(a[0]), float(a[1])
        with wave.open(str(job / "audio.wav")) as w:
            sr = w.getframerate(); w.setpos(int(s * sr))
            x = np.frombuffer(w.readframes(int((e - s) * sr)), np.int16).astype(np.float32)
        hop = sr // 10; n = len(x) // hop
        db = np.array([20 * np.log10(max(1.0, float(np.sqrt((x[i * hop:(i + 1) * hop] ** 2).mean())))) for i in range(n)])
        top = float(np.percentile(db, 95)); quiet = top - 21          # quiet = 21 dB under the loud parts of this window
        on = db > quiet; runs = []; i = 0
        while i < n:
            if on[i]:
                j = i
                while j + 1 < n and (on[j + 1] or (j + 2 < n and on[j + 2])):
                    j += 1
                runs.append((s + i / 10, s + (j + 1) / 10, float(db[i:j + 1].max()) - top)); i = j + 1
            else:
                i += 1
        print("sound runs (start-end, level against the loudest part of the window):")
        for r0, r1, lv in runs:
            print(f"  {r0:.1f}-{r1:.1f}  {lv:+.0f} dB" + ("   quiet: likely game dialogue or background" if lv < -10 else ""))
        bars = " .:-=+*#%@"
        print("strip, one character per 0.1 s, a new line every 5 s:")
        for k in range(0, n, 50):
            print(f"  {s + k / 10:7.1f} " + "".join(bars[int(min(9, max(0, (v - quiet) / 21 * 9 + 0.5)))] if v > quiet else " " for v in db[k:k + 50]))
    elif cmd == "at":
        table = json.loads((job / "sections.json").read_text(encoding="utf-8"))
        for x in map(float, a):
            hit = [t for t in table if t["stream"] <= x <= t["stream"] + t["dur"]]
            print(f"{x:g} -> {hit[0]['off'] + x - hit[0]['stream']:.1f}" if hit else f"{x:g} -> not downloaded")
    else:
        sys.exit(__doc__)
