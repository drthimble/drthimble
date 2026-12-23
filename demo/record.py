"""Record the tour of the demo as a GIF: from a chat to the memory, in Spine's app.

Usage: record.py SPINE_URL WIKIS OUT.gif (demo.sh record calls it). Needs Google Chrome, driven by
playwright, and ffmpeg. It clicks "Approve" and "Yes" for real, so the demo has to be set up
anew before the next recording. The wiki pages are Markdown files; they are shown as a forge
would show them, as plain HTML."""

import subprocess
import sys
import tempfile
import time
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

WIDTH, HEIGHT = 1200, 750
FPS = 10
OVERLAY = """([text, x, y]) => {
  let c = document.getElementById('tour-caption');
  if (!c) {
    c = document.createElement('div'); c.id = 'tour-caption';
    c.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99999;padding:16px 28px;' +
      'background:#12332c;color:#fff;font:600 21px -apple-system,Segoe UI,sans-serif';
    document.body.append(c);
    const p = document.createElement('div'); p.id = 'tour-pointer';
    p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2l15 12-7 1 4 7-3 1-4-7-5 5z" ' +
      'fill="#111" stroke="#fff" stroke-width="1.5"/></svg>';
    p.style.cssText = 'position:fixed;z-index:99999;pointer-events:none';
    document.body.append(p);
  }
  c.textContent = text;
  const p = document.getElementById('tour-pointer');
  p.style.left = x + 'px'; p.style.top = y + 'px';
}"""
PAGE = """<!doctype html><meta charset="utf-8"><style>
body{font:16px/1.55 -apple-system,Segoe UI,sans-serif;color:#1c1c1e;margin:0;background:#fff}
main{max-width:860px;margin:26px auto 90px;padding:0 28px} a{color:#0b7a5c}
.path{color:#6b6b70;font:14px ui-monospace,Menlo,monospace;border-bottom:1px solid #e3e3e6;padding-bottom:10px}
code{background:#f3f3f5;padding:1px 5px;border-radius:5px} h1{font-size:30px} h2{font-size:21px}
</style><main><div class="path">%s</div>%s</main>"""


class Tour:
    def __init__(self, page, folder: Path):
        self.page, self.folder = page, folder
        self.shots: list[tuple[Path, float]] = []
        self.x, self.y, self.text = WIDTH * 0.6, HEIGHT * 0.6, ""

    def shot(self, seconds: float) -> None:
        self.page.evaluate(OVERLAY, [self.text, self.x, self.y])
        path = self.folder / f"{len(self.shots):04d}.png"
        self.page.screenshot(path=path)
        self.shots.append((path, seconds))

    def say(self, text: str, seconds: float) -> None:
        self.text = text
        self.shot(seconds)

    def move(self, target) -> None:
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        x, y = box["x"] + min(box["width"] / 2, 60), box["y"] + box["height"] / 2
        from_x, from_y = self.x, self.y
        for step in range(1, 7):
            self.x = from_x + (x - from_x) * step / 6
            self.y = from_y + (y - from_y) * step / 6
            self.shot(1 / FPS)
        self.shot(0.4)

    def click(self, target) -> None:
        self.move(target)
        target.click()
        self.page.wait_for_load_state("networkidle")

    def file(self, wiki: Path, path: Path, lines: int | None = None) -> None:
        """A page of a wiki, without its front matter."""
        body = path.read_text(encoding="utf-8").split("\n---\n", 1)[-1]
        if lines:
            body = "\n".join(body.splitlines()[:lines])
        self.page.set_content(PAGE % (f"{wiki.name} / {path.relative_to(wiki)}",
                                      markdown.markdown(body, extensions=["tables", "sane_lists"])))

    def write(self, out: Path) -> None:
        listing = self.folder / "list.txt"
        rows = [f"file '{path}'\nduration {seconds}" for path, seconds in self.shots]
        listing.write_text("\n".join([*rows, f"file '{self.shots[-1][0]}'"]) + "\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                        "-vf", (f"fps={FPS},scale=1000:-1:flags=lanczos,split[a][b];"
                               "[a]palettegen=max_colors=96:stats_mode=diff[p];"
                               "[b][p]paletteuse=dither=none:diff_mode=rectangle"), str(out)], check=True)


def main(url: str, wikis: Path, out: Path) -> None:
    base = url.split("/start")[0]
    with sync_playwright() as play, tempfile.TemporaryDirectory() as folder:
        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, color_scheme="light",
                                locale="en-US")
        tour = Tour(page, Path(folder))
        page.goto(url, wait_until="networkidle")
        tour.say("Your AI chats from every tool, collected in one place", 3)

        page.goto(f"{base}/approvals", wait_until="networkidle")
        family = page.locator("#sink-family")
        family.scroll_into_view_if_needed()
        tour.say("You decide which chats a shared wiki gets", 2.5)
        tour.click(family.get_by_role("link", name="Sourdough: when is the dough ready?"))
        page.mouse.wheel(0, 330)  # past the front matter, to the summary
        page.wait_for_timeout(300)
        tour.say("Every chat gets a title, tags and a summary", 3)
        page.goto(f"{base}/approvals", wait_until="networkidle")
        row = page.locator("#sink-family tr", has_text="Sourdough: when is the dough ready?")
        tour.text = "Approve it"
        tour.click(row.locator("input[type=checkbox]"))
        tour.click(page.locator("#sink-family").get_by_role("button", name="Approve selected"))
        time.sleep(4)
        page.goto(f"{base}/approvals", wait_until="networkidle")
        tour.shot(1.2)

        page.goto(f"{base}/facts", wait_until="networkidle")
        proposal = page.locator("form.proposal", has_text="03:30").first
        proposal.scroll_into_view_if_needed()
        tour.say("A chat contradicts a page you wrote? Spine proposes the edit (beta)", 3.5)
        tour.text = "Nothing is written without your yes"
        tour.click(proposal.get_by_role("button", name="Yes"))
        time.sleep(5)
        facts = wikis / "facts"
        tour.file(facts, facts / "homelab" / "backup.md")
        tour.say("Your page is up to date", 3)

        home = wikis / "home"
        topic = next(p for p in sorted((home / "cooking").glob("sourdough-*.md")))
        tour.file(home, topic)
        tour.say("And every topic gets a wiki page of its own, with its sources", 4)
        browser.close()
        tour.write(out)
    print(f"{out}: {sum(s for _, s in tour.shots):.0f} s, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
