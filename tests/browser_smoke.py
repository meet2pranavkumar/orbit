"""Optional Playwright test using the built files at a nested repository path."""

from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from tempfile import TemporaryDirectory
from functools import partial
from playwright.sync_api import sync_playwright
import shutil, json, os

with TemporaryDirectory() as root, sync_playwright() as pw:
    shutil.copytree("dist", Path(root) / "orbit")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root))
    Thread(target=server.serve_forever, daemon=True).start()
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
    data = json.loads(Path("dist/feed.json").read_text())
    for width in [390, 1360]:
        page = b.new_page(viewport={"width": width, "height": 900}, timezone_id="Asia/Kolkata")
        page.set_default_timeout(4000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/orbit/")
        page.locator("article").first.wait_for()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.get_by_role("heading", name="B.Tech internships").wait_for()
        page.get_by_role("button", name="B.Tech named", exact=True).click()
        if any(r.get("btech")=="explicit" for r in data["items"]):
            page.locator("article").first.wait_for()
            assert all("B.Tech named" in card for card in page.locator("article").all_inner_texts())
        page.locator(".tabs button").filter(has_text="Free courses").click()
        page.locator(".discovery button").filter(has_text="Added Today").click()
        page.locator(".discovery button").filter(has_text="Any time").click()
        page.locator(".tools button").filter(has_text="Free certificate").click()
        page.locator(".cert").first.wait_for()
        page.locator(".save").first.click()
        page.reload()
        page.locator(".save[aria-pressed=true]").first.wait_for()
        page.locator(".tabs button").filter(has_text="Student ambassadors").click()
        page.locator(".discovery button").filter(has_text="Closing Soon").click()
        page.locator(".tabs button").filter(has_text="Free courses").click()
        row = next(r for r in data["items"] if r.get("adapter") == "github")
        page.locator(".search input").fill(row["x"])
        page.locator("article").first.wait_for()
        assert row["x"] in page.locator("article").first.inner_text()
        assert not errors, errors
        print("Passed browser checks at", width)
    b.close()
    server.shutdown()
