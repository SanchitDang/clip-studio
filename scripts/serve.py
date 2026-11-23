"""Serve the dashboard on http://127.0.0.1:8765/dashboard/ so it can save your decisions.

usage: python3 serve.py [project root] [--no-open]        (default: the current folder; Ctrl+C to stop)

Opened as a plain file the dashboard is read-only. Served from here it can:
  save review decisions, notes and post links            -> dashboard/state.json
  fetch view, like and comment counts for posted links   (read from the public post page with yt-dlp; no keys)
  select a file in Finder (macOS) or Explorer (Windows), ready to drag onto an upload page
It only listens on this computer (127.0.0.1), only writes dashboard/state.json and state.js, and only reveals
files inside media/. It never posts anything.
"""
import datetime, http.server, json, subprocess, sys, threading, urllib.parse, webbrowser
from pathlib import Path

ROOT = Path(next((a for a in sys.argv[1:] if not a.startswith("--")), ".")).resolve()
MEDIA = (ROOT / "media").resolve()
DASH = ROOT / "dashboard"
STATE = DASH / "state.json"
PORT = 8765
PLATFORMS = ("youtube", "instagram", "tiktok")
LOCK = threading.Lock()


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def load():
    try:
        s = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        s = {}
    s.setdefault("shorts", {})
    return s


def save(s):
    DASH.mkdir(exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE)   # write-then-rename, so a crash cannot leave half a file
    (DASH / "state.js").write_text("window.CLIPSTATE = " + json.dumps(s, ensure_ascii=False).replace("</", "<\\/") + ";\n", encoding="utf-8")


def counts(url):
    """Public numbers for one post, or an error string. Reads the post page; uploads and edits nothing."""
    try:
        r = subprocess.run(["yt-dlp", "-J", "--no-warnings", "--skip-download", "--no-playlist", url], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    except Exception as e:
        return None, str(e)[:120]
    if r.returncode:
        return None, (r.stderr.strip().splitlines() or ["could not read the page"])[-1][:160]
    d = json.loads(r.stdout)
    return {"views": d.get("view_count"), "likes": d.get("like_count"), "comments": d.get("comment_count"), "title": d.get("title")}, None


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        if self.path.startswith("/dashboard/") or self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")   # always show the latest build and state
        super().end_headers()

    def reply(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/":
            self.send_response(302); self.send_header("Location", "/dashboard/"); self.end_headers(); return
        if u.path == "/api/state":
            return self.reply({"state": load()})
        if u.path == "/reveal":
            f = (ROOT / urllib.parse.parse_qs(u.query).get("f", [""])[0]).resolve()
            ok = f.is_file() and MEDIA in f.parents
            if ok:
                if sys.platform == "win32":
                    # explorer wants the path quoted after /select, and exits 1 even when it works, so the result is not checked
                    subprocess.run(f'explorer /select,"{f}"')
                else:
                    subprocess.run(["open", "-R", str(f)])
            self.send_response(204 if ok else 404); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        # only this page may post here: same-origin requests from a browser carry our own Origin
        origin = self.headers.get("Origin")
        if origin and urllib.parse.urlparse(origin).netloc not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            return self.reply({"error": "cross-origin request refused"}, 403)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except Exception:
            return self.reply({"error": "bad request"}, 400)
        path = urllib.parse.urlparse(self.path).path
        with LOCK:
            s = load()
            slug = body.get("slug")
            e = s["shorts"].setdefault(slug, {}) if slug else None
            if path == "/api/status" and e is not None:
                if body.get("status") in ("review", "approved", "rejected"):
                    e["status"] = body["status"]
                if "note" in body:
                    e["note"] = str(body["note"])[:2000]
                e["updated"] = now()
            elif path == "/api/links" and e is not None:
                posts = e.setdefault("posts", {})
                for k in PLATFORMS:
                    url = str((body.get("links") or {}).get(k, "")).strip()
                    if not url:
                        posts.pop(k, None)
                    elif url.startswith(("http://", "https://")):
                        if posts.get(k, {}).get("url") != url:
                            posts[k] = {"url": url, "added": now()}
                e["updated"] = now()
            elif path == "/api/views" and e is not None and body.get("platform") in PLATFORMS:   # a count typed in by hand
                p = e.setdefault("posts", {}).setdefault(body["platform"], {})
                p["views"] = int(body.get("views") or 0); p["checked"] = now(); p["manual"] = True
            elif path == "/api/refresh":
                todo = [(g, k, p["url"]) for g, v in s["shorts"].items() if not slug or g == slug
                        for k, p in (v.get("posts") or {}).items() if p.get("url")]
                good = bad = 0; last_err = ""
                for g, k, url in todo:
                    c, err = counts(url)
                    p = s["shorts"][g]["posts"][k]
                    if c and c.get("views") is not None:
                        p.update({x: c[x] for x in ("views", "likes", "comments") if c.get(x) is not None})
                        p["checked"] = now(); p.pop("manual", None); p.pop("error", None)
                        p.setdefault("history", []).append({"t": p["checked"], "views": c["views"]}); p["history"] = p["history"][-60:]
                        good += 1
                    else:
                        p["error"] = err or "no public view count on that page"; bad += 1; last_err = p["error"]
                save(s)
                msg = "No posted links yet" if not todo else f"Updated {good} of {len(todo)}" + (f". {bad} could not be read: {last_err}" if bad else "")
                return self.reply({"state": s, "message": msg})
            else:
                return self.reply({"error": "unknown request"}, 404)
            save(s)
        self.reply({"state": s})


if __name__ == "__main__":
    if not (DASH / "index.html").exists():
        sys.exit(f"no dashboard in {ROOT}. Build it first: {'python' if sys.platform == 'win32' else 'python3'} {Path(__file__).with_name('dashboard.py')}")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/dashboard/"
    print("Dashboard:", url, "(Ctrl+C to stop)")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
