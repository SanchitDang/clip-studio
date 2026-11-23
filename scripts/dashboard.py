"""Build the dashboard in <project>/dashboard/: every short from every job (jobs/*/shorts.json) with its video,
thumbnail, post text and checks.

usage: python3 dashboard.py [project root]     (default: the current folder; re-run after re-rendering or editing a spec)

The dashboard folder holds:
  index.html         the page (copied from this skill's assets/dashboard.html)
  data.js            what the page shows, rebuilt on every run
  state.json         your review decisions, notes, post links and view counts. Never overwritten by a rebuild.
  state.js           the same state, in a form the page can load when opened as a plain file
  checks-cache.json  quality-check results per file, so a rebuild only re-checks shorts that changed
Open it with serve.py to review, save links and fetch view counts; opened as a plain file it is read-only.
"""
import html, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = json.loads(r.stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("width")), {})
    return float(j.get("format", {}).get("duration", 0)), v.get("width"), v.get("height")


DASH = ROOT / "dashboard"
DASH.mkdir(exist_ok=True)
_cache_file = DASH / "checks-cache.json"
try:
    CACHE = json.loads(_cache_file.read_text(encoding="utf-8"))
except Exception:
    CACHE = {}


def checks(p):
    side = p.with_suffix(".json")
    key = f"{p.stat().st_mtime_ns}-{p.stat().st_size}-{side.stat().st_mtime_ns if side.exists() else 0}"
    hit = CACHE.get(str(p))
    if hit and hit["key"] == key:
        return hit["checks"]
    out = _run_checks(p)
    CACHE[str(p)] = {"key": key, "checks": out}
    return out


def _run_checks(p):
    r = subprocess.run([sys.executable, str(HERE / "check.py"), str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = []
    for ln in r.stdout.splitlines():
        ln = ln.strip()
        if ln.startswith(("PASS", "FAIL", "WARN")):
            out.append({"ok": not ln.startswith("FAIL"), "warn": ln.startswith("WARN"), "text": " ".join(ln.split()[1:])})
    return out


def hms(t):
    t = int(t); return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


sys.path.insert(0, str(HERE))
import common
import render
from render import out_folder, stems
render.ROOT = ROOT
data = []; specs = []
for sj in sorted(ROOT.glob("jobs/*/shorts.json"), key=lambda q: q.stat().st_mtime, reverse=True):  # newest job first
    spec = json.loads(sj.read_text(encoding="utf-8")); specs.append(spec)
    OUT = out_folder(spec); STEM = stems(spec); REL = OUT.relative_to(ROOT).as_posix()   # links in the page: forward slashes on every platform
    for s in spec["shorts"]:
        slug = s["slug"]; mp4 = OUT / f"{STEM[slug]}.mp4"; th = OUT / f"{STEM[slug]}.jpg"
        dur, w, h = probe(mp4) if mp4.exists() else (0, None, None)
        post = s.get("post", {})
        flags = []
        if post.get("note"):
            flags.append({"kind": "warn", "text": "Adult: needs explicit yes" if s.get("topic") == "Adult and crude" else "Blurred nudity"})
        if "spoiler" in json.dumps(post).lower():
            flags.append({"kind": "info", "text": "Spoiler"})
        data.append({
            "slug": slug, "topic": s.get("topic", "Other"), "format": s.get("format", ""), "creator": spec.get("source_channel") or "", "short_title": s["title"].replace("|", " "), "job": sj.parent.name, "source_url": spec.get("source_url") or "", "title": (spec.get("source_channel") or "") + " · " + s["title"].replace("|", " "), "video": f"{REL}/{STEM[slug]}.mp4" if mp4.exists() else None, "file": f"{OUT.name}/{STEM[slug]}",
            "thumb": f"{REL}/{STEM[slug]}.jpg" if th.exists() else None,
            "abs_video": str(mp4), "abs_thumb": str(th),
            "dur": round(dur, 1), "res": f"{w}x{h}" if w else "missing", "mb": round(mp4.stat().st_size / 1e6, 1) if mp4.exists() else 0,
            "checks": checks(mp4) if mp4.exists() else [], "flags": flags, "note": post.get("note", ""),
            "segments": [{"t": f"{hms(x['s'])} to {hms(x['e'])}", "len": round(x["e"] - x["s"], 1), "label": x.get("label", "")} for x in s["segments"]],
            "yt_title": post.get("youtube", {}).get("title", ""), "yt_desc": post.get("youtube", {}).get("description", ""),
            "ig": post.get("instagram", {}).get("caption", ""), "tt": post.get("tiktok", {}).get("caption", ""),
        })

# Section order: the lines of <project>/topics.txt when it exists, otherwise the order topics first appear.
_tf = ROOT / "topics.txt"
TOPICS = [t.strip() for t in _tf.read_text(encoding="utf-8").splitlines() if t.strip()] if _tf.exists() else list(dict.fromkeys(d["topic"] for d in data))
data.sort(key=lambda d: TOPICS.index(d["topic"]) if d["topic"] in TOPICS else len(TOPICS))  # stable: keeps job order inside a topic


import datetime, shutil
_cache_file.write_text(json.dumps(CACHE), encoding="utf-8")
meta = {"name": ROOT.name, "built": datetime.datetime.now().strftime("%b %d, %Y %H:%M"), "sources": len(specs),
        # the command shown on the read-only page; Windows shells do not expand ~ in a program's arguments, so the path stays whole there
        "serve": f'python "{HERE / "serve.py"}"' if common.WIN else f"python3 {HERE / 'serve.py'}".replace(str(Path.home()), "~")}
(DASH / "data.js").write_text("window.CLIPDESK = " + json.dumps({"meta": meta, "shorts": data}, ensure_ascii=False).replace("</", "<\\/") + ";\n", encoding="utf-8")
shutil.copyfile(HERE.parent / "assets" / "dashboard.html", DASH / "index.html")
state = DASH / "state.json"
if not state.exists():
    state.write_text(json.dumps({"shorts": {}}, indent=1), encoding="utf-8")
(DASH / "state.js").write_text("window.CLIPSTATE = " + state.read_text(encoding="utf-8").replace("</", "<\\/") + ";\n", encoding="utf-8")
# the old single-file dashboard lived in the project root; leave a pointer so bookmarks still work
(ROOT / "dashboard.html").write_text('<!doctype html><meta charset="utf-8"><title>Clip desk</title>'
                                     '<meta http-equiv="refresh" content="0; url=dashboard/index.html"><a href="dashboard/index.html">Open the dashboard</a>\n', encoding="utf-8")
print(DASH / "index.html", len(data), "shorts")
