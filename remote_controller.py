"""Local web remote for Bujji's pan and tilt servos."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from esp32_link import ESP32Link


PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Bujji Remote</title>
  <style>
    :root { color-scheme: dark; font-family: system-ui, sans-serif; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: radial-gradient(ellipse at top, #233b58, #101827 65%); color: #eef5ff; }
    main { width: min(440px, calc(100% - 36px)); padding: 28px; box-sizing: border-box;
      border: 1px solid #40536e; border-radius: 22px; background: #182438eF;
      box-shadow: 0 20px 70px #0008; }
    h1 { margin: 0 0 4px; font-size: 1.7rem; } .sub { color: #a9bad1; margin: 0 0 28px; }
    .control { margin: 24px 0; } .label { display: flex; justify-content: space-between;
      align-items: center; margin-bottom: 12px; font-weight: 650; }
    output { color: #76e2d2; font-variant-numeric: tabular-nums; }
    input[type=range] { width: 100%; accent-color: #60d8c7; }
    .ends { display: flex; justify-content: space-between; color: #91a3bc; font-size: .8rem; }
    .buttons { display: flex; gap: 10px; margin-top: 28px; }
    button { flex: 1; padding: 12px; border: 0; border-radius: 12px; cursor: pointer;
      font-weight: 700; color: #10202a; background: #72ddce; }
    button.secondary { background: #30425a; color: #eef5ff; }
    #status { min-height: 1.4em; margin: 18px 0 0; color: #a9bad1; font-size: .9rem; }
    #status.error { color: #ff9c9c; }
  </style>
</head>
<body><main>
  <h1>🤖 Bujji Remote</h1><p class="sub">Pan and tilt control</p>
  <section class="control">
    <div class="label"><label for="pan">Pan</label><output id="panValue">90°</output></div>
    <input id="pan" type="range" min="20" max="160" value="90">
    <div class="ends"><span>Left · 20°</span><span>Right · 160°</span></div>
  </section>
  <section class="control">
    <div class="label"><label for="tilt">Tilt</label><output id="tiltValue">90°</output></div>
    <input id="tilt" type="range" min="30" max="150" value="90">
    <div class="ends"><span>Up · 30°</span><span>Down · 150°</span></div>
  </section>
  <div class="buttons"><button id="center">Center</button><button class="secondary" id="reset">Reset</button></div>
  <p id="status" role="status">Connecting to controller…</p>
</main>
<script>
  const pan = document.querySelector('#pan'), tilt = document.querySelector('#tilt');
  const status = document.querySelector('#status'); let timer;
  function showValues() {
    document.querySelector('#panValue').value = pan.value + '°';
    document.querySelector('#tiltValue').value = tilt.value + '°';
  }
  async function sendPose() {
    status.classList.remove('error'); status.textContent = 'Sending…';
    try {
      const response = await fetch('/api/pose', { method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({pan: Number(pan.value), tilt: Number(tilt.value)}) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Controller request failed');
      status.textContent = `Position sent · Pan ${result.pan}° · Tilt ${result.tilt}°`;
    } catch (error) { status.textContent = error.message; status.classList.add('error'); }
  }
  function changed() { showValues(); clearTimeout(timer); timer = setTimeout(sendPose, 120); }
  pan.addEventListener('input', changed); tilt.addEventListener('input', changed);
  document.querySelector('#center').addEventListener('click', () => {
    pan.value = 90; tilt.value = 90; showValues(); sendPose();
  });
  document.querySelector('#reset').addEventListener('click', async () => {
    pan.value = 90; tilt.value = 90; showValues();
    status.classList.remove('error'); status.textContent = 'Resetting…';
    try {
      const response = await fetch('/api/reset', {method: 'POST'});
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Reset failed');
      status.textContent = 'Bujji centered and reset';
    } catch (error) { status.textContent = error.message; status.classList.add('error'); }
  });
  showValues(); sendPose();
</script></body></html>"""


def make_handler(link: ESP32Link):
    class RemoteHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if urlparse(self.path).path != "/":
                self.send_error(404)
                return
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            path = urlparse(self.path).path
            if path == "/api/reset":
                link.reset()
                self._json(200, {"ok": True})
                return
            if path != "/api/pose":
                self._json(404, {"error": "Not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1024:
                    raise ValueError("Invalid request size")
                data = json.loads(self.rfile.read(length))
                pan = self._angle(data, "pan", 20, 160)
                tilt = self._angle(data, "tilt", 30, 150)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                self._json(400, {"error": str(exc)})
                return

            link.pose(pan, tilt)
            self._json(200, {"pan": link.pan, "tilt": link.tilt})

        @staticmethod
        def _angle(data, key, minimum, maximum):
            value = data.get(key) if isinstance(data, dict) else None
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{key} must be an integer")
            if not minimum <= value <= maximum:
                raise ValueError(f"{key} must be between {minimum} and {maximum}")
            return value

        def _json(self, status, value):
            body = json.dumps(value).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):
            print(f"[Remote] {self.address_string()} - {fmt % args}")

    return RemoteHandler


def main():
    parser = argparse.ArgumentParser(description="Bujji pan/tilt web remote")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: localhost)")
    parser.add_argument("--port", type=int, default=8765, help="Web port (default: 8765)")
    args = parser.parse_args()

    link = ESP32Link()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(link))
    print(f"Bujji Remote ready at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop the remote.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Bujji Remote.")
    finally:
        server.server_close()
        link.reset()
        link.close()


if __name__ == "__main__":
    main()
