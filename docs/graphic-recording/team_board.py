"""Draw the graphic recording "How a team remembers": python3 team_board.py"""

from __future__ import annotations

from pathlib import Path

from figures import Scene
from pen import BLUE, INK, MINT, ORANGE, RED, VIOLET

b = Scene(1664, 1024, seed=11)
heading, note = b.heading, b.note
PEOPLE = (("Ada", 340, ORANGE), ("Ben", 530, BLUE), ("Cleo", 720, RED))


def tick(x, y, c=MINT, s=1.0):
    b.line([(x - 9 * s, y), (x - 2 * s, y + 8 * s), (x + 12 * s, y - 11 * s)], w=5 * s, c=c, smooth=False, amp=.3)


def house(x, y, name, color, hair):
    """A home, with its person and a memory of their own; y is the floor."""
    b.line([(x + 14, y - 86), (x + 14, y), (x + 300, y), (x + 300, y - 86)], smooth=False, fill="#ffffff", w=3.8)
    b.line([(x - 8, y - 82), (x + 157, y - 146), (x + 322, y - 82)], smooth=False, closed=True, fill="#e6f5f0", w=3.8)
    # person
    b.line([(x + 36, y - 2), (x + 40, y - 32), (x + 62, y - 42), (x + 84, y - 32), (x + 88, y - 2)], fill=color, w=3.4)
    b.circle(x + 62, y - 62, 20, w=3.4, fill="#fff6ec")
    if hair == 0:
        b.line([(x + 41, y - 58), (x + 46, y - 82), (x + 64, y - 86), (x + 80, y - 80), (x + 84, y - 56)], w=6)
    elif hair == 1:
        for u in (48, 56, 64, 72):
            b.line([(x + u, y - 76), (x + u + 1, y - 83)], w=5, amp=0)
    else:
        b.circle(x + 62, y - 90, 8, w=3, fill=INK)
        b.line([(x + 44, y - 70), (x + 62, y - 82), (x + 80, y - 70)], w=6)
    for u in (55, 69):
        b.circle(x + u, y - 62, 1.6, w=2.2, fill=INK)
    b.line([(x + 54, y - 54), (x + 62, y - 50), (x + 70, y - 54)], w=2.6)
    b.text(name, x + 157, y - 96, 19, anchor="m", w=3.4, nib=.5)
    # the log and the wiki
    b.line([(x + 122, y - 66), (x + 176, y - 68), (x + 178, y - 12), (x + 124, y - 10)], closed=True, smooth=False,
           fill="#bfeadd", w=3)
    note("log", x + 150, y - 33, anchor="m", size=16)
    b.line([(x + 202, y - 62), (x + 243, y - 55), (x + 284, y - 62), (x + 284, y - 14), (x + 243, y - 7), (x + 202, y - 14)],
           closed=True, smooth=False, fill="#e0d4f5", c=VIOLET, w=3)
    note("wiki", x + 243, y - 29, anchor="m", size=16)


def card(x, y, text, color, ok):
    """A chat: approved, or staying home."""
    w = b.width(text, 16) + 24
    b.box(x + 3, y + 4, w, 32, c="none", fill="#23262b22")
    b.box(x, y, w, 32, w=3, c=color if ok else "#8b939c", fill="#ffffff" if ok else "#e9edee")
    note(text, x + 12, y + 23, c=INK if ok else "#6d757e")
    return x + w


# ---------------------------------------------------------------- washes
b.wash(212, 510, 210, 320, "#35c9a2", op=.035)
b.wash(585, 510, 130, 310, "#f7a13c", op=.035)
b.wash(970, 395, 270, 205, "#9a6fe0", op=.05)
b.wash(1430, 345, 210, 165, "#35c9a2")
b.wash(1430, 700, 215, 155, "#57a9ee", op=.045)

# ---------------------------------------------------------------- title
b.text("HOW A TEAM REMEMBERS", 52, 96, 62, w=10, nib=.75, sp=3.0, shadow="#23262b38")
b.line([(56, 118), (400, 112), (760, 117), (1100, 111)], w=7, c=MINT, nib=.5)
note("Your memory stays yours. Your team gets what you approve.", 58, 152, size=19)
for p in ([(1198, 58), (1168, 76), (1192, 92), (1170, 116), (1206, 114)],
          [(1620, 52), (1648, 70), (1626, 88), (1648, 112), (1612, 114)]):
    b.line(p, smooth=False, closed=True, fill="#cdbdec", w=3)
b.line([(1194, 40), (1400, 33), (1622, 36), (1624, 120), (1410, 116), (1196, 123)], closed=True, smooth=False,
       fill="#ffffff", w=3.6)
b.text("MANY HEADS,", 1409, 70, 23, anchor="m", w=3.8, c=MINT, nib=.5, sp=2.5)
b.text("ONE SHARED WIKI", 1409, 106, 23, anchor="m", w=3.8, c=VIOLET, nib=.5, sp=2.5)

# ---------------------------------------------------------------- 1 everyone at home
b.badge(1, 74, 214)
heading("TO EACH THEIR OWN", 108, 228, MINT, size=24)
for i, (name, y, color) in enumerate(PEOPLE):
    house(52, y + 62, name, color, i)
note("own chats, own log, own wiki", 212, 818, anchor="m", size=17)

# ---------------------------------------------------------------- 2 you approve
b.badge(2, 478, 214)
heading("YOU APPROVE", 512, 228, ORANGE, size=24)
for (_, y, color), yes, no in zip(PEOPLE, ("VPN setup", "build fix", "backup plan"),
                                  ("my salary", "gift ideas", "doctor"), strict=True):
    b.line([(376, y + 2), (410, y - 18), (456, y - 20)], w=4.5, c=color, nib=.2)
    b.line([(376, y + 16), (410, y + 36), (456, y + 38)], w=4.5, c="#9aa1a9", nib=.2)
    end = card(464, y - 36, yes, color, True)
    tick(end + 20, y - 18)
    end = card(464, y + 22, no, color, False)
    note("stays home", end + 10, y + 45, c=RED)
note("only the tags you pick,", 585, 808, anchor="m")
note("only the chats you OK", 585, 833, anchor="m")
b.arrow([(652, 322), (694, 322), (742, 340)], c=ORANGE, w=8, head=20)
b.arrow([(652, 512), (700, 500), (752, 462)], c=BLUE, w=8, head=20)
b.arrow([(672, 702), (730, 650), (778, 510)], c=RED, w=8, head=20)

# ---------------------------------------------------------------- 3 the team wiki
b.badge(3, 790, 214)
heading("THE TEAM WIKI", 826, 230, VIOLET, size=32)
b.line([(772, 292), (830, 272), (910, 276), (972, 300), (1034, 276), (1114, 272), (1172, 292), (1174, 492),
        (1114, 476), (1034, 478), (972, 502), (910, 478), (830, 476), (770, 492)], closed=True, smooth=False,
       fill="#ffffff", c=VIOLET, w=4.4)
b.line([(972, 300), (973, 500)], c=VIOLET, w=3.4)
b.text("VPN", 868, 318, 21, anchor="m", w=3.8, c=VIOLET, nib=.5, sp=2.5)
for y, name, color, n in ((348, "Ada", ORANGE, 72), (382, "Ben", BLUE, 84), (416, "Cleo", RED, 58)):
    b.circle(800, y - 6, 6, c=color, fill=color, w=2)
    note(name, 814, y, c=color)
    b.line([(862, y - 5), (862 + n, y - 4)], w=3, c="#c6b6e6", amp=1.2)
note("who said what", 870, 456, anchor="m")
note("all agree?", 1072, 318, anchor="m", size=18, c=VIOLET)
b.bubble(1000, 334, 62, 36, (1016, 386), c=ORANGE)
note("yes", 1031, 358, anchor="m")
b.bubble(1086, 350, 56, 36, (1126, 402), c=BLUE)
note("no!", 1114, 374, anchor="m")
note("disputes are", 1072, 430, anchor="m")
note("listed, not hidden", 1072, 455, anchor="m")
# Dr. Thimble looks after it
b.raw('<g transform="translate(462 392) scale(.58)">')
b.gentleman(880)
b.raw("</g>")
note("one Spine", 766, 660, c=MINT, size=17)
note("tends the", 766, 686, c=MINT, size=17)
note("topic pages", 766, 712, c=MINT, size=17)
note("in git, on", 1098, 660, size=17)
note("Forgejo, GitLab", 1098, 686, size=17)
note("or GitHub", 1098, 712, size=17)

# ---------------------------------------------------------------- 4 thalamus
b.arrow([(1194, 366), (1230, 350), (1276, 350)], c=VIOLET, w=10, head=24)
b.badge(4, 1290, 214)
heading("THALAMUS", 1326, 230, MINT, size=32)
b.line([(1310, 446), (1310, 364), (1330, 318), (1378, 300), (1426, 318), (1446, 364), (1446, 446)], w=4.4, fill="#ffffff")
b.line([(1334, 446), (1334, 370), (1348, 340), (1378, 326), (1408, 340), (1422, 370), (1422, 446)], w=3.4, fill="#bfeadd")
b.line([(1422, 370), (1396, 382), (1396, 452), (1422, 446)], w=3.2, smooth=False, fill="#ffffff")
b.circle(1403, 418, 2.5, w=2.4, fill=INK)
b.circle(1378, 313, 7, w=2.4, fill=MINT)
b.line([(1288, 447), (1380, 449), (1470, 446)], w=4)
for y, (_, _, color) in zip((304, 334, 364), PEOPLE, strict=True):
    b.key(1496, y, 1, color)
note("every agent:", 1480, 410)
note("own key,", 1480, 434)
note("own rights", 1480, 458)

# ---------------------------------------------------------------- 5 agents
b.arrow([(1384, 482), (1392, 510), (1390, 540)], w=10, head=24)
b.badge(5, 1254, 584)
heading("ALL AGENTS KNOW", 1288, 598, BLUE, size=27)
for x, (name, _, color) in zip((1304, 1424, 1544), PEOPLE, strict=True):
    b.robot(x, 760, .92, accent=color)
    note(f"{name}'s", x, 824, anchor="m")
b.bubble(1344, 618, 262, 46, (1330, 696))
note("Ben fixed that in May!", 1475, 648, anchor="m", size=18)

# ---------------------------------------------------------------- back to everyone
b.arrow([(1330, 846), (1120, 876), (800, 884), (480, 876), (300, 840)])
note("nobody solves it twice", 1160, 842, anchor="m", size=18, c=MINT)

# ---------------------------------------------------------------- bottom row
b.line([(50, 914), (420, 910), (840, 915), (1240, 911), (1616, 915)], w=3, c="#c3c9c9", amp=1.6)
# a summary, not the chat
b.box(62, 938, 44, 56, fill="#ffffff", w=3.4)
for y in (952, 964, 976):
    b.line([(70, y), (97, y)], w=2.8, c="#9aa1a9", amp=.5)
b.text("SUMMARIES,", 124, 962, 20, w=3.6, c=VIOLET, nib=.5, sp=2.5)
note("not your whole chats", 124, 990, size=17)
# corrections follow
b.line([(478, 986), (484, 966), (524, 930), (538, 944), (498, 980)], closed=True, smooth=False, fill="#ffd257", w=3.4)
b.line([(478, 986), (488, 983)], w=5)
b.text("FIX IT AT HOME,", 558, 962, 20, w=3.6, c=MINT, nib=.5, sp=2.5)
note("the team copy follows", 558, 990, size=17)
# the author stays on it
b.line([(900, 944), (946, 942), (968, 966), (946, 990), (900, 990)], closed=True, smooth=False, fill="#fbe3c0", w=3.4)
b.circle(914, 966, 4, w=2.6, fill="#ffffff")
b.text("SIGNED,", 988, 962, 20, w=3.6, c=ORANGE, nib=.5, sp=2.5)
note("every page names its author", 988, 990, size=17)
# without a wiki of one's own
b.line([(1322, 952), (1316, 964), (1315, 988), (1362, 988), (1361, 964), (1355, 952)], closed=True, smooth=False,
       fill="#e0d4f5", c=VIOLET, w=3.4)
b.box(1319, 939, 39, 12, c=VIOLET, w=3.2, fill="#cdbdec")
b.text("RATHER A BANK?", 1380, 962, 20, w=3.6, c=VIOLET, nib=.5, sp=2.5)
note("you can share that too", 1380, 990, size=17)

DESC = ("Graphic recording of a shared memory: 1 Ada, Ben and Cleo each keep their own chats, log and wiki at home; 2 each "
        "approves single chats for the team, the others stay home; 3 the summaries meet in one team wiki in git, where topic "
        "pages say who said what and list disputes; 4 Thalamus gives every agent its own key and rights; 5 all their agents "
        "know it, and nobody solves it twice.")
here = Path(__file__).resolve().parent
(here / "how-a-team-remembers.svg").write_text(b.svg("How a team remembers", DESC), encoding="utf-8")
