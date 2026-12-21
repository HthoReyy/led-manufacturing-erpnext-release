"""A headless Chromium driven over its debugging protocol. The demo site must be running (scripts/demo_site.py start)."""
import base64
import json
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import requests
from websockets.sync.client import connect

BASE = "http://led-plan-demo.localhost:18511"
USERS = Path(__file__).resolve().parents[4] / "verification/plan010-runtime/users.json"


class Browser:
    def __init__(self, port, output):
        self.output, self.errors, self.number = Path(output), [], 0
        self.output.mkdir(parents=True, exist_ok=True)
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.process = subprocess.Popen(["/usr/bin/chromium-headless-shell", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", f"--user-data-dir={self.folder.name}",
            f"--remote-debugging-port={port}", "--remote-allow-origins=*", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(60):
            try:
                target = next(t for t in requests.get(f"http://127.0.0.1:{port}/json", timeout=2).json() if t["type"] == "page")
                break
            except (requests.RequestException, StopIteration):
                time.sleep(.25)
        self.socket = connect(target["webSocketDebuggerUrl"], max_size=None, proxy=None)
        for method in ("Page.enable", "Runtime.enable"):
            self.send(method)
        self.size()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.socket.close()
        os.killpg(self.process.pid, signal.SIGTERM)  # The command is a wrapper: stop the browser below it too.
        self.process.wait(10)
        self.folder.cleanup()

    def send(self, method, **params):
        self.number += 1
        self.socket.send(json.dumps({"id": self.number, "method": method, "params": params}))
        while True:
            message = json.loads(self.socket.recv(timeout=90))
            if message.get("method") == "Runtime.exceptionThrown":
                self.errors.append(message["params"]["exceptionDetails"].get("exception", {}).get("description", "error")[:500])
            if message.get("id") == self.number:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message["result"]

    def js(self, code):
        result = self.send("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"]["exception"].get("description"))
        return result["result"].get("value")

    def until(self, code, what, seconds=10):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if value := self.js(code):
                    return value
            except RuntimeError:
                pass  # The page is still loading.
            time.sleep(.15)
        self.picture("failure", full=False)
        raise AssertionError(f"Not seen: {what}. See failure.png")

    def size(self, width=1440, height=900, mobile=False):
        self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=mobile)

    def login(self, user):
        self.send("Page.navigate", url="about:blank")  # Requests of the previous person must not answer later.
        self.send("Network.clearBrowserCookies")
        self.send("Page.navigate", url=BASE + "/login")
        self.until("document.readyState === 'complete' && Boolean(window.frappe)", "login page")
        password = json.loads(USERS.read_text())[user]
        answer = self.js(f"fetch('/api/method/login', {{method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{usr: {json.dumps(user)}, pwd: {json.dumps(password)}}})}}).then(r => r.status)")
        assert answer == 200, f"Login of {user}: {answer}"

    def go(self, path, *texts):
        self.send("Page.navigate", url=f"{BASE}/{path}")
        self.says(*texts)

    def says(self, *texts, seconds=10):
        for text in texts:
            self.until(f"[...document.querySelectorAll('.page-container, .modal.show')].some(x => x.getClientRects().length && x.innerText.includes({json.dumps(text)}))", text, seconds)

    def click(self, text, within=".page-container, .modal.show"):
        """A real mouse click on the visible button, link or tab with this text."""
        spot = self.until(f"""(() => {{
            const seen = [...document.querySelectorAll(document.querySelector('.modal.show') ? '.modal.show' : {json.dumps(within)})].filter(x => x.getClientRects().length).flatMap(x => [...x.querySelectorAll('button, a, [role=tab]')]);
            const hit = seen.find(x => x.getClientRects().length && x.innerText.trim() === {json.dumps(text)});
            if (!hit) return null;
            hit.scrollIntoView({{block: 'center'}});
            const r = hit.getBoundingClientRect();
            return {{x: r.x + r.width / 2, y: r.y + r.height / 2}};
        }})()""", f"button {text}")
        for kind in ("mousePressed", "mouseReleased"):
            self.send("Input.dispatchMouseEvent", type=kind, x=spot["x"], y=spot["y"], button="left", clickCount=1)
        time.sleep(.3)

    def confirm(self):
        """Answers the open question with yes and waits until it is gone."""
        self.until("Boolean(document.querySelector('.modal.show'))", "question")
        time.sleep(.4)
        self.click("Có", ".modal.show")
        self.until("!document.querySelector('.modal.show')", "closed question", 20)

    def picture(self, name, full=True):
        time.sleep(.5)
        if full:
            height = self.js("Math.max(900, ...[...document.querySelectorAll('.led-planner')].filter(x => x.getClientRects().length).map(x => x.getBoundingClientRect().bottom + scrollY + 40))")
            self.size(height=min(4000, int(height)))
            time.sleep(.4)
        data = self.send("Page.captureScreenshot", format="png")["data"]
        (self.output / f"{name}.png").write_bytes(base64.b64decode(data))
        if full:
            self.size()
