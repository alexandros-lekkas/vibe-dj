"""Loopback score server. No rendered audio is needed for live playback."""

import json
import math
import subprocess
import time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import composer
from music import KITS, LIBRARY, choose_key, names
from sequence import events

ROOT = Path(__file__).resolve().parent
TAKES = ROOT / "takes"
SAMPLES = {v[0] for v in LIBRARY.values()}
SCRIPTS = {
    "icons.js",
    "studio.js",
    "bank.js",
    "production.js",
    "mixdown.js",
    "arrange.js",
    "reload.js",
}


@lru_cache(maxsize=128)
def timeline(path, version):
    song = json.loads(path.read_text())
    bars = song["bars"]
    sections = song["sections"]
    swing = song.get("swing", 0)
    if not (
        isinstance(bars, int)
        and 1 <= bars <= 1024
        and len(song["chords"]) == bars
        and sections
        and 20 <= song["bpm"] <= 400
        and -1 < swing < 1
    ):
        raise ValueError("Invalid timing or chords")
    parts = names(song)
    for section in sections:
        if not isinstance(section, list) or set(section).difference(parts):
            raise ValueError("Unknown instrument")
    tracks = {part: list(events(song, part)) for part in parts}
    for notes in tracks.values():
        for start, length, n, velocity in notes:
            if not (
                0 <= start < bars * 16 * len(sections)
                and 0 < length <= bars * 16
                and 0 <= n <= 127
                and 0 <= velocity <= 1
            ):
                raise ValueError("Invalid note")
    gain = {part: song.get("gain", {}).get(part, 1) for part in parts}
    if not all(math.isfinite(g) for g in gain.values()):
        raise ValueError("Invalid gain")
    return {
        "bars": bars * len(sections),
        "bpm": song["bpm"],
        "swing": swing,
        "tracks": tracks,
        "instruments": song.get("instruments", {}),
        "gain": gain,
        "key": song.get("key", choose_key(song.get("melody", []))),
        "genre": song.get("genre", "House"),
        "version": str(version),
    }


def catalog():
    songs = []
    for folder in TAKES.glob("*"):
        if folder.is_symlink() or not folder.is_dir():
            continue
        score = folder / "song.json"
        if score.is_symlink():
            continue
        try:
            version = score.stat().st_mtime_ns
            data = timeline(score, version)
            songs.append(
                {"name": folder.name, "bpm": data["bpm"], "version": str(version)}
            )
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
            OverflowError,
        ):
            continue
    return sorted(songs, key=lambda song: int(song["version"]), reverse=True)


def assets():
    versions = {
        name: str((ROOT / name).stat().st_mtime_ns)
        for name in ("player.html", "synth.js", "grooves.json", "favicon.svg", *SCRIPTS)
    }
    for sample in SAMPLES:
        path = ROOT / "samples" / (sample + ".flac")
        try:
            versions[sample] = str(path.stat().st_mtime_ns)
        except FileNotFoundError:
            continue
    return versions


class Player(BaseHTTPRequestHandler):
    def watch(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        previous = None
        versions = None
        heartbeat = time.monotonic()
        try:
            while True:
                current = assets()
                if current != versions:
                    self.wfile.write(
                        f"event: assets\ndata: {json.dumps(current)}\n\n".encode()
                    )
                    versions = current
                items = catalog()
                if items != previous:
                    self.wfile.write(f"data: {json.dumps(items)}\n\n".encode())
                    previous = items
                elif time.monotonic() - heartbeat > 10:
                    self.wfile.write(b": alive\n\n")
                    heartbeat = time.monotonic()
                self.wfile.flush()
                time.sleep(0.1)
        except ConnectionError:
            return

    def reply(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get("Host") in {
            f"{host}:{self.server.server_port}" for host in ["localhost", "127.0.0.1"]
        }

    def do_POST(self):
        if (
            self.path != "/compose"
            or not self.local()
            or self.headers.get("Origin") != "http://" + self.headers["Host"]
            or self.headers.get("Content-Type") != "application/json"
            or self.headers.get("X-Vibe-Edit") != "1"
        ):
            return self.reply({"error": "Local requests only."}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 400000:
                return self.reply({"error": "Score too large."}, 413)
            payload = json.loads(self.rfile.read(length))
            result = composer.compose(payload)
            self.reply(result)
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
            self.reply({"error": "Invalid edit. The song was left unchanged."}, 400)
        except ValueError as e:
            self.reply({"error": str(e)}, 400)
        except (OSError, subprocess.SubprocessError):
            self.reply(
                {"error": "Codex unavailable. The song was left unchanged."}, 503
            )

    def do_GET(self):
        if not self.local():
            return self.reply({"error": "Unknown host"}, 403)

        path = unquote(urlsplit(self.path).path)
        if path == "/":
            body = (ROOT / "player.html").read_bytes()
            mime = "text/html; charset=utf-8"
        elif path.startswith("/") and path[1:] in SCRIPTS:
            body = (ROOT / path[1:]).read_bytes()
            mime = "text/javascript"
        elif path == "/account":
            return self.reply({"connected": composer.connected()})
        elif path == "/grooves.json":
            body = (ROOT / "grooves.json").read_bytes()
            mime = "application/json"
        elif path == "/synth.js":
            body = (ROOT / "synth.js").read_bytes()
            version = parse_qs(urlsplit(self.path).query).get("v", [""])[0]
            if version.isdecimal():
                body = f'const processorName="live-{version}";\n'.encode() + body
            mime = "text/javascript"
        elif path == "/favicon.svg":
            body = (ROOT / "favicon.svg").read_bytes()
            mime = "image/svg+xml"
        elif path == "/library":
            body = json.dumps(LIBRARY).encode()
            mime = "application/json"
        elif path == "/kits":
            body = json.dumps(KITS).encode()
            mime = "application/json"
        elif path.startswith("/samples/") and path[9:] in SAMPLES:
            source = ROOT / "samples" / (path[9:] + ".flac")
            if not source.is_file() or source.is_symlink():
                self.send_error(404)
                return
            body = source.read_bytes()
            mime = "audio/flac"
        elif path == "/watch":
            return self.watch()
        elif path == "/songs":
            body = json.dumps(catalog()).encode()
            mime = "application/json"
        elif path.startswith("/timeline/"):
            name = path.removeprefix("/timeline/")
            item = next((s for s in catalog() if s["name"] == name), None)
            if not item:
                self.send_error(404)
                return
            body = json.dumps(
                timeline(TAKES / name / "song.json", int(item["version"]))
            ).encode()
            mime = "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 49321), Player).serve_forever()
