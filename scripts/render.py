"""Render shorts from a spec. One spec (shorts.json) describes every short cut from one source video.

usage: python3 render.py <job>/shorts.json [slug ...]

The job folder is wherever shorts.json lives and must hold audio.wav (16 kHz mono) matching the source video.
Each short is one or more segments joined in order: a single moment, or a compilation / top-5 list.
Output: media/<folder>/<n>-<slug>.mp4 and .json, numbered in spec order. See references/spec.md for every field.

What the renderer does for you: persistent title box, per-segment label, facecam above the game ("split"), whole frame
over a blurred copy ("full") or a centre crop ("zoom"), word-by-word captions timed from a fresh transcription of each
segment, swears masked on screen, slurs masked on screen and silenced in the audio, optional blur boxes, a progress bar, short audio fades at
every join, optional voiceover (our own narration from a local text-to-speech model, see voice.py) with the game ducked
under it, and loudness set to -14 LUFS.
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common, voice
from common import clean, esc, ts, sh, SLURS as _SLURS

FFMPEG = common.ffmpeg()
MODEL = common.whisper_model()
ROOT = None  # set from the spec path: jobs/<id>/shorts.json -> the project root
W, H = 1080, 1920
PRONOUNS = re.compile(r"\b(he|she|they|him|her|his|hers|their|them|he's|she's|they're|himself|herself|themselves)\b", re.I)
CAM_W, CAM_H = 260, 146          # webcam box in the 1280x720 source, flush left
LAY = {  # y positions per layout
    "split": {"label": 752, "cap": 1500},
    "full": {"label": 520, "cap": 1340},
    "zoom": {"label": 440, "cap": 1560},   # no facecam: game scaled to 960 high, 1080 wide crop
}


def cam_y(src, t):
    """Top edge of the webcam: the 146-row band on the left whose pixels are most purple (the room lights)."""
    import numpy as np
    raw = sh([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf", f"crop={CAM_W}:720:0:0",
              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout
    a = np.frombuffer(raw, np.uint8).reshape(720, CAM_W, 3).astype(float)
    row = ((a[..., 0] + a[..., 2]) / 2 - a[..., 1]).mean(1)
    cs = np.concatenate([[0], np.cumsum(row)])
    return int(np.argmax(cs[CAM_H:] - cs[:-CAM_H]))


def words_for(src_wav, s, e, cache, lang="en"):
    """Fresh transcription of just this moment: short windows give tight word timings."""
    key = cache / f"w_{s:.2f}_{e:.2f}.json"
    if key.exists():
        return json.loads(key.read_text(encoding="utf-8"))
    wav = cache / f"w_{s:.2f}_{e:.2f}.wav"
    sh([FFMPEG, "-y", "-v", "error", "-ss", f"{s:.2f}", "-to", f"{e:.2f}", "-i", str(src_wav), str(wav)])
    # one word per line (-ml 1 -sow): steadier word times than token offsets when there is game noise
    r = sh(["whisper-cli", "-m", MODEL, "-f", str(wav), "-l", lang, "-t", "8", "-ml", "1", "-sow", "-np"], text=True)
    out = []
    for ln in r.stdout.splitlines():
        m = re.match(r"\[(\d+):(\d+):([\d.]+) --> (\d+):(\d+):([\d.]+)\]\s*(.*)", ln)
        if m and m.group(7).strip():
            g = m.groups()
            out.append({"w": g[6].strip(), "s": int(g[0]) * 3600 + int(g[1]) * 60 + float(g[2]),
                        "e": min(int(g[3]) * 3600 + int(g[4]) * 60 + float(g[5]), e - s)})
    out = [w for w in out if re.search(r"\w", w["w"])]
    # Whisper often stamps a whole phrase with one time, or gives a word an end before its start. Spread such runs
    # evenly up to the next distinct time so every word gets its moment on screen.
    i = 0
    while i < len(out):
        j = i
        while j + 1 < len(out) and out[j + 1]["s"] - out[i]["s"] < 0.05:
            j += 1
        if j > i:
            nxt = out[j + 1]["s"] if j + 1 < len(out) else min(e - s, out[i]["s"] + 0.3 * (j - i + 1))
            span = max(0.18 * (j - i + 1), nxt - out[i]["s"]) if j + 1 >= len(out) else max(0.05, nxt - out[i]["s"])
            step = span / (j - i + 1); t0 = out[i]["s"]
            for k in range(i, j + 1):
                out[k]["s"] = round(t0 + (k - i) * step, 2); out[k]["e"] = round(t0 + (k - i + 1) * step, 2)
        i = j + 1
    for w in out:
        if w["e"] <= w["s"]:
            w["e"] = round(w["s"] + 0.2, 2)
    wav.unlink(); key.write_text(json.dumps(out), encoding="utf-8")
    return out


def build_ass(words, dur, title, label, layout, first, bar=None):
    lay = LAY[layout]
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,80,&H00FFFFFF,&H0000E5FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: Title,Arial Black,56,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,16,0,8,60,60,110,1
Style: Label,Arial Black,50,&H0000E5FF,&H0000E5FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 2,{ts(0)},{ts(dur)},Title,,0,0,0,,{esc(title).replace('|', chr(92) + 'N')}"]
    if bar:  # progress across the whole short: a full-width bar revealed by an animated clip, from x0 to x1 over this segment
        x0, x1 = int(W * bar[0]), int(W * bar[1]); y = H - 14
        ev.append(f"Dialogue: 1,{ts(0)},{ts(dur)},Label,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\shad0\\1c&H0000E5FF&"
                  f"\\clip(0,{y},{x0},{H})\\t(0,{int(dur * 1000)},\\clip(0,{y},{x1},{H}))\\p1}}m 0 {y} l {W} {y} {W} {H} 0 {H}{{\\p0}}")
    if label:
        pop = "{\\fscx130\\fscy130\\t(0,160,\\fscx100\\fscy100)}"
        ev.append(f"Dialogue: 2,{ts(0)},{ts(dur)},Label,,0,0,0,,{{\\pos({W // 2},{lay['label']})}}{pop}{esc(label)}")
    ws = [dict(w, w=clean(w["w"])) for w in words if w["s"] < dur]
    groups, cur = [], []
    for w in ws:
        if cur and (len(cur) == 3 or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > 17 or w["s"] - cur[-1]["e"] > 0.6 or cur[-1]["w"][-1:] in ".?!,"):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.4
        g_end = min(g_end, g[-1]["e"] + 0.8, dur)
        for k, w in enumerate(g):
            a = w["s"]; b = g[k + 1]["s"] if k + 1 < len(g) else g_end
            if round(b, 2) - round(a, 2) < 0.03:  # a zero-length event makes libass drop the title
                continue
            parts = [("{\\c&H0000E5FF&}" + esc(x["w"].upper()) + "{\\c&H00FFFFFF&}") if j == k else esc(x["w"].upper())
                     for j, x in enumerate(g)]
            pop = "{\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}" if k == 0 else ""
            ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\pos({W // 2},{lay['cap']})}}{pop}{' '.join(parts)}")
    return hdr + "\n".join(ev) + "\n"


def blur_chain(boxes):
    """Blur boxes in source pixels: [x, y, w, h] for the whole segment, or [x, y, w, h, t0, t1] in segment seconds."""
    if not boxes:
        return "[0:v]null[src]"
    out, cur = [], "0:v"
    for i, b in enumerate(boxes):
        x, y, w, h = b[:4]
        en = f":enable='between(t,{b[4]},{b[5]})'" if len(b) >= 6 else ""
        out.append(f"[{cur}]split[m{i}][t{i}];[t{i}]crop={w}:{h}:{x}:{y},boxblur=28:4[b{i}];[m{i}][b{i}]overlay={x}:{y}{en}[s{i}]")
        cur = f"s{i}"
    return ";".join(out) + f";[{cur}]null[src]"


def vfilter(layout, cy, ass, cam=None, blur=None):
    """cam: [x, y, w, h] of the streamer cam in the source, for streams where it is not Kai's fixed box."""
    bg = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.28"
    sub = common.filter_path(ass)
    if layout == "zoom":  # cy is the crop's x offset in the 960-high frame (None = centre)
        x = "(iw-1080)/2" if cy is None else cy
        v = (f"[src]split[a][b];[a]{bg}[bg];[b]scale=-2:960:flags=lanczos,crop={W}:960:{x}:0[fg];[bg][fg]overlay=0:520[v]")
    elif layout == "full":
        v = (f"[src]split[a][b];[a]{bg}[bg];[b]scale={W}:-2:flags=lanczos[fg];[bg][fg]overlay=0:600[v]")
    else:
        camc = f"{cam[2]}:{cam[3]}:{cam[0]}:{cam[1]}" if cam else f"{CAM_W}:{CAM_H}:0:{cy}"
        v = (f"[src]split=3[a][b][c];[a]{bg}[bg];"
             f"[b]crop={camc},scale=-2:360:flags=lanczos,unsharp=5:5:0.6,pad=iw+12:ih+12:6:6:white[cam];"
             f"[c]scale=1600:900:flags=lanczos,crop={W}:900:326:0[game];"
             f"[bg][cam]overlay=(W-w)/2:330[t];[t][game]overlay=0:800[v]")
    return blur_chain(blur) + ";" + v + f";[v]fps=30,subtitles='{sub}'[vo]"


def set_root(job):
    """For scripts that import out_folder/stems: point the module at the project that owns this job folder."""
    global ROOT
    ROOT = common.project_root(job)
    return ROOT


def out_folder(spec):
    """media/<folder>: "folder" in shorts.json, else the source video's name."""
    name = spec.get("folder") or re.sub(r"[^a-z0-9]+", "-", (spec.get("source_title") or Path(spec["source"]).stem).lower().replace("'", "")).strip("-")
    d = ROOT / "media" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def stems(spec):
    """slug -> numbered file stem ("1-kai-top5-funny-gta6"), by position in shorts.json."""
    return {s["slug"]: f"{i}-{s['slug']}" for i, s in enumerate(spec["shorts"], 1)}


def main():
    global ROOT
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ROOT = common.project_root(Path(sys.argv[1]).resolve().parent)
    lang = spec.get("lang", "en")
    only = set(sys.argv[2:])
    job = Path(sys.argv[1]).resolve().parent  # the job folder is wherever shorts.json lives
    src = spec["source"]; wav = job / "audio.wav"
    work = job / "compile"; work.mkdir(exist_ok=True)
    out_dir = out_folder(spec); stem = stems(spec)
    for short in spec["shorts"]:
        slug = short["slug"]
        if only and slug not in only:
            continue
        layout = short.get("layout", spec.get("layout", "split"))
        for ln in short["title"].split("|"):
            if len(ln) > 28:
                print(f"  WARNING {slug}: title line is {len(ln)} characters and will run off the frame (the box does not wrap; keep each line to 26): {ln!r}")
        yt = ((short.get("post") or {}).get("youtube") or {}).get("title", "")
        for where, txt in (("title box", short["title"]), ("YouTube title", yt)):
            pro = sorted(set(m.lower() for m in PRONOUNS.findall(txt.replace("|", " "))))
            if pro:
                print(f"  WARNING {slug}: {', '.join(pro)} in the {where}; name the person instead (it is read on its own): {txt!r}")
        parts, total = [], 0.0
        whole = sum(g["e"] - g["s"] for g in short["segments"]); done = 0.0
        show_bar = short.get("progress", spec.get("progress", True))
        for i, seg in enumerate(short["segments"]):
            s, e = seg["s"], seg["e"]; dur = e - s
            bar = (done / whole, (done + dur) / whole) if show_bar else None; done += dur
            words = words_for(wav, s, e, work, lang)
            fix = seg.get("fix", {})  # whisper mishearings: {"heard": "said"}; "" drops the word
            words = [dict(w, w=fix.get(w["w"].strip(".,!?").lower(), w["w"])) for w in words]
            words = [w for w in words if w["w"] and not any(a <= w["s"] < b for a, b in seg.get("nocap", []))]
            mutes = [(max(0, w["s"] - 0.08), w["e"] + 0.12) for w in words if _SLURS.search(w["w"])]
            vo = None
            if seg.get("vo"):  # our own narration over this segment; its words replace the game's captions
                vcfg = dict(spec.get("voice") or {}, **(short.get("voice") or {}), **(seg.get("voice") or {}))
                vwav, vdur, vwords = voice.make(seg["vo"], vcfg, work, seg.get("vo_say"))
                at = float(seg.get("vo_at", 0.0))
                if at + vdur > dur + 0.05:
                    print(f"  WARNING {slug} segment {i + 1}: voiceover is {vdur:.1f}s from {at:.1f}s but the segment is {dur:.1f}s; "
                          f"lengthen the segment or shorten the line, or the narration is cut off")
                vo = (vwav, at, vdur, vcfg)
                vw = [dict(w, s=w["s"] + at, e=w["e"] + at) for w in vwords]
                if seg.get("vo_keep_caps"):  # keep game lines that fall outside the narration
                    # whisper often stamps the first word after a pause too early; start such words after the narration
                    end = at + vdur
                    vw += [w for w in words if w["e"] <= at] + [dict(w, s=max(w["s"], end + 0.05)) for w in words if w["e"] > end + 0.15]
                words = sorted(vw, key=lambda w: w["s"])
            ass = work / f"{slug}_{i}.ass"
            ass.write_text(build_ass(words, dur, short["title"], seg.get("label", ""), seg.get("layout", layout), i == 0, bar), encoding="utf-8")
            lay = seg.get("layout", layout)
            cam = seg.get("cam") or short.get("cam") or spec.get("cam")
            if lay == "split" and not cam and not spec.get("cam_auto"):
                sys.exit(f"{slug} segment {i + 1}: the split layout needs a facecam box. Set \"cam\": [x, y, w, h] "
                         f"(read it off `sheet.py <video> <t> --grid`), or use \"layout\": \"zoom\" for a source with no facecam.")
            cy = (0 if cam else cam_y(src, s + dur / 2)) if lay == "split" else seg.get("x") if lay == "zoom" else 0
            af = ",".join(f"volume=enable='between(t,{a:.2f},{b:.2f})':volume=0" for a, b in mutes) or "anull"
            fades = f"afade=t=in:d=0.04,afade=t=out:st={dur - 0.05:.2f}:d=0.05"
            part = work / f"{slug}_{i}.mp4"
            vf = vfilter(lay, cy, ass, cam, seg.get("blur"))
            if vo:  # game audio ducks under the narration (sidechain), then the two are mixed
                vwav, at, vdur, vcfg = vo
                ms = int(at * 1000); gain = float(vcfg.get("gain", 4.0)); duck = float(vcfg.get("duck", 12))
                vf += (f";[0:a]aresample=48000,aformat=channel_layouts=stereo,{af}[ga];"
                       f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,adelay={ms}:all=1,apad,asplit=2[v1][v2];"
                       f"[ga][v1]sidechaincompress=threshold=0.01:ratio={duck}:attack=20:release=400[gd];"
                       f"[gd][v2]amix=inputs=2:duration=first:normalize=0,{fades}[ao]")
                ins, amap = ["-i", str(vwav)], ["-map", "[ao]"]
            else:
                ins, amap = [], ["-map", "0:a", "-af", f"{af},{fades}"]
            sh([FFMPEG, "-y", "-v", "error", "-ss", f"{s:.2f}", "-t", f"{dur:.2f}", "-i", src, *ins,
                "-filter_complex", vf, "-map", "[vo]", *amap, "-t", f"{dur:.2f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30",
                "-video_track_timescale", "30000", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(part)])
            parts.append(part); total += dur
            where = f"zoom x={'centre' if cy is None else cy}" if lay == "zoom" else lay
            where += f" voiceover {vo[2]:.1f}s at {vo[1]:.1f}s" if vo else ""
            print(f"  {slug} part {i + 1}/{len(short['segments'])} {dur:.1f}s {where} silenced={len(mutes)}\n      captions: {' '.join(w['w'] for w in words) or '(none)'}")
        lst = work / f"{slug}.txt"
        lst.write_text("".join(f"file '{common.list_path(p)}'\n" for p in parts), encoding="utf-8")
        mp4 = out_dir / f"{stem[slug]}.mp4"
        # Loudness in two steps: measure the joined audio, then apply exactly the gain that lands on -14 LUFS, with a
        # limiter 2 dB under full scale to catch peaks. One-pass loudnorm left dynamic clips several LU quiet.
        m = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-f", "concat", "-safe", "0", "-i", str(lst), "-vn", "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        mi = re.search(r"I:\s+(-?[\d.]+) LUFS", m[m.rfind("Summary:"):] if "Summary:" in m else "")
        gain = max(-20.0, min(20.0, -14.0 - float(mi.group(1)))) if mi else 0.0
        # The limiter takes the tops off loud moments, so a very dynamic clip (shouting over quiet talk) still lands a
        # couple of LU low. Measure once more through the same gain and limiter and add back what the limiter took.
        if mi:
            m2 = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-f", "concat", "-safe", "0", "-i", str(lst), "-vn", "-af",
                                 f"volume={gain:.2f}dB,alimiter=limit=0.79:level=false:attack=3:release=60,ebur128", "-f", "null", "-"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
            mi2 = re.search(r"I:\s+(-?[\d.]+) LUFS", m2[m2.rfind("Summary:"):] if "Summary:" in m2 else "")
            if mi2:
                gain += max(0.0, min(6.0, -14.0 - float(mi2.group(1))))
        sh([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "copy",
            "-af", f"volume={gain:.2f}dB,alimiter=limit=0.79:level=false:attack=3:release=60",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(mp4)])
        post = dict(short.get("post") or {})
        if post:
            rel = out_dir.relative_to(ROOT).as_posix()   # forward slashes on every platform: the dashboard uses these as links
            post["video"] = f"{rel}/{stem[slug]}.mp4"; post["thumbnail"] = f"{rel}/{stem[slug]}.jpg"
        (out_dir / f"{stem[slug]}.json").write_text(json.dumps({
            "number": int(stem[slug].split("-")[0]),
            "file": str(mp4), "start": short["segments"][0]["s"], "end": short["segments"][-1]["e"], "layout": layout,
            "hook": short["title"].replace("|", " "), "title": short["title"].replace("|", " "),
            "segments": short["segments"], "source_title": spec.get("source_title"), "source_channel": spec.get("source_channel"),
            "source_url": spec.get("source_url"), "post": post or None}, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{mp4} {total:.1f}s")
    print(f"next: {common.PY} check.py on each file, then sheet.py to look at it")


if __name__ == "__main__":
    main()
