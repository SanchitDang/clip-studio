"""Cover images: game frame + hook text, plus the streamer's reaction when thumbs.json gives a "face".
usage: python3 thumbs.py <job> [slug ...]

Reads <job>/thumbs.json: one entry per short. Bold look: huge italic outlined capitals tilted upward, optional yellow
badge, and orange and yellow streaks only when an entry asks for them ("streaks": true). See references/style.md."""
import json, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common
from render import out_folder, stems, set_root
if len(sys.argv) < 2:
    sys.exit(__doc__)
JOB = Path(sys.argv[1]).resolve(); ROOT = set_root(JOB); ONLY = [a for a in sys.argv[2:] if not a.startswith("--")]
SMALL = "--small" in sys.argv
(JOB / "compile").mkdir(exist_ok=True)
F = common.ffmpeg()
SPEC = json.loads((JOB / "shorts.json").read_text(encoding="utf-8"))
SRC = SPEC["source"]
OUT = out_folder(SPEC); STEM = stems(SPEC)  # thumbnails sit beside the videos
# game: time, x offset of the 1080 crop in the 3413-wide scaled frame
# face: time, crop x:y:w:h in the 1280x720 source, output width, position, tilt (radians), side
T = json.loads((JOB / "thumbs.json").read_text(encoding="utf-8"))
ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Impact,%(size)d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,1,0,0,96,100,0,4,1,18,9,8,30,30,%(y)d,1
Style: Badge,Impact,%(bsize)d,&H00000000,&H00000000,&H0000E5FF,&H00000000,0,1,0,0,100,100,2,4,3,24,0,8,60,60,%(by)d,1
Style: Sub,Impact,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,1,0,0,100,100,1,4,1,9,4,2,40,40,%(sy)d,1
Style: Shape,Arial,20,&H000A6CFF,&H000A6CFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
%(events)s
"""
# Bold look (playbook "Thumbnail style", reference/thumbnail-style-bold.png): italic outlined capitals tilted upward,
# optional yellow badge ("badge") and small line under it ("sub"). The orange/yellow diagonal streaks are off unless
# an entry sets "streaks": true: they are a divider, for a thumbnail that joins two pictures or two ideas.


def streak(y, colour, h, x0=-40, x1=1120, rise=78):
    """A slanted bar across the frame: ASS vector drawing, rising to the right like the text."""
    pts = f"m {x0} {y} l {x1} {y - rise} {x1} {y - rise + h} {x0} {y + h}"
    return f"Dialogue: 0,0:00:00.00,0:00:10.00,Shape,,0,0,0,,{{\\an7\\pos(0,0)\\1c{colour}\\bord0\\shad0\\p1}}{pts}{{\\p0}}"


if SMALL:  # the phone-size test: every thumbnail of this job at 120 px wide, in spec order
    files = [OUT / f"{STEM[t['slug']]}.jpg" for t in T if (OUT / f"{STEM[t['slug']]}.jpg").exists()]
    if not files:
        sys.exit("no thumbnails rendered yet")
    d = ROOT / "jobs" / "_sheets"; d.mkdir(parents=True, exist_ok=True)
    out = d / f"{JOB.name}-thumbs-small.jpg"
    args = [F, "-y", "-v", "error"]
    for f in files:
        args += ["-i", str(f)]
    lay = "".join(f"[{i}:v]scale=120:-2,pad=132:226:6:6:black[t{i}];" for i in range(len(files)))
    lay += "".join(f"[t{i}]" for i in range(len(files))) + (f"hstack=inputs={len(files)}[o]" if len(files) > 1 else "null[o]")
    subprocess.run(args + ["-filter_complex", lay, "-map", "[o]", "-frames:v", "1", "-update", "1", str(out)], check=True)
    print(out, "(read it at actual size: this is how the thumbnails look in a feed)")
    sys.exit(0)
_norm = lambda s: " ".join(__import__("re").sub(r"[^a-z0-9 ]", " ", s.lower().replace("|", " ")).split())
_titles = {s["slug"]: _norm(s.get("title", "")) for s in SPEC["shorts"]}
for t in T:
    if ONLY and t["slug"] not in ONLY:
        continue
    _txt = _norm(t["text"].replace("*", "")); _n = len(_txt.split())
    # The text is the hook: a whole thought the viewer reads in the feed, and it may be the title itself.
    if _n > 9:
        print(f"  WARNING {t['slug']}: {_n} words on the thumbnail; five to eight over three lines reads best and nine is the limit")
    if _n < 3:
        print(f"  WARNING {t['slug']}: only {_n} word(s) on the thumbnail; it should state the hook on its own, like the title does")
    if len(t["text"].split("|")) > 3:
        print(f"  WARNING {t['slug']}: more than three lines of text; it will cover the picture")
    _pro = re.findall(r"\b(he|she|they|him|her|his|hers|their|them|he's|she's|they're|himself|herself|themselves)\b", _txt.lower())
    if _pro:
        print(f"  WARNING {t['slug']}: {', '.join(sorted(set(_pro)))} on the thumbnail; name the person instead (it is seen without the title)")
    raw = t["text"].split("|"); badge = t.get("badge")
    if not badge and len(raw) > 1 and raw[0].replace("*", "").strip().upper().startswith("TOP "):
        badge, raw = raw[0].replace("*", "").strip(), raw[1:]  # "TOP 5" on the first line becomes the badge
    lines = []
    for ln in raw:  # *word* = yellow
        out, on = "", False
        for part in ln.split("*"):
            out += ("{\\c&H0000E5FF&}" if on else "{\\c&H00FFFFFF&}") + part; on = not on
        lines.append(out)
    size = t.get("size", 150); longest = max(len(ln.replace("*", "")) for ln in raw)
    size = min(250, int(960 / (longest * 0.43)))  # as large as the longest line allows; the json "size" is no longer used  # as large as the longest line allows
    y = t.get("text_y", 150); below = y + int(len(raw) * size * 1.12) + 70
    ev = ([streak(below, "&H000A6CFF&", 30), streak(below + 40, "&H0000E5FF&", 12)] if t.get("streaks") else []) + [
          f"Dialogue: 1,0:00:00.00,0:00:10.00,Hook,,0,0,0,,{chr(92)}N".replace(chr(92) + "N", "") + "\\N".join(lines)]
    by = t.get("badge_y", below + 70)  # badge sits under the text (and the streaks, when on), clear of the face box
    if badge:
        ev.append(f"Dialogue: 2,0:00:00.00,0:00:10.00,Badge,,0,0,0,,{badge}")
    if t.get("sub"):
        ev.append(f"Dialogue: 2,0:00:00.00,0:00:10.00,Sub,,0,0,0,,{t['sub']}")
    ass = JOB / "compile" / f"thumb_{t['slug']}.ass"
    ass.write_text(ASS % {"size": size, "y": y, "bsize": t.get("badge_size", 140), "by": by, "sy": 120, "events": "\n".join(ev)}, encoding="utf-8")
    sub = common.filter_path(ass)
    face = t.get("face") or {"t": t["game"]["t"], "crop": [0, 0, 16, 16], "w": 16, "pos": [-200, -200]}  # no face: parked off-canvas
    fx, fy, fw, fh = face["crop"]; W2 = face["w"]; px, py = face["pos"]; rot = face.get("rot", -0.06)
    # game.zoom enlarges the frame before the crop (1.2 pushes burned-in captions at the bottom of a source out of the picture);
    # game.y is the top edge of the crop in the enlarged frame. Both are optional: zoom 1 and y 0 give the plain crop.
    # setpts=0 on both inputs: they are separate seeks into the source, and without a common zero the inset's frame can
    # be stamped later than the background's, so the one output frame is written before the inset arrives.
    gh = int(1920 * float(t["game"].get("zoom", 1)) / 2) * 2
    fc = (f"[0:v]setpts=0,scale=-2:{gh}:flags=lanczos,crop=1080:1920:{t['game']['x']}:{t['game'].get('y', 0)},eq=saturation=1.45:contrast=1.14:brightness=-0.02,vignette=PI/6[bg];"
          f"[1:v]setpts=0,crop={fw}:{fh}:{fx}:{fy},scale={W2}:-2:flags=lanczos,unsharp=7:7:1.0,eq=saturation=1.15:contrast=1.08,"
          f"pad=iw+28:ih+28:14:14:0xFFE500,format=rgba,rotate={rot}:c=none:ow=rotw({rot}):oh=roth({rot})[face];"
          f"[bg][face]overlay={px}:{py}[v];[v]subtitles='{sub}'[vo]")
    out = OUT / f"{STEM[t['slug']]}.jpg"
    r = subprocess.run([F, "-y", "-v", "error", "-ss", str(t["game"]["t"]), "-i", SRC, "-ss", str(face["t"]), "-i", SRC,
                        "-filter_complex", fc, "-map", "[vo]", "-frames:v", "1", "-update", "1", "-q:v", "2", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(out.name, r.stderr[-300:])
