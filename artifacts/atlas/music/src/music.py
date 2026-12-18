"""Original scene scores for Road to Riches. See folio.py for notation."""

from folio import Score

# Floating 6/8. Offbeat guitar lets the broken harp fall across the oar beat.
current = [("harp", "1343.2 13.532", 0, 47), ("bass", "0--...", 0, 37)]
wharf = [("lute", ".3.24. .3.2.3", 0, 44), ("bass", "0--.3.", 0, 45), ("pizz", "...2..", 12, 29)]
water = current + [("lute", ".2..3.", 0, 37), ("pizz", "...1..", 12, 40)]
Score(
    "river-town",
    "A Letter by Ferry",
    "6/8",
    96,
    1,
    0,
    0.38,
    174,
    """
G D--G--|C/E E---D-|Am C-DE--|D A--.DE
G G--BAG|D/F# A--FD-|Em E-GAB-|C G---DE
G/B G--ABd|Am c--A-G|D4 A-GB-A|D F---..
G d--BAG|Bm D-FAB-|C c--Bcd|G/B B--.AG
Am A-GE-D|C G-ABc-|D BA-GF-|G G---..
Em B--e-d|C c--B-G|G/B D-GAB-|Am A--.GA
C c-BGA-|Em/B B--G-E|Am E-DCA-|D A---..
Bm F-AB-d|Em e--d-B|C c--G-A|D B-AF-D
Em E--GB-|C G--E-D|Am A-GE-C|D D---EF
G G--dBG|D/F# A--F-D|C/E E-GAc-|G/D d--.BA
C c--BAG|G/B B--G-D|Am A-Bc-E|D F---DE
""",
    [
        ("clarinet", 0, 48),
        ("flute", 0, 64),
        ("flute", 0, 66),
        ("strings", 0, 56),
        ("clarinet", 0, 62),
        ("flute", 0, 59),
        ("clarinet", 0, 62),
        ("flute", 0, 66),
        ("strings", 0, 57),
        ("flute", 0, 62),
        ("clarinet", 0, 59),
    ],
    [current, current, water, wharf, wharf, water, current, water, current, water, wharf],
    [
        (6, "clarinet", -12, 40, "B--G-- E---.. D---.. E--.EF D---E- D--..."),
        (12, "flute", 0, 39, "G---A- B---.. ..EGc- D---.."),
        (20, "cello", -12, 43, "E---B- G--E-- G---.. E---GA"),
        (28, "clarinet", -12, 45, "B--G-- D--A-- G--E-- B---.."),
        (32, "flute", 0, 43, "E-GAB- D---.. C--.c- A--..."),
    ],
    (18, 24, 28, 30, 22, 34, 24, 31, 22, 32, 25),
    [(2, 3, "shaker", ".x..x.", 67, 28), (5, 7, "tabor", "X..x..", 49, 24)],
)

# A processional in F. The court dance passes from horn to the lower
# strings, then resolves to the flutes over a dominant pedal.
court = [("flue", "0-----", 0, 42), ("harp", "1.34..", 0, 40)]
pavane = [("bass", "0--.3.", 0, 47), ("pizz", "..2.3.", 12, 42), ("lute", "..3.4.", 0, 42)]
gallery = [("flue", "3-----", 12, 21), ("harp", "1342.. 13.42.", 0, 42), ("cello", "0--1--", 0, 40)]
Score(
    "great-hall",
    "The Willow Crown",
    "3/4",
    79,
    -1,
    0,
    0.46,
    392,
    """
F C---A-|Bb G-FD--|Gm B--AG-|C E---..
F A---GF|C/E G--CDE|Dm F--AGF|Bb D---..
F/A C-EFG-|Gm B---AG|C4 G--FED|C E---..
F c---BA|Dm A--FG-|Bb B--dcB|F/C A---..
Gm D-FGB-|Dm A--GF-|Gm G-FDE-|C E---..
Dm D--EF-|Am C--EG-|Bb F---ED|A7 E--=B#c-
Dm D--AF-|Gm D--GB-|Bb F-GAB-|C c---..
Bb d--cBA|F/A c--A-F|Gm G-AB--|Dm/F A---..
Bb B--AG-|Gm D---E-|C4 G--FDE|C C---..
F A---GF|C/E G--E-C|Dm F-GAB-|F/A c---..
Bb d--cBA|Gm B--AG-|C G---EC|C4 F--GE-
""",
    [
        ("horn", 0, 44),
        ("clarinet", 0, 61),
        ("strings", 0, 58),
        ("flute", 0, 60),
        ("clarinet", 0, 62),
        ("cello", 0, 56),
        ("clarinet", 0, 62),
        ("strings", 0, 58),
        ("flute", 0, 59),
        ("clarinet", 0, 63),
        ("strings", 0, 57),
    ],
    [court, pavane, pavane, gallery, court, gallery, gallery, pavane, court, pavane, gallery],
    [
        (6, "horn", -12, 36, "A---.. F---.. A-GEF- G---.."),
        (12, "cello", -12, 44, "F---G- A---.. F---D- C---.."),
        (20, "flute", 0, 44, "A---.. E---.. D---.. ..A-G-"),
        (28, "horn", -12, 42, "F---.. A--GF- D---E- F---.."),
        (33, "clarinet", -12, 41, "D--F-- E---.. C---.."),
    ],
    (27, 25, 28, 32, 25, 19, 28, 35, 26, 31, 25),
    [(1, 2, "tabor", "x.....", 42, 25), (7, 7, "tamb", "....x.", 60, 21)],
)

# The little waltz on the funicular starts on a third, moves to the
# relative minor in the sheltered valley and opens above the fir line.
skis = [("bass", "0--...", 0, 47), ("pizz", "..3.2.", 12, 40), ("harp", "..2.3.", 0, 40)]
frost = [("celesta", "1.34.. 1.3.2.", 12, 42), ("cello", "0-----", 0, 32)]
slope = skis + [("bell", "....3. ......", 24, 28)]
Score(
    "ski-resort",
    "Snow on the Funicular",
    "3/4",
    91,
    2,
    0,
    0.37,
    543,
    """
D F-A-d-|G B--AG-|Em E--GB-|A A---..
D F-A-d-|A/C# c---A-|Bm B-F-DF|G G---..
D/A A--d-c|Em/B B--AG-|A4 E--FGE|A A---..
D A-F-d-|F#m c---A-|G d--BAG|D/F# F---..
Em G-B-e-|G d--BAG|A A-G-FE|D D---..
Bm B--d-c|F#m A--cA-|G B-G-FE|D F---..
Em E--G-B|Bm F--D-F|G B--AG-|A E---..
D d---FA|G d--BG-|Bm F--ABd|A c---..
G B-G-FG|D/F# A-F-DF|Em G-F-EF|A E---..
D F-A-d-|G e-d-BG|A c--A-c|Bm d---..
G B--GFG|D/F# A---F-|Em E--G-B|A c--.AE
""",
    [
        ("celesta", 0, 52),
        ("clarinet", 0, 66),
        ("clarinet", 0, 62),
        ("flute", 0, 63),
        ("flute", 0, 63),
        ("strings", 0, 56),
        ("clarinet", 0, 59),
        ("strings", 0, 58),
        ("flute", 0, 62),
        ("clarinet", 0, 62),
        ("flute", 0, 57),
    ],
    [frost, skis, slope, slope, skis, frost, frost, slope, skis, slope, skis],
    [
        (4, "horn", -12, 37, "D---F- E---.. D--EF- D---.."),
        (12, "clarinet", -12, 42, "F--A-- E---.. D---E- D---.."),
        (21, "celesta", 0, 41, "..E-A- D-B-G- ..D-F-"),
        (28, "flute", 0, 43, "F--DE- G---.. D-F-B- E---.."),
        (32, "horn", -12, 40, "D---.. A--F-- G---.. E---.."),
    ],
    (16, 20, 22, 25, 28, 24, 22, 30, 23, 29, 20),
    [(1, 4, "shaker", "..x.x.", 75, 22), (7, 8, "tamb", "..x...", 66, 20)],
)


# Lanterns. Five-note D minor writing, with the wood bars in the middle
# distance. Leave the space after each low pluck clear before the flute.
pool = [("zither", "0--.3-.. 1-.3.4..", 0, 50), ("glass", "1-------", 12, 23)]
petals = [("harp", "0--3.4.. 1--2.3..", 0, 42), ("wood", "...3..2. .2....3.", 12, 32)]
cedar = [
    ("cello", "0-------", 0, 35),
    ("zither", "...3..4. .2.1.3..", 0, 49),
    ("bell", "4....... ........", 12, 26),
]
Score(
    "shrine",
    "Lanterns on Still Water",
    "4/4",
    74,
    -1,
    1,
    0.53,
    76,
    """
D5 D-----..|C/D G--A----|F/D C--D--F-|D5 A----...
Dm .D-FG-A-|C G--D----|Dm/F F-G-A-c-|D5 A----...
F .F-Ac-d-|C/G c--G--A-|Gm F-G-D--C|D5 D----...
Bb .A-cd-c-|C G--A--G-|D5 D---FG-A|F c----...
Gm .G-A-d--|Am c--A-GF-|C/D G---C---|Dm D-----..
D5 d--A-GF-|C G---D--C|Bb F--D-FG-|Am A---..G-
Gm G-A-d--c|Dm/F A-G-F--D|C C--G-A--|D5 D----...
Dm A--.D-F-|F/C G-A-c--A|Gm G--F-G--|D5 D----...
Bb F--GA-c-|C G--A--G-|Am C-D-CA--|D5 D-----..
""",
    [
        ("glass", 0, 46),
        ("flute", 0, 60),
        ("flute", 0, 59),
        ("zither", 0, 64),
        ("clarinet", 0, 59),
        ("flute", 0, 62),
        ("clarinet", 0, 56),
        ("strings", 0, 52),
        ("flute", 0, 56),
    ],
    [pool, pool, petals, cedar, cedar, petals, pool, cedar, petals],
    [
        (6, "bell", 0, 31, "....A--- D-----.."),
        (10, "zither", 0, 42, "...G-A-- ...AF-D-"),
        (14, "flute", 0, 45, "A------- ....A-F- G----..."),
        (23, "zither", 0, 48, "...CA--- ...D--G- ..A---.."),
        (29, "glass", 0, 41, "F---A--- D---G--- A-----.."),
    ],
    (12, 15, 22, 26, 16, 24, 19, 28, 18),
    [(1, 2, "tabor", "x....... ........", 40, 25), (5, 7, "tabor", "X.....x. ........", 41, 28)],
)

# A five-eighth clock that sways three then two. Alternating rosewood
# and strings let the escapement change hands in the central section.
pinion = [("wood", "1.3.2 1.34.", 12, 39), ("bass", "0--..", 0, 42)]
wheel = [("harp", "1.34. 1.2.3", 0, 47), ("pizz", "...2.", 12, 45)]
spring = [("cello", "0--1-", 0, 40), ("celesta", "..34. .2..3", 12, 37), ("lute", "1..2.", 0, 39)]
Score(
    "clockwork",
    "The Thirteenth Chime",
    "5/8",
    78,
    0,
    1,
    0.34,
    50,
    """
Am A--E-|F F--C-|Dm D-EF-|E #G--..
Am E-AB-|C c--G-|F A-GF-|E E--..
Dm F-GA-|Am/E E--CD|Bdim F-ED-|E E--..
Am C-EA-|Em G--ED|F C-DFA|G G--..
C E-Gc-|F c-BA-|Dm D--F-|E E--..
C G--EG|Dm/F F--DE|Em G-AG-|C/E E--..
F A--cd|G/B B-A-G|Dm F-GA-|E B--A-
Am A-cB-|G G--DE|F F-E-D|C E--..
Dm A-G-F|Am E--C-|E E-F-#G|E B--..
Am E-AB-|G/B d-cB-|C c--EG|F A--..
Dm F-GA-|C/E G--ED|Bdim F-ED-|E E--..
""",
    [
        ("wood", 0, 58),
        ("clarinet", 0, 61),
        ("clarinet", 0, 58),
        ("flute", 0, 58),
        ("pizz", 0, 63),
        ("clarinet", 0, 63),
        ("flute", 0, 58),
        ("strings", 0, 50),
        ("celesta", 0, 52),
        ("clarinet", 0, 61),
        ("flute", 0, 55),
    ],
    [pinion, pinion, wheel, spring, pinion, wheel, spring, pinion, wheel, spring, pinion],
    [
        (5, "celesta", 0, 34, "..G.. .C.F. ....E"),
        (12, "clarinet", -12, 40, "A--E- E---- A---- D--.."),
        (16, "clarinet", 0, 48, "..E-G A--F- D--.. E--.."),
        (26, "horn", -12, 42, "D---- E--.. E---. D---- C--.."),
        (37, "strings", 0, 27, "G--.. E--.. C-D-E"),
    ],
    (12, 23, 19, 21, 15, 21, 27, 28, 15, 24, 20),
    [
        (1, 4, "rim", "x..x.", 72, 21),
        (5, 8, "shaker", "..x.x", 68, 23),
        (9, 10, "rim", "x..x.", 72, 22),
    ],
)

# A long Dorian ground beneath the wind. The thunder is a quiet antiphon
# between two tuned skins; deliberately no percussion crashes.
cloud = [("cello", "0-------", 0, 43), ("glass", "3-------", 12, 29)]
grass = [("harp", "13.42.3. 13.43.2.", 0, 42), ("bass", "0---....", 0, 44)]
rain = [
    ("cello", "0--3--1-", 0, 37),
    ("vibes", "...2..3. .2.3..1.", 12, 36),
    ("harp", "1.3.4...", 0, 36),
]
Score(
    "storm-plains",
    "Weather Glass",
    "4/4",
    77,
    1,
    1,
    0.48,
    78,
    """
E5 E-----B-|D/E A-----F-|A/E E---F-G-|E5 B----...
Em E--FG--B|D A-----F-|A A--GF-E-|Em B----...
C G--AB--G|Bm F--DE-F-|A E--A-G--|D F----...
Em/B B--de--d|D A--BA-F-|A A--#cB-A-|Em G----...
C E--G-c--|D/F# D--F--A-|Bm B-A-F-D-|Em E----...
G B---A-G-|D/F# A--d-cBA|E5 E--GB--d|A #c----...
C c--BAG--|D F---D-F-|A E-FGA--B|B4 F----...
Em B--GE--F|D A---F-D-|A E--A--B-|Em G----...
G B--d--e-|Bm d--AF-D-|A A---G-F-|B4 E---F-..
""",
    [
        ("horn", -12, 40),
        ("cello", 0, 54),
        ("clarinet", 0, 60),
        ("flute", 0, 62),
        ("strings", 0, 53),
        ("clarinet", 0, 60),
        ("flute", 0, 60),
        ("horn", -12, 49),
        ("strings", 0, 52),
    ],
    [cloud, grass, grass, rain, cloud, grass, rain, rain, cloud],
    [
        (4, "vibes", 0, 36, "B--....G D--..... A--..... .....EFG"),
        (13, "clarinet", -12, 40, "D---F--- E----... E--.B-A-"),
        (16, "horn", -12, 38, "G----... A----... F---B--- G---...A"),
        (24, "horn", -12, 42, "E------. F------. E---A--- B----..."),
        (28, "flute", 0, 37, "...B-G-- ..A---.. .....EA- B---...."),
    ],
    (20, 23, 29, 28, 32, 26, 35, 32, 23),
    [
        (1, 2, "tabor", "X.....x. x.......", 40, 37),
        (3, 4, "tabor", "...x..x. X.......", 50, 28),
        (6, 7, "tabor", "X..x..x. X.....x.", 40, 32),
        (6, 7, "tabor", "....x... ...X....", 47, 25),
    ],
)


# A passacaglia in 3/2. Low strings descend in contrary motion against
# a cold bell line. At the vent, the minor third rises into the major.
rime = [("cello", "0-----------", 0, 44), ("celesta", "1---.2.3.... ...31...4...", 12, 34)]
smoke = [("bass", "0---1---3---", 0, 41), ("harp", ".3.4.3...2.. 1.3...4..3..", 0, 41)]
vent = [
    ("cello", "0------1----", 0, 40),
    ("glass", "..3---------", 12, 23),
    ("bell", "4.......2... ........4...", 12, 32),
]
Score(
    "frostfire",
    "Embers Under Glass",
    "3/2",
    106,
    -2,
    1,
    0.49,
    661,
    """
Gm G-------D---|F/A A---G---F---|Eb G-----D-E---|D5 D-------....
Gm G-----A-B---|F c---A---F---|Eb G-----F-E---|D5 D-----D-F-G-
Gm/Bb B-----A-G---|Cm c---G---E---|D D-----#F-A---|D5 D-------....
Gm B---d---c-B-|F/A A-----F-G-A-|Eb B---G---F-E-|D/F# A-------....
Gm d---B-A-G---|Cm/Eb G-----E-F-G-|D7 A---G---#F-E-|Gm G-------....
G G-------=B--A|C c-----d-=B---|F/A c---A---G-F-|D D-------....
G =B---d---=e---|C G-----=E-F-G-|Eb B---G---F-E-|D5 A-------....
Gm B---A-G-D---|F c---A-F-C---|Eb G---F-E-B---|D5 A-----D-F-G-
Gm/Bb B-----c-d---|Cm c---G---E---|D4 D---A---G---|D #F-------A---
""",
    [
        ("vibes", 0, 42),
        ("horn", -12, 51),
        ("clarinet", 0, 57),
        ("strings", 0, 57),
        ("flute", 0, 57),
        ("clarinet", 0, 63),
        ("strings", 0, 58),
        ("cello", 0, 56),
        ("flute", 0, 58),
    ],
    [rime, vent, smoke, smoke, rime, vent, smoke, vent, rime],
    [
        (5, "vibes", 0, 43, "....F---A--- ....E---G--- ....A---D---"),
        (10, "celesta", 0, 45, "....D---#F-A- D----...A---"),
        (12, "clarinet", -12, 42, "D-------G--- F-------C--- E-------G--- D-------...."),
        (20, "harp", 0, 41, "....G---D-=B- ....=E---C-G- ..F---C-A--- D-------...."),
        (24, "flute", 0, 38, "....G---D--- =E---G---.... ....G---B--- D-------...."),
        (32, "horn", -12, 40, "G-------D--- E-------G--- D-------A--- D-----..A---"),
    ],
    (16, 27, 22, 31, 22, 26, 35, 24, 19),
    [(3, 4, "tabor", "X........x.. ........x...", 38, 31), (6, 6, "tabor", "x...x...x...", 45, 26)],
)

# Three groups of three make a broad lifting pulse. The horn and clarinet
# signal one another over a low F pedal before the full string line rises.
sail = [("harp", "134.23.43 13.4.35.2", 0, 46), ("bass", "0-----...", 0, 42)]
keel = [
    ("lute", "13.43..2. 13.2.43..", 0, 42),
    ("pizz", "...2..3..", 12, 38),
    ("cello", "0--------", 0, 38),
]
wind = [
    ("glass", "1--------", 12, 22),
    ("harp", "0-...3.4.", 0, 48),
    ("bell", "......3.. .........", 24, 25),
]
Score(
    "sky-harbor",
    "Wind Pennons",
    "9/8",
    105,
    0,
    0,
    0.42,
    219,
    """
F F--C--A--|G/F B--A-G---|C/E E--G--c--|C G----.CDE
F A--GFA-c-|C/E G----.CDE|Dm F--EFD-A-|G G----.G-A
F A--c-B-AG|Em B--A-GE--|Dm A--GF-D-E|C G-----...
F c--d-c-AG|G/B B--d--G--|Am c--B-AE-F|Em G----.EFG
F A--B-c-AG|Dm F--A--D--|G B--A-GF-D|C E-----...
Am A--Bcd-e-|G d--B--G--|Dm F--GAF-D-|Am/E E----.E-F
F c--B--A--|C/E G--c--E--|D A--A-#F-D-|G G-----...
F A--GFA-c-|C/E G--d-c-G-|Dm A--cAd-e-|G d----.G-A
F c--B-A-F-|G/F B--A-GD--|Dm/F A--GF-D-E|C G----.CDE
""",
    [
        ("horn", -12, 52),
        ("flute", 0, 66),
        ("flute", 0, 59),
        ("strings", 0, 57),
        ("clarinet", 0, 64),
        ("flute", 0, 61),
        ("clarinet", 0, 64),
        ("strings", 0, 60),
        ("flute", 0, 58),
    ],
    [wind, sail, sail, keel, keel, wind, sail, keel, sail],
    [
        (1, "clarinet", 0, 40, "...D--G-- C-----G-- E-----..."),
        (5, "horn", -12, 44, "E--G--C-- D-----... D-----..."),
        (12, "clarinet", -12, 47, "A-----F-- D-----G-- E--C--A-- E-----..."),
        (19, "celesta", 0, 42, "...EG-c-- A-----... ..G..B.d-"),
        (24, "horn", -12, 46, "F-----C-- E--G--C-- D-----A-- G-----..."),
        (31, "flute", 0, 38, "B--A--G-- F-----... G-----..."),
    ],
    (22, 22, 27, 32, 24, 21, 30, 36, 24),
    [
        (1, 2, "shaker", "..x..x..x", 63, 24),
        (3, 4, "tabor", "X.....x..", 45, 30),
        (6, 7, "tamb", "......x..", 72, 23),
        (7, 8, "tabor", "X.....x.. x..x.....", 45, 29),
    ],
)

# Submerged arches. The upper bells catch only the crests of the phrase.
sea = [("vibes", "1-.3.. ..2.3-", 12, 38), ("harp", "0--..3", 0, 47)]
bubble = [("wood", ".23.34 .2..32", 12, 34), ("cello", "0-----", 0, 40)]
tide = [
    ("glass", "1-----", 12, 24),
    ("harp", "1.3.4. 1.2.3.", 0, 46),
    ("bell", "....3. ......", 24, 27),
]
Score(
    "coral",
    "Pearl Divers",
    "6/8",
    82,
    -2,
    0,
    0.55,
    306,
    """
Bb D--F--|Eb G--FE-|Cm E--G--|F C--...
Bb D---EF|Cm/Eb G-F-E-|Dm A-G-F-|Eb B--...
Gm G---AB|Eb c--B-G|Cm E--DC-|F F---..
Bb B--c-d|Dm c--A-F|Eb G--B-c|Bb/D d---..
Cm c-E-G-|Gm/Bb B--G-F|F/A A--G-C|F F---..
Gm D-G-B-|Dm A-F-D-|Eb E---GF|Cm G---..
Eb B--d-c|Gm/D B-A-G-|Cm E-G-c-|F A---..
Bb D--EF-|Cm G-F-E-|F A--c-A|Gm B---..
Eb B-G-E-|Bb/D D-F-B-|Cm G--E-D|F C---..
""",
    [
        ("glass", 0, 52),
        ("vibes", 12, 51),
        ("clarinet", 0, 59),
        ("flute", 0, 56),
        ("clarinet", 0, 60),
        ("strings", 0, 51),
        ("flute", 0, 58),
        ("vibes", 12, 48),
        ("clarinet", 0, 55),
    ],
    [sea, tide, bubble, sea, tide, bubble, tide, sea, bubble],
    [
        (5, "flute", 0, 43, "E---.. D--F-- G---.."),
        (12, "glass", -12, 36, "F---D- F---D- B---G- F---.."),
        (19, "celesta", 0, 36, "..FAC- ...B-D ..A-F-"),
        (24, "clarinet", -12, 40, "E---G- D---B- G----- F---.."),
        (28, "strings", 0, 33, "F---D- E--G-- C----- G---.."),
    ],
    (14, 20, 23, 19, 24, 28, 24, 20, 18),
    [],
)


# A waltz of small lamps opening one by one. The celesta is answered off
# the beat while bowed glass quietly mirrors the step of the bass line.
glow = [("harp", "0-.3.2 0-..23", 0, 42), ("glass", "..3--- ...2--", 12, 25)]
fern = [("wood", "0..1.. 0..2.3", 12, 34), ("vibes", "..3.4. ..3...", 12, 29)]
canopy = [
    ("cello", "0-----", 0, 37),
    ("harp", ".23.43 .3.423", 0, 44),
    ("bell", "..3... ......", 24, 23),
]
Score(
    "moon-garden",
    "Lantern Spores",
    "3/4",
    81,
    -5,
    0,
    0.48,
    881,
    """
Db D---.F|Gb G---.B|Db/Ab A---.F|Ab E---..
Db .F-A-B|Gb .G-B-d|Fm c---A-|Bbm F---..
Ebm .G-F-E|Ab C--E-G|Db F---D-|Ab E---..
Gb .B-d-c|Fm A--c-A|Ebm .G-B-A|Db/F F---..
Gb G--B-d|Bbm/F c--B-F|Ebm/Gb G-F-E-|Ab7 C---..
Bbm F--DB-|Fm c---A-|Gb B--AG-|Db/F F---..
Bbm D--FB-|Ab c-A-E-|Gb G---F-|Ab E---..
Db .F-A-B|Gb .G-B-d|Ebm/Gb e--d-B|Ab c---..
Gb .B-A-G|Db/F F--A-D|Ebm E--GF-|Ab7 E---..
""",
    [
        ("vibes", 0, 43),
        ("celesta", 12, 50),
        ("flute", 0, 54),
        ("clarinet", 0, 57),
        ("celesta", 12, 50),
        ("strings", 0, 53),
        ("glass", 0, 64),
        ("flute", 0, 57),
        ("celesta", 12, 49),
    ],
    [glow, glow, fern, canopy, fern, canopy, glow, canopy, glow],
    [
        (4, "clarinet", -12, 40, "A----- B----- A---F- D---.."),
        (9, "celesta", 0, 40, "...A-E .D--F- .A--.."),
        (16, "flute", 0, 39, "D---.. .F-A-F E---.. ...E-G"),
        (22, "vibes", 0, 37, "...D-B .A--F- .F--.."),
        (29, "glass", -12, 42, "B----- G---E- E---.."),
    ],
    (15, 18, 21, 23, 20, 28, 15, 25, 16),
    [],
)

# A slow caravan measured in 3+3+2. Raising G on the dominant announces
# the cloth stalls. The melody passes between a pair of plucked courses
# and the low reed. The middle phrases open into the relative major.
camel = [("lute", "1.23.24. 1.13.23.", 0, 51), ("cello", "0-----..", 0, 36)]
bowl = [
    ("bass", "0--...3.", 0, 48),
    ("zither", "...3..2. ..23..4.", 0, 42),
    ("wood", "1.....3.", 12, 34),
]
spice = [("harp", "1.23..43 1..3.42.", 0, 45), ("strings", "0-------", 0, 36)]
Score(
    "sun-dunes",
    "Silks at High Noon",
    "4/4",
    87,
    0,
    1,
    0.39,
    872,
    """
Am A--E--A-|Dm F--E--D-|F C--D--F-|E E----F#G-
Am A--Bcd-c|G/B B--A--G-|F/A A-GF--ED|E E---..F#G
Am A--EA-Bc|Dm d--c--BA|E7/B B-A#G--F-|Am A-----..
C c--GE-Gc|G/B B--DG-AB|Am c--BA-GE|Em G-----..
F A--FG-AB|C/E c--GE-G-|Dm F--AG-FD|E E---..F#G
Am A--Bcd-e|Dm d--A--FG|F A--GF-ED|E E-----..
Dm F--E--D-|Am/E E--C--E-|F F-GA--GF|E7 E---..F#G
Am A--Bcd-c|G B--A--G-|F/A A-GF--ED|E E--F--#G-
Dm A--FG-AB|Am/E c--BA-GE|F F--D--F-|E7 E---..F#G
""",
    [
        ("zither", 0, 61),
        ("clarinet", 0, 62),
        ("lute", 0, 65),
        ("flute", 0, 59),
        ("clarinet", 0, 61),
        ("strings", 0, 56),
        ("zither", 0, 67),
        ("clarinet", 0, 62),
        ("flute", 0, 61),
    ],
    [camel, camel, bowl, spice, camel, bowl, spice, bowl, camel],
    [
        (4, "flute", 0, 36, "E-----.. ...D--G- F-----.. ...B--E-"),
        (10, "cello", -12, 44, "E--B--#G- E-----.."),
        (12, "zither", 0, 40, "...E--G- ...D--B- ...E--A- B---...."),
        (20, "clarinet", -12, 43, "E-----C- F-----D- C---..A- #G---...."),
        (24, "glass", 0, 33, "A-----.. A-----.. C---..A- B-----.."),
        (28, "lute", 0, 41, "...A--E- ...D--G- C-----F- ...E--B-"),
    ],
    (19, 20, 24, 27, 21, 31, 22, 25, 18),
    [
        (1, 3, "tabor", "X..x..x. X.....x.", 43, 31),
        (1, 2, "shaker", "..x..x..", 63, 22),
        (3, 4, "tamb", "......x. ...x....", 72, 23),
        (5, 7, "tabor", "X..x..x. X..X..x.", 45, 34),
        (6, 8, "rim", "......x. ........", 72, 26),
    ],
)

# An ascending fourth circles the observatory. The melody is echoed on
# glass and bells. A major moves into B over an A pedestal in the coda.
orbit = [("harp", "1.34.5 1.23.4", 0, 47), ("glass", "3-----", 12, 22)]
halo = [("cello", "0-----", 0, 40), ("celesta", ".3.54. .2.43.", 12, 31)]
transit = [
    ("pizz", "0..3..", 0, 43),
    ("harp", ".23.45 .3.432", 0, 46),
    ("steel", "...4.. ......", 24, 32),
]
Score(
    "starfall",
    "The Long Parallax",
    "6/8",
    78,
    4,
    0,
    0.51,
    991,
    """
A A--E--|B/A B--F--|E/G# G--B--|B F----.
E E--A-G|A/C# A--B-c|F#m A--F--|B B----.
E/G# G--c-B|C#m c--d-e|A c--A--|B B----.
A c--B-A|E/G# B--E-G|F#m A-GF--|E E----.
C#m G--F-E|A E--F-A|B4 B-AE--|B F----.
C#m E--B-G|G#m B--G-F|A E--A-c|E/B B----.
F#m c--d-e|E/G# d--B-G|A A-Bc--|B B----.
A A--B-c|B/A d--c-B|G#m B--c-d|C#m e----.
A c--A-E|E/G# G--B-E|F#m F-GA--|B B----.
E E--A-G|A/C# A--B-c|F#m A--F--|B B----.
A c--A-B|B/A d--c-B|A A--E-F|B7 F----.
""",
    [
        ("glass", 0, 59),
        ("flute", 0, 58),
        ("clarinet", 0, 62),
        ("strings", 0, 56),
        ("celesta", 0, 56),
        ("horn", -12, 50),
        ("flute", 0, 56),
        ("strings", 0, 57),
        ("clarinet", 0, 61),
        ("flute", 0, 57),
        ("glass", 0, 62),
    ],
    [orbit, orbit, halo, transit, halo, orbit, halo, transit, transit, orbit, halo],
    [
        (5, "celesta", 0, 38, "E--A-G A--B-c A--F-- B----."),
        (12, "horn", -12, 44, "A--E-- G----- A--C-- E----."),
        (17, "glass", 0, 42, "G--F-E E--F-A B-AF--"),
        (20, "harp", 0, 43, "...G-B ...F-B ...E-c ...G-E"),
        (28, "celesta", 0, 39, "E--A-- F--B-- G--B-- G---.."),
        (37, "clarinet", -12, 44, "E--A-G A--B-c A--F-- B----."),
    ],
    (16, 20, 22, 28, 18, 23, 25, 34, 30, 23, 17),
    [(3, 3, "roll", "x..... ......", 68, 20), (7, 8, "tabor", "X..... ...x..", 37, 26)],
)


# A hammocked Dorian shanty. The first mate takes each pickup on the
# clarinet and the deckhands reply in low strings a phrase later.
oar = [
    ("bass", "0--3.. 0--.3.", 0, 49),
    ("lute", "..23.2 ..34.3", 0, 47),
    ("pizz", "...2..", 12, 36),
]
rope = [("cello", "0--1--", 0, 38), ("wood", "1..3.2 1.23..", 12, 34)]
moon = [("harp", "134.32 1.34..", 0, 45), ("glass", "...2--", 12, 28)]
Score(
    "pirate-cove",
    "Half a Moon Aboard",
    "6/8",
    98,
    0,
    1,
    0.41,
    140,
    """
D5 A--D--|G/D B--A-G|Dm F--ED-|A E--.EF
Dm A-GF-D|C E--.EF|G G-AB-G|Dm A--.FG
Dm A-GF-D|Am C--E-F|G G-FE-G|Dm D---.D
Dm F-AD-A|C G--.EG|G/B B-AG-D|A E--.EF
Dm A-GF-D|C E--C-E|G G-AB-G|Dm D---..
F A---Bc|C/E G---EF|G D-GA-B|Dm/F A--.GF
C E---Gc|G/B B--d-B|Am c-BG-E|A #C--.DE
Dm F-DG-E|Am A--.EF|G G-AB-G|Dm A--.FG
Dm A-GF-D|C C--E-F|G G-FE-G|Dm D---.D
G G-AB-G|Dm F--.ED|G/B G-AB-d|A #c--.EF
Dm A-GF-D|C E--.EF|G G-AB-G|A A--.EF
""",
    [
        ("horn", -12, 49),
        ("clarinet", 0, 62),
        ("cello", 0, 57),
        ("clarinet", 0, 61),
        ("strings", 0, 54),
        ("flute", 0, 61),
        ("flute", 0, 59),
        ("clarinet", 0, 60),
        ("cello", 0, 55),
        ("strings", 0, 54),
        ("clarinet", 0, 57),
    ],
    [moon, oar, rope, oar, oar, moon, moon, rope, oar, oar, rope],
    [
        (4, "horn", -12, 42, "D--A-- G--... D--G-- F--..."),
        (8, "flute", 0, 43, "...A-- ...c-- B--A-G F--..."),
        (16, "lute", 0, 41, "...D-A G--E-G D--G-B A--..."),
        (20, "strings", -12, 32, "F--C-- G--E-- B--G-- F--..."),
        (32, "flute", 0, 40, "...A-- G--E-G B--A-G F--..."),
        (36, "horn", -12, 41, "D--G-- A--... G--D-- E--..."),
    ],
    (20, 20, 26, 24, 31, 21, 18, 23, 28, 33, 23),
    [
        (1, 4, "tabor", "X..x.. X....x", 40, 30),
        (1, 3, "rim", "...x..", 73, 27),
        (7, 9, "tabor", "X..x.. X..x.x", 44, 33),
        (8, 9, "tamb", "...x.. ......", 64, 22),
    ],
)

# Under a hundred panes. Water on the leaves sets off ripples in a
# shifting three-beat pattern, against the slow four of the strings.
dew = [
    ("harp", "134.34.2 13.24.32 1.34.432", 0, 46),
    ("vibes", "...3..4. .2...3.. ....4...", 12, 32),
]
roots = [
    ("cello", "0-------", 0, 40),
    ("glass", "3-------", 12, 23),
    ("celesta", "..2..4.. .3..2..4 ...2..3.", 12, 30),
]
lily = [("wood", "1..3..2. .3..2..4 ..2..3..", 12, 34), ("harp", "0---.32. 1..2..43", 0, 47)]
Score(
    "glasshouse",
    "Victoria in Bloom",
    "4/4",
    83,
    5,
    0,
    0.46,
    560,
    """
B B-----F-|E G--B--E-|C#m E---C-D-|F# F----...
B D--F-B--|E/G# G--F--E-|C#m E--G-c--|F# A----.F-
B B--d--c-|G#m B--G--F-|E G--B-AG-|F# F----...
E G--B-e--|D#m d--c--B-|C#m c--G-E--|B/D# F----.F-
E G--B--A-|G#m B--G--D-|C#m E--F-AG-|F# F----...
G#m G-----F-|E E---B---|B/D# F---D--F|C#m E----...
E B-----A-|F# A---F---|G#m G---D--F|F# F----...
B D--F-B--|E/G# G--F--E-|C#m E--G-c--|G#m B----.F-
E G--B--A-|B/D# F--D--F-|C#m E--F-AG-|F# F----...
""",
    [
        ("glass", 0, 61),
        ("clarinet", 0, 59),
        ("flute", 0, 54),
        ("strings", 0, 53),
        ("vibes", 0, 52),
        ("cello", 0, 53),
        ("glass", 0, 60),
        ("flute", 0, 57),
        ("clarinet", 0, 56),
    ],
    [roots, dew, dew, lily, roots, lily, roots, lily, dew],
    [
        (4, "celesta", 0, 38, "...B--F- ...E--G- ...c--G- ...A--F-"),
        (12, "clarinet", -12, 43, "E-----G- F-----D- E----.C- D-----.."),
        (17, "flute", 0, 41, "...D--F- G-----E- ...F--A-"),
        (20, "vibes", 0, 39, "...D--B- ...G--E- ...F--B- ...C--E-"),
        (28, "glass", -12, 47, "B-----F- E-----G- G-----E- D-----.."),
    ],
    (14, 19, 23, 26, 18, 26, 18, 28, 21),
    [],
)

# A two-step over the orchard. The tune starts in the gap after the
# downbeat. A rising three-note figure glances off the fourth each time.
sun = [("bass", "0--. 0.3.", 0, 45), ("lute", "..23 ..32", 0, 45), ("pizz", "..3.", 12, 37)]
amber = [("harp", "1.32 13.4", 0, 46), ("wood", "..2. .2..", 12, 32)]
hive = [("cello", "0---", 0, 38), ("lute", "1.32 1.3.", 0, 43), ("celesta", "...3 ....", 12, 29)]
Score(
    "honeyvale",
    "Three Bees in Clover",
    "2/4",
    84,
    3,
    0,
    0.36,
    160,
    """
A E-Ac|D D-F-|A/E E--C|E B-..
A .CEA|D F-ED|A/C# C-EA|E B--.
A .CEA|Bm F-AB|E G-FE|A A--.
D .FAd|A c-BA|Bm B-FD|E E--.
D .FAd|A/C# c-AE|E F-GE|A A--.
F#m A-CF|C#m G-EC|D D-EF|A E--.
Bm F-DF|F#m A-FC|D D-FE|E E--.
D .FAd|A/C# c-BA|Bm B-FD|E E--.
D .FAd|F#m c-AF|Bm F-ED|E E--.
A .CEA|D F-ED|A/C# C-EA|F#m c--.
D d-AF|A/E E-AC|Bm D-FD|E E--.
""",
    [
        ("lute", 0, 58),
        ("flute", 0, 62),
        ("flute", 0, 60),
        ("clarinet", 0, 62),
        ("strings", 0, 55),
        ("clarinet", 0, 58),
        ("lute", 0, 64),
        ("flute", 0, 58),
        ("clarinet", 0, 58),
        ("flute", 0, 62),
        ("clarinet", 0, 59),
    ],
    [amber, sun, sun, amber, hive, hive, amber, sun, hive, sun, amber],
    [
        (5, "wood", 0, 32, "..D. .E.C ...."),
        (12, "flute", 0, 41, "D--- E--- F--- G-.."),
        (17, "clarinet", -12, 39, "E-A- G-B- A-.."),
        (24, "flute", 0, 43, "D-F- C--- D-A- G-.."),
        (32, "lute", 0, 41, ".DFD .FAC .DFD .E.."),
        (36, "strings", -12, 33, "A--- A-F- E--- F-.."),
    ],
    (16, 19, 21, 24, 27, 21, 16, 23, 28, 22, 18),
    [
        (1, 2, "shaker", "..x.", 70, 22),
        (3, 4, "tamb", "..x. ....", 71, 24),
        (7, 9, "shaker", ".x.x ..x.", 71, 21),
    ],
)

# The stacks form a long nave. Five quiet pulses, three plus two, leave
# time for a bass response. A two-bar canon turns the page in the middle.
vellum = [("cello", "0---------", 0, 37), ("vibes", "..3...4... ....2...3.", 12, 31)]
index = [("harp", "1.3..24.3. 1..3.24..3", 0, 45), ("glass", "3---------", 12, 29)]
ink = [
    ("cello", "0-----1---", 0, 36),
    ("harp", "..3..24... ....23..4.", 0, 43),
    ("bell", "......3... ..........", 24, 23),
]
Score(
    "cloud-library",
    "An Atlas of Air",
    "5/4",
    92,
    -4,
    0,
    0.56,
    352,
    """
Ab C-----E---|Db F-----D---|Ab/Eb C-----A---|Eb G-----....
Ab E----FA---|Cm/G G-----E---|Fm F----GA-C-|Db D-----....
Bbm D----EF---|Ab/C E-----C---|Db F---A-G-F-|Eb E-----....
Ab A----Bc---|Eb/G B-----G---|Fm A----Bc-E-|Db F-----....
Bbm F----GA---|Ab/Eb E-----C---|Db F---E-D-C-|Eb E-----....
Fm C---F-A---|Cm E---G-c---|Fm A---G-F---|Cm G---E-C---
Db D---F-A---|Ab C---E-A---|Bbm D---F-B---|Eb G-----....
Ab A----Bc---|Eb/G B-----G---|Fm A----GF-E-|Db F-----....
Bbm D----EF---|Ab/C E-----C---|Db F---A-G-F-|Eb E-----....
""",
    [
        ("horn", -12, 49),
        ("strings", 0, 53),
        ("clarinet", 0, 58),
        ("flute", 0, 56),
        ("clarinet", 0, 58),
        ("cello", 0, 55),
        ("strings", 0, 52),
        ("flute", 0, 55),
        ("clarinet", 0, 56),
    ],
    [vellum, vellum, index, index, ink, index, ink, ink, vellum],
    [
        (4, "vibes", 0, 38, "...C--E--- ...G--E--- ...C--F--- ...A--F---"),
        (8, "horn", -12, 40, "B-----F--- E-----C--- D-----A--- G-----...."),
        (12, "glass", -12, 49, "E-----C--- E-----G--- C-----E--- D-----...."),
        (
            22,
            "clarinet",
            -12,
            47,
            "C---F-A--- E---G-c--- C---F-A--- E---G-c--- D---F-A--- C---E-A---",
        ),
        (28, "horn", -12, 40, "E-----A--- E-----G--- C-----F--- D-----...."),
    ],
    (18, 21, 22, 26, 19, 22, 29, 27, 19),
    [],
)


# The harvest round. Long and short strokes on the lute in nine, led
# out by two reeds. The bass sits out every other step of the reel.
apple = [("lute", "1.32.31.4 1.32..3.2", 0, 43), ("bass", "0--...3.. 0--......", 0, 46)]
barn = [("wood", "1..2..3.. .2..3..2.", 12, 35), ("harp", "0..3.2.3. 1.3.4.32.", 0, 46)]
sheaf = [
    ("cello", "0-----3--", 0, 37),
    ("pizz", "...2..3..", 12, 41),
    ("lute", "1.3.42..3 1.23..4.3", 0, 41),
]
Score(
    "autumn-fair",
    "The Cider Round",
    "9/8",
    109,
    -2,
    0,
    0.37,
    465,
    """
Bb F--B--D--|Eb E--G--B--|Cm G--E--D-C|F F-----..F
Bb B--A-GF--|Eb G--F-ED--|Cm C-EG--E-D|F F-----..F
Bb B--A-GF--|Gm G--A-Bd--|F/A c-BA--G-F|Bb B-----..F
Dm A--D-FA--|Gm B--G-Bd--|Cm c--B-AG-F|F A-----..G
Eb B--G-EB--|Bb/D F--D-FB--|Cm G-FE--D-C|F F-----...
Gm G--B--A-G|Dm F--A--F-D|Eb G--B--G-E|Bb F-----..F
Gm G--B--d-c|Cm c--G--E-G|Eb B--G--F-E|F A-----..F
Bb B--A-GF--|Eb G--F-ED--|Cm C-EG--E-D|Gm G-----..A
Eb B--G-EB--|Bb/D F--D-FB--|Cm G-FE--D-C|F F-----..F
""",
    [
        ("lute", 0, 59),
        ("flute", 0, 60),
        ("clarinet", 0, 61),
        ("strings", 0, 53),
        ("flute", 0, 57),
        ("clarinet", 0, 59),
        ("horn", -12, 49),
        ("strings", 0, 54),
        ("flute", 0, 58),
    ],
    [barn, apple, sheaf, apple, barn, barn, sheaf, sheaf, apple],
    [
        (4, "clarinet", -12, 41, "F--D--F-- E--B--G-- G-----C-- C-----..."),
        (9, "lute", 0, 47, "D--G--B-- ...F-AF-- D--F--..."),
        (12, "flute", 0, 41, "...F--D-- ...D--G-- E--G--C-- C-----..."),
        (20, "celesta", 0, 38, "...D--G-- ...F--A-- ...E--G-- D-----..."),
        (24, "clarinet", 0, 42, "D--G--B-- E--G--C-- G--F--E-- C-----..."),
        (29, "horn", -12, 40, "G-----E-- E-----C-- D-----..."),
    ],
    (17, 23, 26, 29, 21, 19, 23, 30, 22),
    [
        (1, 3, "tabor", "X.....x.. x..x.....", 43, 32),
        (1, 2, "tamb", "...x..x..", 72, 20),
        (6, 7, "rim", "...x..x..", 60, 24),
        (7, 8, "tabor", "X..x..... X.....x..", 43, 30),
    ],
)

# A winding key turns the celesta. The lower pair of strings mark
# wheel turns and the little steam whistle plays a falling minor third.
wheels = [("bass", "0... 0.3.", 0, 45), ("wood", "..3. .2.3", 12, 37), ("pizz", "..2.", 12, 32)]
cot = [("harp", "1.32 13.4", 0, 42), ("glass", "3---", 12, 26)]
station = [("lute", "1.3. 13.2", 0, 42), ("cello", "0---", 0, 37), ("bell", "..3. ....", 24, 25)]
Score(
    "toy-railway",
    "The Eiderdown Express",
    "2/4",
    76,
    -3,
    0,
    0.38,
    254,
    """
Eb B-G-|Ab c-A-|Eb/G B-G-|Bb F-..
Eb G-GF|Ab E-A-|Eb/G G-BE|Bb F-..
Eb G-GF|Cm E-GB|Fm A-GF|Eb E-..
Ab c-BA|Eb B-G-|Fm A-CF|Bb D-..
Ab c-BA|Eb/G B-GF|Fm A-GF|Eb E-..
Cm G--E|Gm D--F|Ab E--A|Eb G-..
Fm F--A|Cm G--E|Ab F-GA|Bb B-..
Ab c-BA|Eb B-G-|Fm A-CF|Bb D-..
Ab c-BA|Cm B-GE|Ab A-GE|Bb F-..
Eb G-GF|Ab E-A-|Eb/G G-BE|Cm G-..
Ab c-BA|Eb B-GE|Fm F-GA|Bb F-..
""",
    [
        ("flute", 0, 53),
        ("celesta", 12, 48),
        ("clarinet", 0, 60),
        ("flute", 0, 57),
        ("pizz", 0, 54),
        ("clarinet", 0, 54),
        ("vibes", 12, 43),
        ("flute", 0, 57),
        ("clarinet", 0, 56),
        ("celesta", 12, 48),
        ("flute", 0, 55),
    ],
    [cot, wheels, wheels, station, station, cot, cot, station, wheels, wheels, cot],
    [
        (4, "clarinet", 0, 40, "E--- C--- E--- D-.."),
        (10, "flute", 0, 43, "C-F- B-G-"),
        (14, "celesta", 0, 38, "..CF D-F- E-A- G-E-"),
        (20, "wood", 0, 35, "..CE ..DF ..EA ..EG"),
        (29, "vibes", 0, 41, "E--- C-F- B-.."),
        (36, "flute", 0, 41, "B-G- c-A- B-G- E-.."),
    ],
    (13, 16, 19, 20, 24, 17, 14, 22, 24, 22, 17),
    [
        (1, 2, "shaker", ".x.x", 70, 21),
        (3, 4, "rim", "..x. ...x", 62, 24),
        (7, 9, "shaker", "..x. .x.x", 71, 23),
        (8, 9, "rim", "x... ..x.", 72, 23),
    ],
)

# Two hammers, two breaths, three sparks. The seven-beat figure moves
# from metal to wood and then dissolves over a pedal in the hot pool.
anvil = [("cello", "0---1--", 0, 42), ("steel", "1...3.. ..2..4.", 12, 39)]
bellows = [("bass", "0...3.. 0...1..", 0, 48), ("wood", "..3..2. .2.3..4", 12, 38)]
magma = [
    ("flue", "0------", 0, 37),
    ("harp", "1.3.423 1.2.343", 0, 42),
    ("steel", "....3.. .......", 24, 30),
]
Score(
    "crystal-forge",
    "Seven Sparks",
    "7/8",
    95,
    2,
    1,
    0.50,
    359,
    """
B5 B---F--|G/B G---D--|Em/B E---G--|F# F---...
Bm F-D-B--|G G-F-D--|Em E-F-GAB|F# #A---...
Bm F-D-B--|A A-E-C--|G D-E-FG-|F# F---...
Bm B-A-F--|G B-A-G--|D/A A-F-DEF|Em G---...
G B-A-G--|D/F# F-E-D--|Em E-F-GAB|F# #A---...
D D---A--|G G---B--|D/F# F---A--|A E---...
Em E---B--|G G---B--|Bm/F# F---D--|F# F---...
Bm F-D-B--|G G-F-D--|Em E-F-GAB|D A---...
G B-A-G--|D/F# F-E-D--|Em E-F-GAB|F# #A---...
""",
    [
        ("steel", 0, 48),
        ("horn", -12, 52),
        ("clarinet", 0, 58),
        ("strings", 0, 55),
        ("clarinet", 0, 60),
        ("flute", 0, 58),
        ("flue", 0, 53),
        ("strings", 0, 56),
        ("horn", -12, 47),
    ],
    [bellows, anvil, bellows, anvil, bellows, magma, magma, bellows, anvil],
    [
        (5, "clarinet", 0, 42, "D---G-- G---E-- F---..."),
        (8, "steel", 12, 36, "..D-F-- ..C-E-- ..D-G-- C---..."),
        (12, "horn", -12, 43, "D---B-- D---G-- F---A-- E---..."),
        (20, "glass", -12, 49, "F---D-- B---G-- A---F-- C---..."),
        (24, "vibes", 0, 40, "..G-B-- ..D-G-- ..D-F-- ..F-#A--"),
        (28, "flute", 0, 38, "B---F-- D---G-- G---E-- F---..."),
    ],
    (17, 24, 24, 29, 21, 20, 22, 32, 21),
    [
        (1, 3, "tabor", "X...x.. x.x....", 38, 35),
        (3, 4, "rim", "..x.... ....x..", 47, 24),
        (7, 8, "tabor", "X.x.x.. X...x..", 40, 33),
    ],
)

# A bowed drone opens onto D Lydian. The flue organ sounds in the nave
# and the choir of glasses answers across the water, one fifth higher.
fjord = [("cello", "0-----------", 0, 39), ("glass", "3-----4-----", 12, 26)]
stave = [("flue", "0-----------", 0, 41), ("harp", "1.3.4.2.3.4. 1.2.34.2.3..", 0, 42)]
ribbon = [
    ("harp", "1..3.42..3.4 1..2.34.23..", 0, 44),
    ("celesta", "...3.....2.. ......4.....", 12, 30),
]
Score(
    "aurora",
    "Winter at the Long Sound",
    "12/8",
    104,
    3,
    0,
    0.57,
    773,
    """
D D-----A-----|E/D E-----B-----|D F-----E---D-|A A--------...
D F----GA---E-|E G-----F-E---|D/F# D-----F--A--|A E--------...
Bm B----cd---A-|E G-----B-A---|D F-----E--D--|A E--------...
D A----Bc---d-|E B-----A-G---|F#m A-----G--F--|Bm D--------...
D F----GA---E-|E/G# G-----F-E---|D/A D-----F--E--|A A--------...
Bm B-----F-----|F#m A-----E-----|G =G---A-B---A-|D/F# F--------...
Em E-----B-----|Bm/D F-----D-----|G =G----AB---=G-|A E--------...
D F----GA---E-|E G-----F-E---|D/F# D-----F--A--|Bm B--------...
D A----Bc---d-|E B-----A-G---|D F-----E--D--|A E--------...
""",
    [
        ("glass", 0, 54),
        ("clarinet", 0, 57),
        ("flute", 0, 54),
        ("strings", 0, 52),
        ("flue", 0, 54),
        ("cello", 0, 53),
        ("flute", 0, 55),
        ("strings", 0, 54),
        ("clarinet", 0, 55),
    ],
    [fjord, stave, ribbon, ribbon, stave, fjord, stave, ribbon, fjord],
    [
        (4, "glass", 0, 35, "A-----D----- B-----E----- A-----D----- A--------..."),
        (9, "horn", -12, 43, "E-----G----- A-----F----- C--------..."),
        (12, "clarinet", -12, 44, "F-----A----- E-----B----- C-----F----- F--------..."),
        (16, "vibes", 12, 30, "...D-----F-- ...E-----G-- ...D-----F-- ...E-----A--"),
        (20, "glass", 0, 38, "D-----F----- E-----A----- D-----=G----- A--------..."),
        (28, "flute", 0, 39, "D-----A----- E-----B----- F-----A----- D--------..."),
    ],
    (17, 22, 24, 28, 17, 23, 25, 31, 21),
    [],
)

# A masked waltz. Clarinet and flute trade the two roles before coming
# together in the last turn. The floor falls a semitone at each bow.
velvet = [("cello", "0-----", 0, 42), ("harp", "1343.2 13.42.", 0, 46)]
mask = [("bass", "0--...", 0, 45), ("pizz", "..2.3.", 12, 43), ("harp", "..3.4.", 0, 42)]
balcony = [
    ("lute", "1.32.3 13.42.", 0, 40),
    ("cello", "0---1-", 0, 39),
    ("bell", "....3. ......", 24, 24),
]
Score(
    "opera",
    "The Fox and the Swan",
    "3/4",
    88,
    -3,
    1,
    0.50,
    741,
    """
Cm G---c-|Fm A--GF-|G4 G-CED-|G D--.EF
Cm G--Ec-|G/B =B--AG-|Eb/Bb B--BG-|F/A =A--GF-
Ab A--AE-|Cm/G G-E-C-|Fm F-GA-F|G D--.EF
Cm G--Ec-|G/B =B--AG-|Cm/Bb B--dc-|F/A =A--cB-
Fm/Ab A-G-FE|Cm/G G-E-C-|G7 D-F-=B-|Cm c---..
Eb B--GB-|Bb/D d--cB-|Cm c-BG-E|Ab A---..
Fm A--c-A|Eb/G G-FE-D|Fm F-G-AF|G D--.EF
Cm c--G-E|Fm A--F-D|D7 #F--AD-|G G---..
Ab E--CA-|Eb/G G-BG-E|Fm F-GA-F|G =B--.EF
Cm G--Ec-|G/B =B--AG-|Cm/Bb B--dc-|F/A =A--cB-
Ab A--AE-|Cm/G G-E-C-|Fm F-GA-F|G D--.EF
""",
    [
        ("horn", -12, 46),
        ("clarinet", 0, 63),
        ("clarinet", 0, 61),
        ("flute", 0, 60),
        ("flute", 0, 57),
        ("strings", 0, 53),
        ("clarinet", 0, 59),
        ("cello", 0, 53),
        ("strings", 0, 51),
        ("flute", 0, 58),
        ("clarinet", 0, 59),
    ],
    [velvet, mask, mask, velvet, balcony, balcony, mask, velvet, mask, mask, velvet],
    [
        (4, "flute", 0, 40, "E---.. .D--.. ..G-.. ..F-.."),
        (9, "strings", -12, 29, "C---E- A---.. G---.."),
        (12, "clarinet", -12, 46, "E---G- D---G- C---E- F---C-"),
        (16, "horn", -12, 40, "C---F- E---.. G---F- E---.."),
        (20, "flute", 0, 40, "G---.. F---.. E--G-- c---.."),
        (27, "celesta", 0, 33, "..D-G- .E-G-c .F-A-c ..D-#F-"),
        (32, "horn", -12, 42, "A---.. B---.. C---.. G---.."),
        (36, "clarinet", 0, 42, "E--CG- D---.. G--EG- F---.."),
        (40, "flute", 0, 39, "c---B- c--B-G A---.. G---.."),
    ],
    (22, 25, 22, 24, 29, 32, 24, 21, 29, 31, 22),
    [(3, 4, "tamb", "....x. ......", 70, 18), (8, 9, "tabor", "x.....", 46, 24)],
)

# Six wide beats in a canyon. Four notes on the expedition horn are
# answered farther up the ridge. A quiet plucked tune settles by the embers.
canyon = [("cello", "0-----------", 0, 42), ("wood", "....3.....2. ..3.......2.", 12, 28)]
ember = [("lute", "1.34..2.3.4. 1.23..4..3.2", 0, 47), ("bass", "0-----...3..", 0, 44)]
ridge = [("harp", "1..34...2.3. 1...3.2..34.", 0, 45), ("glass", "3-----1-----", 12, 24)]
Score(
    "dragon-bones",
    "Echo in the Ribcage",
    "6/4",
    107,
    0,
    0,
    0.48,
    764,
    """
G5 G-------D---|F/G A-------F---|C/G E-----D-C---|G5 D-------....
G G---D---B-A-|F A-----G-F---|C/E E---G---D-C-|G/D D-------....
G B---G---d-c-|Dm A-----F-D---|C E---G---A-G-|G D-------....
Em G-----B-A-G-|F A---G-F-E---|C E-----G-E-D-|Dm D-------....
F F-----A-G-F-|C/E E---D-C-E---|G/D D-----G-A-B-|F A-------....
C c---G---A-G-|G/B B-----A-G---|Am A---E---F-E-|Dm F-------....
C/E G---E---c-B-|F A-----G-F---|C/G E---G---D-C-|D D-------....
G G---D---B-A-|F A-----G-F---|C/E E---G---A-B-|Dm A-------....
F A---G---F-E-|C/E G-----E-D---|G/D D---G---B-A-|D #F-------....
""",
    [
        ("flute", 0, 55),
        ("horn", -12, 57),
        ("clarinet", 0, 59),
        ("lute", 0, 60),
        ("flute", 0, 55),
        ("strings", 0, 52),
        ("flute", 0, 57),
        ("horn", -12, 54),
        ("clarinet", 0, 56),
    ],
    [ridge, canyon, ember, ridge, ember, ridge, ember, ember, canyon],
    [
        (5, "flute", 0, 43, "F---C---A-G- E-----D-C--- ....D---G---"),
        (9, "horn", -12, 44, "F-------D--- G-----E----- B-------...."),
        (13, "clarinet", -12, 43, "C-----A----- G-----C----- A-----D-----"),
        (17, "wood", 0, 37, "....C---G--- ....B---G--- ....A---F---"),
        (20, "horn", -12, 44, "G-----E----- D-----B----- E-----A----- D-----A-----"),
        (24, "lute", 0, 42, "....C-G-E--- ....F-A-C--- ....C-E-G--- ....D-A-#F---"),
        (29, "flute", 0, 39, "F---C---A-G- E-----D-C--- ....F---A---"),
    ],
    (15, 25, 20, 18, 24, 28, 22, 30, 19),
    [
        (1, 2, "tabor", "X.......x... ......x.....", 38, 33),
        (3, 4, "rim", "......x..... ..........x.", 60, 21),
        (6, 7, "tabor", "X.....x..... ....x.....x.", 41, 31),
    ],
)


# Bright steel pans above a dark tide. The boat lists lazily first to
# one side and then the other as the plucked strings slip off the beat.
icing = [
    ("bass", "0--.3..0 0--.3...", 0, 46),
    ("lute", "..3..24. .2.3..4.", 0, 45),
    ("bamboo", "...2..3.", 12, 33),
]
cocoa = [
    ("cello", "0---1---", 0, 36),
    ("harp", ".32.3.4. 1.3..432", 0, 45),
    ("pan", "...3..2. ..4..3..", 12, 34),
]
sailor = [
    ("wood", "1..2..3. ...2..3.", 12, 37),
    ("lute", "..32.34. .2.3.4.2", 0, 42),
    ("bass", "0--.3...", 0, 43),
]
Score(
    "sugar-isles",
    "The Marzipan Regatta",
    "4/4",
    89,
    -3,
    0,
    0.34,
    514,
    """
Eb B--G--E-|Ab A--F--E-|Fm C--F--A-|Bb F----...
Eb6 .G-B--cB|Ab .A-c--B-|Fm7 .A-G--FE|Bb7 D--F--..
Eb .G-B--cB|Cm .G-E--G-|Fm7 F--A--GF|Bb B-----..
Ab .c-B--A-|Gm .B-G--F-|Fm7 .A-F--CD|Eb E----.FG
Ab .c-B--A-|Cm .G-E--G-|Fm F--A--GF|Bb B-----..
Cm G--E-FG-|Gm D--F-GA-|Ab E--A-Bc-|Eb/G B-----..
Fm A--F-GA-|Cm G--E-FG-|Fm7 F--A--cB|Bb7 F-----..
Eb6 .G-B--cB|Ab .A-c--B-|Fm7 .A-G--FE|Cm G--E--..
Ab .c-B--A-|Eb/G .B-G--F-|Fm7 .A-G--FE|Bb7 D--F--..
""",
    [
        ("vibes", 0, 47),
        ("pan", 0, 56),
        ("clarinet", 0, 59),
        ("flute", 0, 56),
        ("celesta", 0, 54),
        ("strings", 0, 52),
        ("pan", 0, 58),
        ("clarinet", 0, 59),
        ("pan", 0, 56),
    ],
    [cocoa, icing, sailor, cocoa, sailor, cocoa, icing, cocoa, icing],
    [
        (4, "flute", 0, 37, "E-----.. E---F-E- C-----.. ...B--F-"),
        (9, "celesta", 12, 30, "...E--G- ...F--A- ...D--.."),
        (12, "clarinet", -12, 41, "E-----F- D-----.. C---E-F- G-----.."),
        (21, "wood", 0, 39, "..D-G-B- ..E-A-c- ..B-G-E-"),
        (24, "strings", -12, 35, "F---C--- E---G--- C---F--- D-----.."),
        (28, "vibes", 12, 32, "...E--G- ...A--E- ...C--F- ...G--E-"),
    ],
    (14, 18, 22, 21, 17, 23, 20, 23, 17),
    [
        (1, 2, "rim", "...x..x. ..x..x..", 73, 25),
        (2, 4, "shaker", ".x.x.x.x", 70, 20),
        (5, 7, "tabor", "x...x... x......x", 44, 27),
        (6, 8, "rim", "...x..x. ..x..x..", 71, 23),
    ],
)

# Ten steps under the leaves. Bamboo stakes answer the rain, three and
# three against pairs of two. The chamber opens as the inner pulse rests.
vine = [("bamboo", "1..3..2.3. .2..3.4.3.", 12, 43), ("cello", "0---------", 0, 38)]
jade = [("glass", "3---------", 12, 24), ("harp", "0..3.42.3. 0..2.34.3.", 0, 45)]
step = [
    ("wood", "...2..3.2. 1..2..3...", 12, 36),
    ("bass", "0--...1...", 0, 43),
    ("bamboo", "1..3....2. ...3..4...", 12, 38),
]
Score(
    "jungle-temple",
    "Ten Steps to Jade",
    "10/8",
    94,
    1,
    1,
    0.51,
    981,
    """
A5 A-----E---|G/A G-----D---|D/A F-----E-D-|A5 E-----....
Am E--A--c-B-|G D--G--B-A-|D F--A--G-E-|Am E-----....
Am A--c--B-G-|Em G--B--A-E-|D D--F--A-G-|Am A-----....
C E--G-c--B-|G/B D--G-B--A-|Am C--E-A--G-|D F-----....
C E--G-c--B-|Bm D--F-B--A-|Em G--B-A--E-|D D-----....
D F-----A---|C E-----G---|Em G--B--A-E-|A5 E-----....
D D-----F---|C E-----G---|Bm B--A--F-D-|Em E-----....
Am E--A--c-B-|G D--G--B-A-|D F--A--G-E-|Am E-----....
C E--G-c--B-|G/B D--G-B--A-|Am C--E-A--G-|E5 E-----....
""",
    [
        ("bamboo", 0, 54),
        ("flute", 0, 59),
        ("clarinet", 0, 58),
        ("bamboo", 0, 56),
        ("flute", 0, 58),
        ("strings", 0, 52),
        ("clarinet", 0, 57),
        ("flute", 0, 58),
        ("vibes", 0, 49),
    ],
    [jade, vine, step, jade, step, jade, vine, step, vine],
    [
        (4, "vibes", 0, 39, "A-----.... G-----.... D-----.... ...E--A---"),
        (9, "flute", 0, 38, "...E--G--- ...F--A--- ...E--A---"),
        (12, "clarinet", -12, 44, "G-----E--- G-----D--- A-----E--- A-----...."),
        (16, "horn", -12, 39, "C-----G--- F-----D--- E-----B--- A-----...."),
        (20, "bamboo", 0, 37, "...F--D-A- ...E--C-G- ...G--B-E- ...A--...."),
        (27, "glass", 0, 38, "G--------- E-----C--- D-----G--- F-----D--- E-----...."),
    ],
    (15, 19, 23, 18, 25, 29, 22, 26, 18),
    [
        (1, 2, "tabor", "X.....x.x. x..x....x.", 38, 31),
        (2, 3, "rim", "...x....x. ......x...", 65, 23),
        (4, 4, "tabor", "x..x..x.x.", 42, 30),
        (6, 8, "shaker", "..x..x.x.x", 72, 20),
        (6, 7, "tabor", "X..x....x. x.....x.x.", 39, 30),
    ],
)
