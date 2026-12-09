#!/usr/bin/env python3
"""Tiny localhost server for palette-preview galleries (G3).

Serves a previews directory on 127.0.0.1 and records the user's palette
× style choice: the gallery's "choose" button POSTs /choose
{palette, style, paletteIndex, styleIndex, name, file}, which this
server saves verbatim as choice.json next to the gallery (the agent then
reads it at the design-lock gate). Binds localhost only; no external
exposure. Prints exactly one URL line for the agent to relay to the user.

Usage:
  serve_previews.py DIR [--port 0]      # foreground (Ctrl-C stops)
  serve_previews.py DIR --detach        # background daemon, prints URL
  serve_previews.py DIR --stop          # stop a detached server
State: DIR/server.json {url, port, pid, dir}; choice: DIR/choice.json
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def make_handler(directory):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(directory), **kw)

        def log_message(self, fmt, *a):  # quiet
            pass

        def list_directory(self, path):
            self.send_error(404, "Not Found")
            return None

        def do_POST(self):
            if self.path.split("?")[0] != "/choose":
                self.send_error(404, "Not Found")
                return
            try:
                n = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(min(n, 4096)) if n > 0 else b"{}"
                data = json.loads(body or b"{}")
                if not isinstance(data, dict):
                    raise ValueError("choice payload must be a JSON object")
            except Exception:
                self.send_error(400, "Bad JSON")
                return
            # Preserve the full submitted choice (palette + style fields);
            # a flat "index" is only filled for legacy payloads.
            choice = dict(data)
            if choice.get("index") is None and choice.get("paletteIndex") is not None:
                choice["index"] = choice["paletteIndex"]
            choice["chosenAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            (Path(directory) / "choice.json").write_text(
                json.dumps(choice, ensure_ascii=False, indent=1), encoding="utf-8")
            payload = json.dumps({"ok": True, "choice": choice}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
    return Handler


def serve(directory, port):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(directory))
    real_port = httpd.server_address[1]
    url = f"http://127.0.0.1:{real_port}/gallery.html"
    state = {"url": url, "port": real_port, "pid": os.getpid(), "dir": str(directory)}
    (Path(directory) / "server.json").write_text(json.dumps(state, indent=1), encoding="utf-8")
    print(url, flush=True)
    try:
        httpd.serve_forever()
    finally:
        try:
            (Path(directory) / "server.json").unlink()
        except FileNotFoundError:
            pass


def stop(directory):
    sf = Path(directory) / "server.json"
    if not sf.is_file():
        print("no server running (no server.json)")
        return 0
    pid = json.loads(sf.read_text(encoding="utf-8")).get("pid")
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"stopped pid {pid}")
    except (ProcessLookupError, TypeError):
        print(f"pid {pid} not running")
    try:
        sf.unlink()
    except FileNotFoundError:
        pass
    return 0


def detach(directory, port):
    # already running?
    sf = Path(directory) / "server.json"
    if sf.is_file():
        try:
            st = json.loads(sf.read_text(encoding="utf-8"))
            urllib.request.urlopen(st["url"], timeout=2)
            print(st["url"])
            return 0
        except Exception:
            pass
    log = open(Path(directory) / "server.log", "ab")
    proc = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), str(directory), "--port", str(port)],
        stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    for _ in range(60):
        if sf.is_file():
            try:
                st = json.loads(sf.read_text(encoding="utf-8"))
                urllib.request.urlopen(st["url"], timeout=2)
                print(st["url"])
                return 0
            except Exception:
                pass
        if proc.poll() is not None:
            print(f"FAIL server exited early (see {directory}/server.log)")
            return 1
        time.sleep(0.15)
    print("FAIL server did not come up in time")
    return 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory")
    ap.add_argument("--port", type=int, default=0, help="0 = auto (default)")
    ap.add_argument("--detach", action="store_true", help="run in background, print URL")
    ap.add_argument("--stop", action="store_true", help="stop a detached server")
    args = ap.parse_args()
    directory = Path(args.directory).resolve()
    if not directory.is_dir():
        print(f"FAIL not a directory: {directory}")
        sys.exit(1)
    if args.stop:
        sys.exit(stop(directory))
    if args.detach:
        sys.exit(detach(directory, args.port))
    serve(directory, args.port)


if __name__ == "__main__":
    main()
