"""Record a tour of the demo as a GIF, and its scenes as still pictures with a page that shows them.

Usage: record.py TOUR APP_URL DEMO_DIR OUT.gif (demo.sh record calls it), where TOUR is one of
  memory    Spine: from a chat to the memory. Clicks "Approve" and "Yes" for real, so the demo has
            to be set up anew before the next recording. The wiki pages are Markdown files; they
            are shown as a forge would show them, as plain HTML.
  settings  Spine: what can be set. Saves nothing.
  thalamus  Thalamus: sources, trust, rights, a client's token (thrown away with the demo).
  colliculus  Colliculus: its questions, and what a talk with an agent leaves. The talk itself is
            drawn (talk()), no client is shown; its answer goes to the app through /mcp for real,
            so Colliculus has to be started anew before the next recording.
Next to OUT.gif it writes the folder OUT/ (01.png, 02.png, ...) and OUT.md, the same tour step by
step: nobody can stop a GIF to look closer. The three belong together (demo.sh copy).
Needs Google Chrome, driven by playwright, and ffmpeg."""

import asyncio
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import markdown
from fastmcp import Client
from playwright.sync_api import sync_playwright

WIDTH, HEIGHT = 1200, 750
FPS = 10
SCENE = 2  # seconds: a picture shown at least this long is a scene, and becomes a still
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

TALK = """<!doctype html><meta charset="utf-8"><style>
body{font:18px/1.5 -apple-system,Segoe UI,sans-serif;color:#1c1c1e;margin:0;background:#f6f6f7}
main{max-width:800px;margin:34px auto 90px;display:flex;flex-direction:column;gap:14px}
p{margin:0;padding:13px 18px;border-radius:16px;max-width:78%%;background:#fff;border:1px solid #e3e3e6}
p.you{align-self:flex-end;background:#dcefe8;border-color:#c5e2d7}
p.look{background:none;border:0;padding:0 18px;color:#6b6b70;font-size:15px}
</style><main>%s</main>"""


class Tour:
    def __init__(self, page, folder: Path):
        self.page, self.folder = page, folder
        self.shots: list[tuple[Path, float]] = []
        self.scenes: dict[str, Path] = {}  # caption -> its last still
        self.x, self.y, self.text = WIDTH * 0.6, HEIGHT * 0.6, ""
        self.secrets: list[str] = []  # what no picture may show

    def shot(self, seconds: float) -> None:
        shown = self.page.content().casefold()
        assert not any(secret.casefold() in shown for secret in self.secrets), "the page shows the language model"
        self.page.evaluate(OVERLAY, [self.text, self.x, self.y])
        path = self.folder / f"{len(self.shots):04d}.png"
        self.page.screenshot(path=path)
        self.shots.append((path, seconds))
        if seconds >= SCENE:
            still = self.folder / f"scene-{path.name}"
            self.page.screenshot(path=still, style="#tour-caption, #tour-pointer { display: none }")
            self.scenes[self.text] = still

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

    def show(self, target, text: str, seconds: float, top: int = 90) -> None:
        """Scroll until `target` is `top` pixels below the window's top, in steps, then say `text`."""
        self.text = text
        way = target.bounding_box()["y"] - top
        for _ in range(5):
            self.page.mouse.wheel(0, way / 5)
            self.page.wait_for_timeout(60)
            self.shot(1 / FPS)
        self.shot(seconds)

    def unfold(self, target) -> None:
        """Click the head of a fold (`details`), pointer first."""
        self.move(target)
        target.click()
        self.page.wait_for_timeout(250)

    def fold(self, name: str):
        """The card with this heading, a `details` of its own."""
        return self.page.locator("details.fold", has=self.page.locator("summary", has_text=re.compile(rf"^\s*{name}"))).first

    def card(self, name: str):
        return self.fold(name).locator("summary").first

    def go(self, url: str, text: str, seconds: float) -> None:
        self.page.goto(url, wait_until="networkidle")
        self.say(text, seconds)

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

    def talk(self, lines: list[tuple[str, str]]) -> None:
        """A talk with an agent, drawn: (who, text) with who "you", "agent" or "look"."""
        self.page.set_content(TALK % "".join(f'<p class="{who}">{text}</p>' for who, text in lines))

    def write(self, out: Path) -> None:
        listing = self.folder / "list.txt"
        rows = [f"file '{path}'\nduration {seconds}" for path, seconds in self.shots]
        listing.write_text("\n".join([*rows, f"file '{self.shots[-1][0]}'"]) + "\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                        "-vf", (f"fps={FPS},scale=1000:-1:flags=lanczos,split[a][b];"
                               "[a]palettegen=max_colors=96:stats_mode=diff[p];"
                               "[b][p]paletteuse=dither=none:diff_mode=rectangle"), str(out)], check=True)

    def write_stills(self, out: Path, title: str) -> None:
        """The scenes as OUT/NN.png and the page OUT.md, which expects both under images/."""
        name = out.stem
        folder = out.with_suffix("")
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        page = [f"# {title}, step by step", "",
                f"The scenes of [the moving tour](images/{name}.gif) as still pictures, to look at as long as",
                "you like. A click on a picture shows it larger. The chats and the user are invented.", ""]
        for number, (text, still) in enumerate(self.scenes.items(), 1):
            picture = f"{number:02d}.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(still), "-vf",
                            ("scale=1600:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];"
                             "[b][p]paletteuse=dither=none"), str(folder / picture)], check=True)
            page += [f"## {number}. {text}", "", f"![{text}](images/{name}/{picture})", ""]
        out.with_suffix(".md").write_text("\n".join(page), encoding="utf-8")


def memory(tour: Tour, base: str, demo: Path) -> None:
    page, wikis = tour.page, demo / "wikis"
    tour.say("Your AI chats from every tool, collected in one place", 3)

    tour.go(f"{base}/approvals", "You decide which chats a shared wiki gets", 2.5)
    family = page.locator("#sink-family")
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
    tour.file(home, next(p for p in sorted((home / "cooking").glob("sourdough-*.md"))))
    tour.say("And every topic gets a wiki page of its own, with its sources", 4)


def settings(tour: Tour, base: str, demo: Path) -> None:
    page = tour.page
    tour.go(f"{base}/settings/sources", "Sources: where your chats come from", 1.5)
    tour.unfold(tour.card("Sources"))
    tour.unfold(page.locator("#source-new > summary"))
    # The list of a <select> is no part of the page's picture: show it as a box instead.
    page.locator("#source-new select[name=format]").evaluate(
        "e => { e.size = e.querySelectorAll('option, optgroup').length; e.style.height = 'auto'; e.style.backgroundImage = 'none' }")
    tour.say("Claude, Claude Code, ChatGPT, OpenWebUI and more", 3)

    tour.go(f"{base}/settings/processing", "Processing: your tags and your language model", 1.5)
    tour.unfold(tour.card("Tags"))
    tour.say("Your own tags sort the chats", 2)
    tour.card("Tags").click()
    tour.unfold(tour.card("Language model"))
    tour.show(tour.card("Language model"), "Any OpenAI-compatible model, local or hosted", 3)

    tour.go(f"{base}/settings/sinks", "Sinks: where your chats go, wikis and Hindsight banks", 2)
    tour.unfold(tour.card("Wiki"))
    tour.show(tour.card("Wiki"), "As many wikis as you like, for yourself or shared", 2.5)
    tour.unfold(tour.fold("Wiki").locator("details.edit > summary").nth(1))
    tour.say("Each with its own rules: summaries or facts, topic pages, agents", 3)
    tour.card("Wiki").evaluate("e => e.parentElement.open = false")
    tour.unfold(tour.card("Hindsight"))
    tour.unfold(tour.fold("Hindsight").locator("details.edit > summary").nth(1))
    tour.show(tour.card("Hindsight"), "Banks: whole chats or summaries, by tag, automatic or approved by you", 4)

    tour.go(f"{base}/settings/data", "Backup and restore, and the companion apps Thalamus and Colliculus", 1)
    tour.unfold(tour.card("Backup"))
    tour.shot(3)


def thalamus(tour: Tour, base: str, demo: Path) -> None:
    page = tour.page
    tour.go(f"{base}/overview", "Thalamus: one endpoint for all your AI agents", 3)

    tour.go(f"{base}/sources", "Sources: what your agents may ask", 1.5)
    tour.unfold(tour.card("Wiki"))
    tour.unfold(tour.card("Hindsight"))
    tour.show(tour.card("Wiki"), "Your wikis and memory banks, each with a trust level", 4)
    tour.unfold(tour.fold("Wiki").locator("details.edit > summary").first)
    tour.say("You set how far agents should trust each one", 3)

    tour.go(f"{base}/users/user/demo", "Users: who may read what, and who may write", 3.5)

    tour.go(f"{base}/access", "Access: every client gets a token of its own", 1.5)
    tour.unfold(tour.card("Claude Code"))
    tour.unfold(page.locator("#new-token-claude_code > summary"))
    form = page.locator("#new-token-claude_code")
    form.get_by_label("Name of the token").fill("workstation")
    tour.click(form.get_by_role("button", name="Create token"))
    page.mouse.wheel(0, -5000)
    page.wait_for_timeout(300)
    tour.say("Copy the command, and Claude Code is connected", 4)


def answer(base: str, demo: Path, id: str, result: str, followups: list[str]) -> None:
    """Say what came out of the talk as an agent does, through /mcp."""
    token = (demo / "colliculus" / "secrets" / "mcp.token").read_text(encoding="utf-8").strip()

    async def call() -> None:
        async with Client(f"{base}/mcp", auth=token) as client:
            done = await client.call_tool("answer_question", {"id": id, "result": result, "followups": followups})
            assert done.data["ok"], done.data

    with ThreadPoolExecutor(1) as other:  # playwright holds the event loop of this thread
        other.submit(asyncio.run, call()).result()


def colliculus(tour: Tour, base: str, demo: Path) -> None:
    page = tour.page
    enrich = tomllib.loads((demo / "colliculus" / "spine" / "spine.toml").read_text(encoding="utf-8"))["enrich"]
    # Behind the forwarder the model's host is this computer's own, which the pages show for themselves.
    tour.secrets = [enrich["model"], *({urlsplit(enrich["base_url"]).hostname} - {"127.0.0.1"})]
    page.wait_for_timeout(1500)  # the row of Spine loads on its own
    tour.say("Colliculus finds the questions worth asking in your own AI chats", 3)

    tour.go(f"{base}/questions", "Some come up again and again, others were left lying", 3)
    first = page.locator("article.question").first
    tour.unfold(first.locator("details > summary").first)
    tour.say("Each one knows the chats it comes from", 2.5)
    first.locator("details > summary").first.click()

    laptop = page.locator("article.question", has_text="Choose a laptop for photo editing").first
    id = laptop.get_attribute("data-question")
    tour.text = "Pick one, and take it to your agent"
    tour.click(laptop.get_by_role("button", name="Talk about it"))
    tour.shot(2)

    talk = [("you", f"Let us talk about question {id} from Colliculus."),
            ("look", "searches your notes"),
            ("agent", ("Ten weeks ago you compared laptops for Lightroom, up to 1500 euros, and left it open. "
                       "Your notes name no purchase since. Where does it stand?"))]
    tour.talk(talk)
    tour.x, tour.y = WIDTH - 40, HEIGHT - 120
    tour.say("Your agent looks into your notes first, then asks you", 4)
    tour.talk([*talk, ("you", "The wish has passed. I edit on the tablet now, and that is good enough."),
               ("agent", "Then I settle it. One thing stayed open: are the photos on the tablet in your backup?")])
    tour.say("You answer in the talk, never in a form", 4)
    answer(base, demo, id, "The wish has passed: photos are edited on the tablet now, and that is good enough.",
           ["Are the photos on your tablet part of your backup?"])

    tour.go(f"{base}/done", "What came out is kept, and may lead to a new question", 4)
    tour.go(f"{base}/taste", "Say what you like to be asked, and what never again", 3)

    tour.go(f"{base}/connect", "Access: connect the agent you already use", 1.5)
    tour.click(page.get_by_role("button", name="Show token and snippets"))
    tour.unfold(tour.card("Claude Code"))
    tour.say("Copy the command, and Claude Code can ask you", 4)


TOURS = {"memory": (memory, "A tour of Spine's app"),
         "settings": (settings, "A tour of Spine's settings"),
         "thalamus": (thalamus, "A tour of Thalamus' app"),
         "colliculus": (colliculus, "A tour of Colliculus' app")}


def main(name: str, url: str, demo: Path, out: Path) -> None:
    with sync_playwright() as play, tempfile.TemporaryDirectory() as folder:
        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, color_scheme="light",
                                locale="en-US", device_scale_factor=2)
        page.set_default_timeout(8000)
        page.goto(url, wait_until="networkidle")
        tour = Tour(page, Path(folder))
        run, title = TOURS[name]
        run(tour, url.split("/start")[0], demo)
        browser.close()
        tour.write(out)
        tour.write_stills(out, title)
    print(f"{out}: {sum(s for _, s in tour.shots):.0f} s, {out.stat().st_size // 1024} KB, {len(tour.scenes)} stills")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
