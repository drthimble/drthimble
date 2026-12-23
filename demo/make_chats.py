"""Invented demo chats for screenshots: no real person, host or token."""
import json
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

out = Path(sys.argv[1])
# Dated back from today, so the overview always shows recent chats.
BASE = datetime.now(UTC).replace(hour=9, minute=0, second=0, microsecond=0) - timedelta(days=20)
CHATS = [
    ("Sourdough starter keeps collapsing", [
        ("My sourdough starter rises and then collapses after six hours. What is going on?",
         "It peaks and runs out of food. Feed it at the peak, or use a 1:5:5 ratio to slow it down."),
        ("Does the flour matter?", "Whole rye feeds it faster; switch to half rye for a steadier rise.")]),
    ("Plan a weekend in Lisbon", [
        ("Two days in Lisbon in March, no car. What should I not miss?",
         "Day one: Alfama and the castle, tram 28 early. Day two: Belém, then LX Factory."),
        ("Where do I get good pastéis de nata?", "Manteigaria in Chiado; go before ten to skip the line.")]),
    ("Tomatoes with yellow leaves", [
        ("The lower leaves of my tomato plants turn yellow. Should I worry?",
         "Lower leaves first usually means nitrogen or simply age. Remove them and feed lightly.")]),
    ("Backup plan for the home server", [
        ("I want nightly backups of my home server to an external disk and weekly offsite.",
         "Use restic: a nightly job to the disk, a weekly copy to an offsite repository, and test a restore monthly."),
        ("How long should I keep snapshots?", "Seven daily, four weekly, twelve monthly is a good start.")]),
    ("Choose a laptop for photo editing", [
        ("Budget around 1500 euros, mostly Lightroom. What matters most?",
         "A colour-accurate screen and at least 32 GB of memory; the CPU matters less than you think.")]),
    ("Learn the basics of music theory", [
        ("Where do I start with music theory as a guitarist?",
         "Learn the major scale and how chords are built from it; then the circle of fifths.")]),
    ("Sourdough: when is the dough ready?", [
        ("How do I know my sourdough is ready for shaping?",
         "It has grown by about half, the surface is domed and a few bubbles show at the sides."),
        ("And the poke test?", "Press a floured finger in: it should spring back slowly and leave a small dent.")]),
    ("Tomatoes: when to water", [
        ("How often should I water tomatoes in pots during a hot week?",
         "Every morning, deeply, until water runs out below; never let the pots dry out completely.")]),
    ("Backup: test a restore", [
        ("How do I test that my restic backups actually work?",
         "Restore one folder into a scratch directory each month and compare it; run `restic check` weekly.")]),
    # Contradicts pages/facts/homelab/backup.md, so the facts wiki gets a proposal.
    ("Backup: a new start time", [
        (("I moved the nightly restic backup of my home server: it now starts at 03:30 instead of 02:00, "
         "because the media scan ran at the same time. Anything else to adapt?"),
         "Move the weekly offsite copy too, so that it starts after the nightly backup at 03:30 has finished.")]),
]
CODE = [
    ("Refactor the CSV importer", "Split the importer into a reader and a validator.",
     "Done: reader.py parses, validator.py checks the columns; the tests pass."),
    ("Add a dark mode toggle", "Add a dark mode toggle to the settings page.",
     "Added the toggle; it stores the choice and follows the system by default."),
]

def ts(i, j): return (BASE + timedelta(days=2 * i, minutes=j)).timestamp()

convs = []
for i, (title, turns) in enumerate(CHATS):
    cid = str(uuid.UUID(int=0xD0 << 120 | i))
    mapping = {"root": {"id": "root", "message": None, "parent": None}}
    parent, n = "root", 0
    for q, a in turns:
        for role, text in (("user", q), ("assistant", a)):
            n += 1; mid = f"m{n}"
            mapping[mid] = {"id": mid, "parent": parent, "message": {"id": mid, "author": {"role": role},
                "recipient": "all", "create_time": ts(i, n), "content": {"content_type": "text", "parts": [text]}}}
            parent = mid
    convs.append({"conversation_id": cid, "id": cid, "title": title, "create_time": ts(i, 0),
                  "current_node": parent, "mapping": mapping})
(out / "chatgpt").mkdir(parents=True, exist_ok=True)
(out / "chatgpt" / "conversations.json").write_text(json.dumps(convs, indent=1), encoding="utf-8")

proj = out / "claude-code" / "-Users-demo-projects-shop"
proj.mkdir(parents=True, exist_ok=True)
for k, (title, q, a) in enumerate(CODE):
    sid = str(uuid.UUID(int=0xC0 << 120 | k))
    t = BASE + timedelta(days=4 * k + 1)
    common = {"sessionId": sid, "version": "2.1.161", "cwd": "/Users/demo/projects/shop", "gitBranch": "main",
              "isSidechain": False, "entrypoint": "cli", "userType": "external"}
    lines = [
        {"type": "user", "uuid": f"{sid}-u1", "parentUuid": None, "timestamp": t.isoformat().replace("+00:00", ".000Z"),
         **common, "message": {"role": "user", "content": q}},
        {"type": "assistant", "uuid": f"{sid}-a1", "parentUuid": f"{sid}-u1",
         "timestamp": (t + timedelta(seconds=30)).isoformat().replace("+00:00", ".000Z"),
         **common, "message": {"role": "assistant", "content": [{"type": "text", "text": a}]}},
    ]
    (proj / f"{sid}.jsonl").write_text("\n".join(json.dumps(l) for l in lines) + "\n", encoding="utf-8")
print("demo chats:", len(convs), "chatgpt,", len(CODE), "claude-code")
