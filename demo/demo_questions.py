"""The demo of Colliculus: a home wiki of invented chats, for `colli run` to find questions in.

Usage: demo_questions.py FOLDER SPINE_TOML (demo.sh calls it in Colliculus' environment). FOLDER gets
spine/ (a spine.toml and the home wiki), colliculus.toml and the texts of "What you like". The language
model is the one of [enrich] in SPINE_TOML, copied into FOLDER only: record.py lets no picture show it."""
import json
import sys
import tomllib
from datetime import datetime, timedelta
from pathlib import Path

import tomlkit
from colliculus.taste import write_taste

NOW = datetime.now().astimezone()
# key: (days ago, title, topic, what the user asked, what stayed open, what was decided)
CHATS = {
    "nas": (171, "A home server for photos and films", "homelab/backup",
            ["Do I still need a backup when I have two disks?"], [], ["Two disks as a mirror."]),
    "restic": (126, "Backup plan for the home server", "homelab/backup",
               ["How do I know that I could restore everything?"], ["Nobody tried a full restore."],
               ["restic every night, a copy offsite every week."]),
    "restore": (61, "Backup: a new start time", "homelab/backup",
                ["Would a full restore still work after this change?"], ["A full restore is still untested."],
                ["The backup starts at 03:30."]),
    "disk": (8, "One of the disks makes a noise", "homelab/backup",
             ["Could I restore everything today if the disk dies?"], ["The restore was never tried."], []),
    "notes1": (143, "Which app for my notes?", "tech/notes",
               ["Is there something better for my notes than a folder of text files?"], [], ["Text files for now."]),
    "notes2": (84, "Searching my notes takes too long", "tech/notes",
               ["Is there a better tool for my notes by now?"], ["No other app was tried."], []),
    "notes3": (17, "Notes on the phone", "tech/notes",
               ["Is there by now something better for my notes that also works on the phone?"],
               ["The text files do not sync to the phone."], []),
    "laptop": (72, "Choose a laptop for photo editing", "tech/laptop",
               ["Which laptop is best for Lightroom for about 1500 euros?"],
               ["Which laptop to buy: nothing was decided."], []),
    "guitar": (118, "Learn the basics of music theory", "music/theory",
               ["Where do I start with music theory as a guitarist?"], [], ["The major scale first, ten minutes a day."]),
    "chords": (54, "Chords that fit together", "music/theory",
               ["Why do these three chords sound right together?"], ["Which song to learn with it."], []),
    "starter": (33, "Sourdough starter keeps collapsing", "cooking/sourdough",
                ["How often must I feed the starter when I bake only twice a month?"],
                ["Whether a starter is worth it for two loaves a month."], []),
    "tomato": (150, "Tomatoes with yellow leaves", "garden/tomatoes",
               ["Is it the water or the soil?"], [], ["Less water, and feed them every two weeks."]),
    "csv": (12, "Refactor the CSV importer again", "coding/importer",
            ["Is there a library that does what my importer does?"],
            ["Whether to keep the importer or to replace it."], ["Split into a reader and a validator."]),
    "lisbon": (95, "Plan a weekend in Lisbon", "travel/lisbon",
               ["Two days in Lisbon without a car: what should I not miss?"], [], ["Alfama first, Belém on day two."]),
}
MINE = "I like questions about what I started and never finished.\nNo questions about work."
NEVER = "- Should you repot the basil?"


def day(ago: int) -> str:
    return (NOW - timedelta(days=ago)).date().isoformat()


def write_chat(home: Path, key: str) -> None:
    """A chat file as Spine writes it (spine/wiki/lang/en/chat.md)."""
    ago, title, topic, asked, left_open, decided = CHATS[key]
    front = {"author": "spine:Demo User", "chat_id": f"chatgpt:{key}", "source": "chatgpt", "title": title,
             "chat_date": f"{day(ago)}T10:00:00+00:00", "updated": day(ago), "content_fingerprint": f"demo-{key}",
             "tags": [topic.split("/")[0]], "topics": [topic]}
    lists = {"User questions": asked, "Decisions": decided, "State changes": [], "Rejected": [],
             "Open questions": left_open}
    body = "\n\n".join(f"## {head}\n\n" + ("\n".join(f"- {item}" for item in items) or "—")
                       for head, items in lists.items())
    path = home / "chats" / day(ago)[:4] / f"chatgpt-{key}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    head = "".join(f"{name}: {json.dumps(value)}\n" for name, value in front.items())
    path.write_text(f"---\n{head}---\n\n# {title}\n\n## Summary\n\nAn invented chat.\n\n{body}\n", encoding="utf-8")


def spine_toml(source: Path) -> str:
    """The demo's spine.toml: its own home wiki, the language model of `source`, in English."""
    enrich = tomllib.loads(source.read_text(encoding="utf-8"))["enrich"]
    enrich = {key: value for key, value in enrich.items() if key not in ("tags", "prompt")} | {"language": "en"}
    if "api_key_file" in enrich:
        enrich["api_key_file"] = str(source.parent / Path(enrich["api_key_file"]).expanduser())
    home = {"provider": "wiki", "repo": "home", "home": True, "language": "en"}
    return tomlkit.dumps({"author": "Demo User", "app": {"port": 47219}, "enrich": enrich, "sinks": {"home": home}})


folder, source = Path(sys.argv[1]), Path(sys.argv[2]).expanduser()
home = folder / "spine" / "home"
home.mkdir(parents=True)
(folder / "spine" / "spine.toml").write_text(spine_toml(source), encoding="utf-8")
(folder / "colliculus.toml").write_text('include = "spine/spine.toml"\n\n[server]\nport = 47220\n', encoding="utf-8")
for key in CHATS:
    write_chat(home, key)
for name, words in (("mine", MINE), ("never", NEVER)):
    write_taste(folder / "taste", name, words)
print(f"demo of Colliculus: {len(CHATS)} chats")
