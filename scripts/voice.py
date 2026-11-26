"""Voiceover: our own narration, spoken by a local text-to-speech model (Kokoro, via kokoro-onnx), timed for captions.

usage: python3 voice.py "<text>" [--voice am_michael] [--speed 1.1] [-o out.wav]   # preview one line, prints its length
       python3 voice.py --voices                                                    # list the voices

The renderer calls make() for every segment with a "vo" line (see references/spec.md). Nothing leaves the machine: the
model runs on the CPU in about a quarter of real time. Model files live in ~/.cache/kokoro (or $CLIP_KOKORO_DIR):
kokoro-v1.0.onnx and voices-v1.0.bin from https://github.com/thewh1teagle/kokoro-onnx/releases (model-files-v1.0).
"""
import difflib, hashlib, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

DEFAULT = {"name": "am_michael", "speed": 1.1, "lang": "en-us"}
_K = None


def model_dir():
    return Path(os.environ.get("CLIP_KOKORO_DIR") or Path.home() / ".cache/kokoro")


def kokoro():
    global _K
    if _K is None:
        d = model_dir()
        onnx, voices = d / "kokoro-v1.0.onnx", d / "voices-v1.0.bin"
        if not (onnx.exists() and voices.exists()):
            sys.exit(f"voiceover needs the Kokoro model: put kokoro-v1.0.onnx and voices-v1.0.bin in {d} "
                     "(https://github.com/thewh1teagle/kokoro-onnx/releases, model-files-v1.0) and pip install kokoro-onnx soundfile")
        from kokoro_onnx import Kokoro
        _K = Kokoro(str(onnx), str(voices))
    return _K


def _whisper_words(wav16):
    r = common.sh(["whisper-cli", "-m", common.whisper_model(), "-f", str(wav16), "-l", "en", "-t", "8", "-ml", "1", "-sow", "-np"], text=True)
    out = []
    for ln in r.stdout.splitlines():
        m = re.match(r"\[(\d+):(\d+):([\d.]+) --> (\d+):(\d+):([\d.]+)\]\s*(.*)", ln)
        if m and re.search(r"\w", m.group(7)):
            g = m.groups()
            out.append({"w": g[6].strip(), "s": int(g[0]) * 3600 + int(g[1]) * 60 + float(g[2]),
                        "e": int(g[3]) * 3600 + int(g[4]) * 60 + float(g[5])})
    return out


def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def align(text, heard, dur):
    """Caption words are the script's own words (never a mishearing); times come from whisper run on the voice file.
    Script words whisper matched take its times; the rest are spread over the gap between their matched neighbours."""
    toks = text.split()
    times = [None] * len(toks)
    sm = difflib.SequenceMatcher(a=[_norm(t) for t in toks], b=[_norm(h["w"]) for h in heard], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (heard[b + k]["s"], heard[b + k]["e"])
    first = heard[0]["s"] if heard else 0.0
    last = heard[-1]["e"] if heard else dur
    i = 0
    while i < len(toks):
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < len(toks) and times[j] is None:
            j += 1
        t0 = times[i - 1][1] if i > 0 else first
        t1 = times[j][0] if j < len(toks) else last
        t1 = max(t1, t0 + 0.2 * (j - i))
        weights = [len(toks[k]) + 1 for k in range(i, j)]; tot = sum(weights); acc = t0
        for k, wgt in zip(range(i, j), weights):
            step = (t1 - t0) * wgt / tot
            times[k] = (acc, acc + step); acc += step
        i = j
    out = []
    for k, (t, (s, e)) in enumerate(zip(toks, times)):
        out.append({"w": t, "s": round(s, 2), "e": round(max(e, s + 0.12), 2)})
    for a, b in zip(out, out[1:]):  # keep times in order
        if b["s"] < a["s"]:
            b["s"] = a["s"]
    return out


def make(text, cfg, work, say=None):
    """Speak `say` (or `text`) and return (wav path, seconds, caption words timed from 0). Cached by text and voice."""
    cfg = dict(DEFAULT, **(cfg or {}))
    spoken = say or text
    key = hashlib.sha1(json.dumps([spoken, text, cfg["name"], cfg["speed"], cfg["lang"]]).encode()).hexdigest()[:12]
    wav, meta = Path(work) / f"vo_{key}.wav", Path(work) / f"vo_{key}.json"
    if wav.exists() and meta.exists():
        m = json.loads(meta.read_text(encoding="utf-8"))
        return wav, m["dur"], m["words"]
    import soundfile as sf
    audio, sr = kokoro().create(spoken, voice=cfg["name"], speed=float(cfg["speed"]), lang=cfg["lang"])
    sf.write(str(wav), audio, sr)
    dur = len(audio) / sr
    wav16 = Path(work) / f"vo_{key}_16k.wav"
    common.sh([common.ffmpeg(), "-y", "-v", "error", "-i", str(wav), "-ar", "16000", "-ac", "1", str(wav16)])
    heard = _whisper_words(wav16); wav16.unlink()
    words = align(text, heard, dur)
    meta.write_text(json.dumps({"text": text, "say": spoken, "voice": cfg, "dur": dur, "words": words}, ensure_ascii=False), encoding="utf-8")
    return wav, dur, words


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "--voices":
        print(" ".join(kokoro().get_voices())); return
    cfg, out, text = {}, None, []
    i = 0
    while i < len(a):
        if a[i] == "--voice": cfg["name"] = a[i + 1]; i += 2
        elif a[i] == "--speed": cfg["speed"] = float(a[i + 1]); i += 2
        elif a[i] == "-o": out = a[i + 1]; i += 2
        else: text.append(a[i]); i += 1
    import tempfile, shutil
    work = Path(tempfile.mkdtemp())
    wav, dur, words = make(" ".join(text), cfg, work)
    dest = Path(out or "voice-preview.wav"); shutil.copy(wav, dest)
    print(f"{dest} {dur:.2f}s\n" + " ".join(f"{w['w']}@{w['s']:.2f}" for w in words))


if __name__ == "__main__":
    main()
