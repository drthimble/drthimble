"""Draw the graphic recording "How Dr. Thimble remembers": python3 board.py"""

from __future__ import annotations

from pathlib import Path

from figures import Scene
from pen import BLUE, GREY, INK, MINT, ORANGE, RED, VIOLET

b = Scene(1664, 1024)
T = 16  # smallest lettering


heading, note, bubble, robot, key, spark = b.heading, b.note, b.bubble, b.robot, b.key, b.spark

# ---------------------------------------------------------------- washes
b.wash(225, 325, 205, 140, "#8d9aa5", op=.032)
b.wash(560, 355, 165, 160, "#35c9a2")
b.wash(880, 520, 205, 270, "#5fd9b8", op=.04)
b.wash(1365, 350, 290, 178, "#9a6fe0", op=.05)
b.wash(1215, 695, 165, 140, "#35c9a2")
b.wash(1508, 695, 150, 140, "#f7a13c")
b.wash(590, 710, 150, 115, "#35c9a2", op=.045)
b.wash(225, 690, 205, 150, "#57a9ee")

# ---------------------------------------------------------------- title
b.text("HOW DR. THIMBLE REMEMBERS", 52, 96, 62, w=10, nib=.75, sp=3.0, shadow="#23262b38")
b.line([(56, 118), (500, 112), (900, 117), (1312, 111)], w=7, c=MINT, nib=.5)
note("Dr. Thaddeus C. Thimble's Marvellous Remembering Engine", 58, 152, size=19)
# ribbon
b.line([(1368, 56), (1338, 76), (1362, 92), (1340, 118), (1376, 116)], smooth=False, closed=True,
       fill="#cdbdec", w=3)
b.line([(1620, 52), (1648, 70), (1626, 88), (1648, 112), (1612, 114)], smooth=False, closed=True,
       fill="#cdbdec", w=3)
b.line([(1362, 38), (1490, 32), (1622, 36), (1624, 120), (1490, 117), (1364, 124)], closed=True, smooth=False,
       fill="#ffffff", w=3.6)
b.text("ONE LOOP,", 1493, 70, 23, anchor="m", w=4, c=MINT, nib=.5)
b.text("TWO MEMORIES", 1493, 106, 23, anchor="m", w=4, c=VIOLET, nib=.5)

# legend
for u, c, name in ((1338, MINT, "processing"), (1463, VIOLET, "storage"), (1564, INK, "people")):
    b.circle(u, 148, 6, c=c, fill=c, w=2)
    note(name, u + 13, 154, c=c, size=T)

# ---------------------------------------------------------------- 1 you chat
b.badge(1, 74, 222)
heading("YOU CHAT", 110, 238, INK)
# person with laptop
b.line([(92, 432), (96, 388), (122, 372), (150, 388), (156, 432)], fill="#ffffff", w=3.6)
b.circle(122, 342, 27, w=3.6, fill="#ffffff")
b.line([(100, 332), (112, 314), (132, 314), (146, 330)], w=5)
b.circle(114, 342, 2, w=2.6, fill=INK)
b.circle(132, 342, 2, w=2.6, fill=INK)
b.line([(112, 352), (122, 358), (134, 351)], w=2.8)
b.line([(140, 430), (152, 394), (204, 392), (194, 430)], closed=True, smooth=False, fill="#e9edee", w=3.4)
b.line([(84, 433), (150, 432), (214, 434)], w=4)
bubble(170, 262, 118, 42, (160, 322))
note("ChatGPT", 229, 290, anchor="m", size=17)
bubble(304, 282, 96, 42, (290, 342))
note("Claude", 352, 310, anchor="m", size=17)
bubble(216, 334, 76, 40, (200, 384))
b.text(">_", 254, 361, 18, anchor="m", w=3.4, c=MINT)
bubble(308, 352, 92, 40, (286, 404))
note("& co.", 354, 379, anchor="m", size=17)
note("many tools, one memory", 232, 426, size=T)

# ---------------------------------------------------------------- 2 spine
b.badge(2, 462, 222)
heading("SPINE", 498, 238, MINT)
note("collects & enriches", 460, 276, size=18)
# the log: a long scroll
b.line([(488, 306), (648, 302), (652, 420), (650, 470), (492, 474), (486, 400)], closed=True, smooth=False,
       fill="#ffffff", w=3.4)
b.line([(478, 306), (470, 292), (484, 284), (640, 282), (660, 290), (648, 304)], w=3.4, fill="#e6f5f0")
b.line([(490, 474), (480, 488), (494, 496), (646, 494), (664, 484), (652, 470)], w=3.4, fill="#e6f5f0")
b.text("THE LOG", 569, 340, 23, anchor="m", sp=2.5, w=4, c=MINT, nib=.5)
for i, (v, n) in enumerate(((360, 120), (378, 132), (396, 96))):
    b.circle(508, v, 3, w=2, c=MINT, fill=MINT)
    b.line([(520, v), (520 + n * .5, v - 2), (508 + n, v + 1)], w=3, c="#b9c2c4", amp=1.4)
note("only ever grows", 569, 428, anchor="m", size=T)
note("= the truth", 569, 455, anchor="m", size=18, c=RED)
note("rebuild any memory", 569, 528, anchor="m", size=T)
note("from it, any time", 569, 553, anchor="m", size=T)

# ---------------------------------------------------------------- 3 two memories
b.badge(3, 1136, 226)
heading("TWO MEMORIES", 1172, 242, VIOLET)
# bank: a jar full of thoughts
b.line([(1152, 312), (1138, 334), (1134, 420), (1146, 446), (1268, 446), (1282, 420), (1278, 334), (1264, 312)],
       closed=True, fill="#ffffff", c=VIOLET, w=4)
b.box(1156, 290, 104, 22, fill="#cdbdec", c=VIOLET, w=3.6)
b.line([(1138, 388), (1172, 380), (1210, 390), (1246, 381), (1279, 387), (1281, 420), (1268, 444), (1148, 444),
        (1136, 420)], closed=True, c="none", fill="#e0d4f5")
for u, v, r in ((1164, 424, 11), (1192, 412, 8), (1222, 426, 12), (1254, 414, 9)):
    b.circle(u, v, r, c=VIOLET, w=2.4, fill="#ffffff")
b.text("BANK", 1208, 376, 23, anchor="m", sp=2.5, w=4.2, c=VIOLET, nib=.5)
note("the why:", 1208, 476, anchor="m", size=18, c=VIOLET)
note("how you got there", 1208, 501, anchor="m")
# wikis: an open book
b.line([(1340, 320), (1380, 304), (1430, 308), (1468, 326), (1506, 308), (1556, 304), (1596, 320), (1598, 440),
        (1556, 428), (1508, 430), (1468, 448), (1428, 430), (1380, 428), (1338, 440)], closed=True, smooth=False,
       fill="#ffffff", c=VIOLET, w=4)
b.line([(1468, 326), (1469, 446)], c=VIOLET, w=3.4)
b.text("WIKIS", 1404, 360, 23, anchor="m", sp=2.5, w=4.2, c=VIOLET, nib=.5)
for v, n in ((380, 96), (396, 84), (412, 60)):
    b.line([(1358, v), (1358 + n, v + 1)], w=3, c="#c6b6e6", amp=1.2)
# git branch on the right page
b.line([(1496, 412), (1540, 408), (1584, 406)], c=INK, w=3.2)
b.line([(1508, 410), (1522, 376), (1546, 368), (1566, 380), (1574, 404)], c=MINT, w=3.2)
for u, v, c in ((1498, 411, INK), (1540, 368, MINT), (1580, 406, INK)):
    b.circle(u, v, 6, w=2.6, c=c, fill="#ffffff")
note("git", 1532, 346, anchor="m", size=18)
note("the what:", 1468, 476, anchor="m", size=18, c=VIOLET)
note("facts · every edit in git", 1468, 501, anchor="m")

# ---------------------------------------------------------------- 4 thalamus: the gate
b.badge(4, 1092, 590)
heading("THALAMUS", 1126, 606, MINT, size=31)
b.line([(1140, 776), (1140, 694), (1160, 648), (1208, 630), (1256, 648), (1276, 694), (1276, 776)], w=4.4,
       fill="#ffffff")
b.line([(1164, 776), (1164, 700), (1178, 670), (1208, 656), (1238, 670), (1252, 700), (1252, 776)], w=3.4,
       fill="#bfeadd")
b.line([(1252, 700), (1226, 712), (1226, 782), (1252, 776)], w=3.2, smooth=False, fill="#ffffff")
b.circle(1233, 748, 2.5, w=2.4, fill=INK)
b.circle(1208, 643, 7, w=2.4, fill=MINT)
b.line([(1118, 777), (1210, 779), (1300, 776)], w=4)
key(1066, 664)
key(1078, 694, .9, MINT)
note("one token", 1034, 736)
note("per agent", 1034, 760)
note("one gate, clear rights", 1222, 808, anchor="m", size=18)

# ---------------------------------------------------------------- trust
b.text("WHOM TO TRUST?", 1512, 600, 21, anchor="m", w=4.2, nib=.5, shadow="#dfd5c6")
for x, y, w, h, n, c in ((1396, 690, 74, 88, "2", "#fbe3c0"), (1470, 648, 78, 130, "1", "#f8cf94"),
                         (1548, 722, 74, 56, "3", "#fdf0dc")):
    b.box(x, y, w, h, fill=c, w=3.4)
    b.text(n, x + w / 2, y + 38, 20, anchor="m", w=4)
b.line([(1488, 638), (1484, 616), (1498, 627), (1509, 612), (1520, 627), (1534, 616), (1530, 638)], closed=True,
       smooth=False, fill="#ffd257", w=3)
note("chat", 1433, 680, anchor="m", size=17)
note("you", 1509, 720, anchor="m", size=18, c=RED)
note("agent", 1586, 712, anchor="m", size=17)
b.circle(1509, 713, 29, 17, c=RED, w=2.8)
note("you reviewed it? it wins", 1508, 808, anchor="m", size=T)

# ---------------------------------------------------------------- 5 agents
b.badge(5, 484, 618)
heading("AGENTS", 520, 634, MINT)
robot(534, 738, .95)
robot(640, 742, .82, accent=ORANGE)
note("Hermes", 534, 802, anchor="m", size=T)
note("Claude", 640, 802, anchor="m", size=T)

# ---------------------------------------------------------------- 6 colliculus
b.line([(44, 562), (408, 558), (412, 822), (46, 826)], closed=True, smooth=False, c=BLUE, w=3, dash="13 11", nib=0)
b.badge(6, 78, 600)
heading("COLLICULUS", 112, 614, BLUE, size=31)
# magnifier over question marks
for u, v, s, t in ((84, 684, 20, -12), (158, 672, 17, 12), (72, 736, 17, 10)):
    b.text("?", u, v, s, c="#7fb2dd", w=3.4, rot=t)
b.line([(144, 738), (172, 776)], w=10)
b.circle(122, 708, 34, w=4.6, fill="#ffffff")
b.text("?", 114, 726, 34, c=BLUE, w=6.4, nib=.5)
note("sees first,", 196, 662, size=20)
note("asks later", 196, 692, size=20)
note("finds what you", 196, 728)
note("left open", 196, 752)
note("web?", 70, 804, size=18)
note("only after your OK", 134, 804, c=RED, size=18)

# ---------------------------------------------------------------- the loop
b.arrow([(362, 226), (394, 212), (430, 218)], w=9, head=20)
b.arrow([(668, 232), (760, 196), (880, 184), (1000, 192), (1096, 222)])
for u, v in ((742, 184), (1010, 174)):
    spark(u, v)
note("+ title  + tags  + summary", 880, 168, anchor="m", size=17, c=MINT)
b.arrow([(1334, 498), (1322, 530), (1294, 560)], c=VIOLET, w=10, head=24)
b.arrow([(1086, 806), (1000, 834), (860, 838), (760, 822), (694, 790)])
note("answers carry source & trust", 906, 866, anchor="m", size=17, c=MINT)
b.arrow([(478, 706), (452, 716), (428, 714)], w=9, head=20, c=BLUE)
b.arrow([(216, 552), (196, 520), (198, 488), (210, 454)], c=BLUE)
note("your agent asks you:", 232, 506, c=BLUE, size=17)
note("a new chat!", 232, 532, c=BLUE, size=17)

# ---------------------------------------------------------------- Dr. Thimble
X = 880
b.gentleman(X)
# the names are the anatomy
b.line([(X - 26, 270), (X - 90, 268), (X - 124, 282)], w=2.6, c=MINT)
note("the gate", X - 196, 306, c=MINT, size=17)
b.line([(X + 50, 394), (X + 92, 372), (X + 112, 362)], w=2.6, c=BLUE)
note("the lookout", X + 112, 356, c=BLUE, size=17)
b.line([(X - 30, 560), (X - 76, 512), (X - 106, 476)], w=2.6, c=MINT)
note("the", X - 194, 446, c=MINT, size=17)
note("backbone", X - 200, 471, c=MINT, size=17)

# ---------------------------------------------------------------- bottom row
b.line([(50, 886), (420, 882), (840, 887), (1240, 883), (1616, 887)], w=3, c="#c3c9c9", amp=1.6)
# home
b.line([(64, 950), (64, 1000), (132, 1000), (132, 950)], smooth=False, fill="#ffffff", w=3.6)
b.line([(50, 956), (98, 912), (146, 956)], smooth=False, closed=True, fill="#bfeadd", w=3.6)
b.box(88, 972, 20, 28, fill=MINT, w=3)
b.text("STAYS AT HOME", 164, 946, 23, w=4, nib=.5, c=MINT)
note("your computer, your data", 164, 978)
# installer
b.box(528, 938, 62, 54, fill="#ffffff", w=3.6)
b.line([(528, 956), (590, 956)], w=3)
b.line([(559, 914), (559, 946)], w=5, c=MINT)
b.line([(548, 936), (559, 948), (570, 936)], w=5, c=MINT, smooth=False)
note("one zip", 608, 972, size=18)
b.arrow([(700, 966), (718, 964), (736, 966)], w=4, head=12)
key(758, 962)
note("your keys", 808, 972, size=18)
b.arrow([(922, 966), (940, 964), (958, 966)], w=4, head=12)
b.arrow([(1010, 948), (994, 948), (982, 964), (992, 982), (1012, 984), (1024, 970), (1020, 954)], w=5, head=14)
note("it just runs", 1042, 972, size=18)
# family, after the day icons of the four programs
note("meet the family", 1424, 912, anchor="m", size=T)


def icon(x, name):
    b.text(name, x, 1006, T, anchor="m")


x = 1252  # Spine: a stack of discs
for i, w in enumerate((22, 26, 30, 34)):
    v = 928 + i * 15
    b.line([(x - w / 2, v), (x + w / 2, v), (x + w / 2, v + 9), (x - w / 2, v + 9)], closed=True, smooth=False, w=2.8,
           fill=MINT if i == 2 else "#ffffff", amp=.3)
icon(x, "Spine")
x = 1356  # Thalamus: arch, stem, dot
b.line([(x - 26, 962), (x - 24, 940), (x, 926), (x + 24, 940), (x + 26, 962)], w=3.6)
b.line([(x, 966), (x, 984)], w=3.6)
b.circle(x, 950, 6, w=2, c=MINT, fill=MINT)
icon(x, "Thalamus")
x = 1476  # Colliculus: magnifier and dots
b.circle(x + 6, 944, 18, w=3.6, fill="#ffffff")
b.line([(x - 5, 960), (x - 12, 978)], w=4)
b.circle(x + 12, 938, 5, 7, w=2, fill=GREY, c=GREY)
for u in (-30, -22):
    for v in (972, 980):
        b.circle(x + u, v, 2.4, w=1.6, c=MINT, fill=MINT)
icon(x, "Colliculus")
x = 1584  # Dr. Thimble: thimble with brim and monocle
b.line([(x - 24, 984), (x - 13, 924), (x + 13, 924), (x + 24, 984)], closed=True, smooth=False, fill="#ffffff", w=3.4)
b.line([(x - 26, 946), (x + 26, 946)], w=3.4)
b.circle(x + 7, 961, 6, w=3, c=MINT)
b.line([(x - 22, 977), (x + 22, 977)], w=2.6)
icon(x, "Dr.Thimble")

DESC = ("Graphic recording of one loop: 1 you chat in any tool; 2 Spine collects and enriches the chats in a log that only "
        "grows; 3 two memories, a bank for the why and wikis for the what, every wiki edit in git; 4 Thalamus is the gate, "
        "one token per agent, and says whom to trust: you, then chats, then agents; 5 agents answer with source and trust; "
        "6 Colliculus finds open questions, your agent asks you, and a new chat begins.")
here = Path(__file__).resolve().parent
(here / "how-dr-thimble-remembers.svg").write_text(b.svg("How Dr. Thimble remembers", DESC), encoding="utf-8")
