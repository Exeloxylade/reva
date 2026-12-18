"""Loopback studio for review events and source checkpoints."""
from html import escape
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
import webbrowser

from lab.kit import reva_serve, wp_preview
from scripts import production, direction, takes


def gallery():
    data = {"layouts": direction.catalog(), "patterns": json.loads((production.ROOT / "lab/library.json").read_bytes())["patterns"]}
    page = Path(__file__).with_name("gallery.html").read_text(encoding="utf-8")
    renderer = (production.ROOT / "studio/components/sketch.js").read_text(encoding="utf-8")
    return page.replace("/* renderer */", renderer).replace("/* data */", json.dumps(data).replace("<", "\\u003c"))


def library():
    rows = []
    for path in sorted(production.PROJECTS.glob("*/project.json")):
        try:
            project = production.project_path(path.parent)
            lock = json.loads(path.read_bytes())
            if lock["status"] not in ("finished", "active") or not isinstance(lock["style_id"], str):
                raise ValueError("Invalid project lock")
            try:
                chapters = wp_preview.discover_chapters(project)
            except FileNotFoundError:
                chapters = []
        except (KeyError, OSError, ValueError, TypeError) as exc:
            rows.append(("error", f'<div class="episode" data-status="error"><span>{escape(path.parent.name)} · {escape(str(exc))}</span></div>'))
            continue
        tracks = wp_preview.discover_audio_tracks(project)
        status = lock["status"]
        length = round(sum(c["dur"] for c in chapters))
        audio = "Master mix" if any(t["src"].endswith("master_mix.wav") for t in tracks) else (
            "Preview audio" if tracks else "Audio missing")
        label = project.name.replace("-", " ").title()
        unit = "scene" if (project / "scenes.json").exists() else "chapter"
        if len(chapters) != 1:
            unit += "s"
        action = f'href="./{quote(project.name)}/"' if chapters else 'aria-disabled="true"'
        rows.append((status, f"""
          <a class="episode" {action} data-status="{escape(status)}">
            <span><strong>{escape(label)}</strong><small>{escape(lock["style_id"])}</small></span>
            <span>{len(chapters)} {unit}</span><span>{length // 60}:{length % 60:02d}</span>
            <span class="{'ok' if tracks else 'missing'}">{audio}</span>
            <span>{escape(status.title())}</span><b>{'›' if chapters else ''}</b>
          </a>"""))
    page = Path(__file__).with_name("library.html").read_text(encoding="utf-8")
    return page.replace("<!-- episodes -->", "".join(row for _, row in sorted(rows)))


class DeskHandler(reva_serve.RangeHTTPRequestHandler):
    def send_data(self, body, mime, status=200):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def route(self):
        if self.headers.get("Host") != self.server.address:
            self.send_error(403)
            return False
        self.project = self.server.project
        path = urlsplit(self.path).path
        if not self.project and path not in ("/", "/components"):
            slug, sep, rest = path.lstrip("/").partition("/")
            slug = unquote(slug)
            if not sep or "/" in slug or "\\" in slug or ":" in slug or slug in ("", ".", ".."):
                self.send_error(404)
                return False
            try:
                self.project = production.project_path(slug)
            except (ValueError, OSError):
                self.send_error(404)
                return False
            path = "/" + rest
        self.path = path
        if self.project:
            self.directory = str(self.project)
            if self.command in ("GET", "HEAD") and path.startswith("/__take__/"):
                try:
                    rev, remaining = path[len("/__take__/"):].split("/", 1)
                    source, _ = takes.load(self.project, rev, verify=False)
                    self.directory = str(source)
                    self.path = "/" + remaining
                except (ValueError, OSError):
                    self.send_error(404)
                    return False
        return True

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.route():
            return
        try:
            if self.project is None:
                return self.send_data(gallery() if self.path == "/components" else library(), "text/html")
            if self.path == "/":
                state = production.inspect(self.project)
                state["library"] = self.server.project is None
                state["comparisons"] = takes.comparisons(self.project, state)
                state["shots"] = direction.direct(self.project)["shots"]
                state["style_lessons"] = production.handoff(state)["style_lessons"]
                body = wp_preview.preview_html(self.project, desk=state)
                self.send_data(body, "text/html")
                return
            if self.command == "HEAD":
                super().do_HEAD()
            else:
                super().do_GET()
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            # Seeking or switching tracks can cancel an open media transfer.
            return
        except (KeyError, OSError, ValueError) as exc:
            self.send_data(str(exc), "text/plain", 422)

    def send_head(self):
        path = Path(self.translate_path(self.path)).resolve()
        if not path.is_relative_to(Path(self.directory).resolve()) or not path.is_file():
            self.send_error(404)
            return None
        return super().send_head()

    def do_POST(self):
        if not self.route():
            return
        if (self.path != "/review" or not self.project
                or self.headers.get("Origin") != "http://" + self.server.address
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 32768:
                raise ValueError("Invalid review size")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict) or data.get("kind") not in ("note", "revise", "approve", "scene", "lesson", "checkpoint"):
                raise ValueError("Invalid review action")
            if data["kind"] == "checkpoint":
                state = production.inspect(self.project)
                if state["revision"] != data["revision"]:
                    raise ValueError("Cut changed, reload before saving")
                rev = takes.save(self.project, state)
                event = production.record(self.project, "checkpoint", "Saved source checkpoint", rev)
            else:
                event = production.review(self.project, data["kind"], data.get("text", ""),
                                          data["revision"], data.get("seconds"), data.get("mark"))
            self.send_data(json.dumps(event), "application/json")
        except (ValueError, KeyError, OSError) as exc:
            self.send_data(json.dumps({"error": str(exc)}), "application/json", 409)


def make_server(project, port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), DeskHandler)
    server.project = project.resolve() if project else None
    server.address = f"127.0.0.1:{server.server_port}"
    return server


def serve(project, port, browser=False):
    with make_server(project, port) as server:
        url = f"http://{server.address}/"
        print(f"REVA Studio  {url}  |  Ctrl+C to stop", flush=True)
        if browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
