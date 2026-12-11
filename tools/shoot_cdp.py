"""Take signed-in screenshots of every screen by driving a private headless Edge through its debugging port.

Needs the app running on GHS_BASE (default http://localhost:8765) in demonstration mode (start it with GHS_DEMO_MODE=1) with an EMPTY database (start it with GHS_DB set to a new file and pass the same GHS_DB here): the script creates the administrator, adds the sample accounts and fills demo cases itself. Uses only the `websocket-client`
package and Edge itself, so nothing extra is downloaded.  Run:  python tools/shoot_cdp.py
"""
from __future__ import annotations

import base64
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ghs.accounts.demo import DEMO_PASSWORD  # noqa: E402

OUT = Path(__file__).resolve().parent / "demo"
BASE = os.environ.get("GHS_BASE", "http://localhost:8765")
ADMIN_PASSWORD = os.environ.get("GHS_REC_ADMIN_PASSWORD") or "Rec-" + secrets.token_urlsafe(12)   # random, for the throw-away recording database only
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9333
W, H = 1400, 1500


class Browser:
    """A very small Chrome DevTools Protocol client."""

    def __init__(self) -> None:
        """Start a private headless Edge and connect to it over the DevTools port."""
        self.proc = subprocess.Popen([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--remote-debugging-port={PORT}",
                                      f"--user-data-dir={tempfile.mkdtemp(prefix='ghs_cdp_')}", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
                target = next(t for t in tabs if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.5)
        self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], max_size=None, timeout=60)
        self.n = 0
        self.send("Page.enable")
        self.send("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)

    def send(self, method: str, **params):
        """Send one DevTools command and wait for its answer."""
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                return msg.get("result", {})

    def js(self, code: str):
        """Run JavaScript in the page and return the result."""
        r = self.send("Runtime.evaluate", expression=code, returnByValue=True, awaitPromise=True)
        return r.get("result", {}).get("value")

    def text(self) -> str:
        """All visible text on the page."""
        return self.js("document.body.innerText") or ""

    def wait_for(self, needle: str, seconds: int = 60) -> None:
        """Wait until the page shows some text, or fail after a timeout."""
        end = time.time() + seconds
        while time.time() < end:
            if needle in self.text():
                time.sleep(1.0)
                return
            time.sleep(0.5)
        raise TimeoutError(f"never saw {needle!r}; page says: {self.text()[:200]!r}")

    def go(self, path: str, needle: str) -> None:
        """Open a path of the app and wait for a sign that it loaded."""
        self.send("Page.navigate", url=BASE + path)
        self.wait_for(needle)

    def click_text(self, label: str, selector: str = "button, [role=tab], a") -> None:
        """Click the visible element whose text contains a label."""
        rect = self.js("""(() => { const l = %s; for (const e of document.querySelectorAll(%s)) {
            if (e.innerText && e.innerText.trim().replace(/\\s+/g, ' ').includes(l) && e.offsetParent !== null) {
              e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; } } return null; })()"""
                       % (json.dumps(label), json.dumps(selector)))
        if not rect:
            raise LookupError(f"no clickable {label!r}")
        for kind in ("mousePressed", "mouseReleased"):
            self.send("Input.dispatchMouseEvent", type=kind, x=rect[0], y=rect[1], button="left", clickCount=1)
        time.sleep(1.5)

    def fill(self, label: str, value: str) -> None:
        """Type a value into the input with this label."""
        self.js(f"document.querySelector('input[aria-label={json.dumps(label)}]').focus()")
        self.send("Input.insertText", text=value)

    def fill_area(self, label: str, value: str) -> None:
        """Type a value into the multi-line text box with this label."""
        self.js(f"document.querySelector('textarea[aria-label={json.dumps(label)}]').focus()")
        self.send("Input.insertText", text=value)

    def press_enter(self) -> None:
        """Press the Enter key."""
        for kind in ("keyDown", "keyUp"):
            self.send("Input.dispatchKeyEvent", type=kind, key="Enter", code="Enter", windowsVirtualKeyCode=13)

    def shot(self, name: str) -> None:
        """Save a screenshot as tools/demo/<name>.png."""
        time.sleep(1.0)
        data = self.send("Page.captureScreenshot", format="png")["data"]
        (OUT / f"{name}.png").write_bytes(base64.b64decode(data))
        print("saved", name)

    def sign_in(self, username: str, landing: str) -> None:
        """Open the sign-in page and sign in as a demo user."""
        self.go("/sign-in", "Staff sign in")
        self.fill("Username", username)
        self.fill("Password", DEMO_PASSWORD)
        self.press_enter()
        self.wait_for(landing)

    def close(self) -> None:
        """Close the connection and the browser."""
        self.ws.close()
        self.proc.terminate()


def main() -> None:
    """Create the administrator, add the sample accounts, then sign in as each role and save a screenshot of every screen."""
    OUT.mkdir(exist_ok=True)
    b = Browser()
    try:
        # ---- first run: the administrator is created first, then adds everyone else
        b.go("/", "Create the administrator")
        b.shot("setup")
        b.fill("Username", "admin")
        b.fill("Full name", "System Administrator")
        b.fill("Password", ADMIN_PASSWORD)
        b.fill("Repeat password", ADMIN_PASSWORD)
        b.click_text("Create administrator", "button")
        b.wait_for("add your team")
        b.click_text("Demonstration mode", "summary, [data-testid=stExpander] summary")
        b.click_text("Add sample accounts", "button")
        b.wait_for("sample accounts added")
        b.shot("accounts")
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "make_demo_data.py")], check=True)   # fills demo cases (uses GHS_DB)

        b.go("/", "Choose where to go")
        b.shot("home")
        b.go("/report", "What is happening?")
        # a community member shares a rumour (no sign-in): the system gives a reference number
        b.fill_area("Tell us what is happening", "Several children in our village have a fever and a red rash, and two have not been eating for days. "
                    "It started about four days ago after a market day.")
        b.fill("District", "Gulu")
        b.shot("report")                                  # the filled-in form, just before sending
        b.click_text("Send report", "button")
        b.wait_for("Your report was received")
        b.shot("reportsent")
        b.go("/sign-in", "Staff sign in")
        b.click_text("Sample accounts", "summary, [data-testid=stExpander] summary")
        b.shot("signin")

        b.sign_in("call.desk", "Your inbox")
        b.shot("calldesk")
        b.click_text("Open", "button")
        b.wait_for("What the community said")
        b.shot("case")

        b.sign_in("district.lead", "Your inbox")
        b.shot("district")

        b.sign_in("analyst", "Overview")
        b.shot("command")
        for label, needle, name in (("Alert queue", "Most urgent first", "queue"), ("7-1-7 timeliness", "are we fast enough", "timeliness"),
                                    ("Why this score?", "Why did this alert get its score", "explain")):
            b.click_text(label, "[role=tab]")
            b.wait_for(needle)
            b.shot(name)
    finally:
        b.close()


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent.parent)
    main()
