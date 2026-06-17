"""Gochess Chess DNA — local web application server (standard library only).

Routes
  GET  /                      landing page (hero + search + about)
  GET  /analyze?...           fetch + analyze one player -> dashboard
  GET  /compare?...           two-player form, or side-by-side comparison
  GET  /scout?...             opponent scouting ("how to beat")
  GET  /join                  "Join as a Student" lead-generation form
  GET  /contact               contact form + enrollment details
  GET  /progress              student progress tracking
  GET  /about                 standalone About Gochess page
  GET  /coach                 coach dashboard (saved reports + leads)
  GET  /report/<id>           render a saved report
  POST /save                  persist a report (JSON body) -> {id}
  POST /api/{join,contact}    persist a form submission -> {id}
  GET  /favicon.ico           204
"""

from __future__ import annotations

import json
import mimetypes
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import (ui, landing, compare as compare_mod, coach_dash, store,
               scout as scout_mod, platform_pages, progress_page)
from .fetchers import fetch_lichess, fetch_chesscom, FetchError
from .importers import build_profile_from_lichess, build_profile_from_chesscom
from .engine import analyze_player
from .dashboard import render_dashboard


# ------------------------------------------------------------------ helpers
def _fetch_and_analyze(platform: str, username: str, max_games: int,
                       token: str | None):
    if platform == "chesscom":
        raw = fetch_chesscom(username, max_games=max_games)
        profile, _ = build_profile_from_chesscom(raw, username)
    else:
        raw = fetch_lichess(username, token=token, max_games=max_games)
        profile, _ = build_profile_from_lichess(raw, username)
    if len(profile.games) < 5:
        raise FetchError(f"Only {len(profile.games)} usable games found for "
                         f"'{username}' — need at least 5 for a meaningful analysis.")
    return profile, analyze_player(profile)


def _qint(q, key, default, lo, hi):
    try:
        return max(lo, min(hi, int(q.get(key, [str(default)])[0])))
    except (ValueError, TypeError):
        return default


def _error_page(msg: str, code: int = 400) -> str:
    body = f"""
<section class="section"><div class="container errpage">
  <div class="ico">⚠️</div>
  <h2>Something went wrong</h2>
  <p class="muted" style="max-width:480px;margin:8px auto 22px">{msg}</p>
  <div style="display:flex;gap:10px;justify-content:center">
    <a class="btn btn-primary" href="/#search">Try another player</a>
    <a class="btn btn-ghost" href="/">Back home</a>
  </div>
</div></section>"""
    return ui.page("Error · Gochess", body)


# ------------------------------------------------------------------ handler
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def _json_err(self, msg, code=400):
        self._send(code, json.dumps({"error": msg}), "application/json")

    # ---- GET ----
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path, q = u.path, urllib.parse.parse_qs(u.query)
        try:
            if path in ("/", "/index.html"):
                return self._send(200, landing.render_landing())
            if path == "/favicon.ico":
                return self._favicon()
            if path.startswith("/static/"):
                return self._static(path)
            if path == "/analyze":
                return self._analyze(q)
            if path == "/compare":
                return self._compare(q)
            if path == "/scout":
                return self._scout(q)
            if path == "/join":
                return self._send(200, platform_pages.render_join())
            if path == "/contact":
                return self._send(200, platform_pages.render_contact())
            if path == "/about":
                return self._send(200, platform_pages.render_about())
            if path == "/progress":
                return self._send(200, progress_page.render_progress(store.list_reports()))
            if path == "/coach":
                return self._send(200, coach_dash.render_coach(
                    store.list_reports(), store.list_leads()))
            if path.startswith("/report/"):
                return self._report(path.rsplit("/", 1)[-1])
            return self._send(404, _error_page("Page not found.", 404))
        except Exception as e:  # never leak a stack trace
            return self._send(500, _error_page(f"Unexpected error: {e}", 500))

    # ---- POST ----
    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/save":
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length) or b"{}")
                rid = store.save_report(data)
                return self._send(200, json.dumps({"id": rid}), "application/json")
            except Exception as e:
                return self._json_err(f"Could not save: {e}", 500)
        if u.path in ("/api/join", "/api/contact"):
            kind = u.path.rsplit("/", 1)[-1]
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length) or b"{}")
                if kind == "join":
                    if not (data.get("student_name") and data.get("phone")):
                        return self._json_err("Student name and phone are required.")
                else:  # contact
                    if not (data.get("name") and data.get("email")):
                        return self._json_err("Name and email are required.")
                lid = store.save_lead(kind, data)
                return self._send(200, json.dumps({"id": lid, "ok": True}), "application/json")
            except Exception as e:
                return self._json_err(f"Could not submit: {e}", 500)
        return self._json_err("Not found", 404)

    # ---- route impls ----
    def _analyze(self, q):
        username = q.get("username", [""])[0].strip()
        if not username:
            return self._json_err("Username is required.")
        platform = q.get("platform", ["lichess"])[0].lower()
        token = q.get("token", [""])[0].strip() or None
        max_games = _qint(q, "max", 80, 10, 300)
        try:
            _, results = _fetch_and_analyze(platform, username, max_games, token)
            return self._send(200, render_dashboard(results))
        except FetchError as e:
            return self._json_err(str(e))
        except Exception as e:
            return self._json_err(f"Analysis failed: {e}", 500)

    def _compare(self, q):
        u1 = q.get("username", [""])[0].strip()
        u2 = q.get("username2", [""])[0].strip()
        if not (u1 and u2):
            return self._send(200, compare_mod.render_compare_form(
                q.get("platform", ["lichess"])[0], u1))
        max_games = _qint(q, "max", 60, 10, 200)
        try:
            _, ra = _fetch_and_analyze(q.get("platform", ["lichess"])[0].lower(), u1, max_games, None)
            _, rb = _fetch_and_analyze(q.get("platform2", ["lichess"])[0].lower(), u2, max_games, None)
            return self._send(200, compare_mod.render_compare(ra, rb))
        except FetchError as e:
            return self._json_err(str(e))
        except Exception as e:
            return self._json_err(f"Comparison failed: {e}", 500)

    def _scout(self, q):
        username = q.get("username", [""])[0].strip()
        if not username:
            return self._send(200, _error_page("Add ?platform=&username= to scout a player.", 400))
        platform = q.get("platform", ["lichess"])[0].lower()
        max_games = _qint(q, "max", 80, 10, 300)
        try:
            profile, results = _fetch_and_analyze(platform, username, max_games, None)
            return self._send(200, scout_mod.render_scout(scout_mod.build_scout(profile, results)))
        except FetchError as e:
            return self._send(200, _error_page(str(e), 400))
        except Exception as e:
            return self._send(500, _error_page(f"Scouting failed: {e}", 500))

    def _report(self, rid):
        rec = store.load_report(rid)
        if not rec:
            return self._send(404, _error_page("That saved report no longer exists.", 404))
        return self._send(200, render_dashboard(rec))

    def _static(self, path):
        rel = path[len("/static/"):]
        full = os.path.normpath(os.path.join(ui.STATIC_DIR, rel))
        if not full.startswith(ui.STATIC_DIR) or not os.path.isfile(full):
            return self._send(404, b"not found", "text/plain")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass

    def _favicon(self):
        for name in ("favicon.ico", "logo.png", "logo.svg", "logo-mark.svg"):
            full = os.path.join(ui.STATIC_DIR, name)
            if os.path.isfile(full):
                return self._static("/static/" + name)
        return self._send(204, b"")


def serve(port: int = 8770) -> None:
    # On a host like Render the platform assigns the port via $PORT and the
    # server must bind all interfaces; locally it stays on localhost:8770.
    env_port = os.environ.get("PORT")
    if env_port:
        port = int(env_port)
        host = "0.0.0.0"
    else:
        host = "127.0.0.1"
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"Gochess Chess DNA running on {host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        httpd.shutdown()


if __name__ == "__main__":
    serve()
