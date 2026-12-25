#!/usr/bin/env python3
"""Draw the Phase 0 environment map over a copy of the source and write its data file.

Coordinates are source pixels (1672x941). Outlines are hand-placed guides for Phase 1, not masks.
Run: .venv/bin/python scripts/phase00_map.py
"""
import json
import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
C = {"vegetation": (60, 230, 60), "water": (0, 200, 255), "falls": (255, 255, 255), "rock": (255, 150, 40),
     "ruins": (255, 60, 220), "mountain": (150, 120, 255), "cloud": (255, 235, 90), "mist": (255, 110, 110),
     "sky": (120, 170, 255)}
R = [
 ("V1", "Tree: trunk, limbs, canopy", "vegetation", [(0,0),(600,0),(640,45),(700,38),(765,100),(765,130),(750,178),(670,175),(600,130),(500,165),(455,188),(330,178),(285,210),(200,212),(110,200),(50,215),(0,300)]),
 ("V2", "Shaded bushes and vines", "vegetation", [(0,300),(55,340),(110,380),(145,440),(130,470),(0,470)]),
 ("V3", "Flower slope", "vegetation", [(0,470),(90,475),(200,520),(300,560),(480,580),(480,600),(250,600),(230,660),(100,690),(0,690)]),
 ("V4", "Near flowers", "vegetation", [(0,790),(60,780),(110,775),(200,800),(300,810),(330,840),(400,900),(400,941),(0,941)]),
 ("V5", "Shrub and pool-edge plants", "vegetation", [(655,735),(670,680),(720,690),(740,635),(800,625),(870,665),(890,715),(925,705),(955,745)]),
 ("V6", "Lily pads", "vegetation", [(515,925),(590,903),(660,908),(712,938),(530,941)]),
 ("V7", "Plateau trees", "vegetation", [(735,410),(870,375),(1110,370),(1270,425),(1265,460),(1110,455),(960,415),(740,425)]),
 ("W1", "Reflective pool", "water", [(0,765),(230,722),(330,705),(520,705),(570,745),(760,765),(830,790),(990,820),(1130,858),(1300,880),(1400,941),(712,941),(600,903),(520,900),(400,860),(300,810),(110,775),(0,790)]),
 ("W2", "River strip", "water", [(1266,430),(1418,428),(1410,434),(1385,439),(1282,439)]),
 ("F1", "Right great fall", "falls", [(1282,437),(1385,437),(1390,600),(1388,690),(1290,705),(1275,690),(1278,520)]),
 ("F2", "Centre fall", "falls", [(884,415),(907,415),(908,500),(900,598),(872,585),(878,480)]),
 ("F3", "Left fall, two sheets", "falls", [(733,418),(745,440),(768,455),(770,500),(750,530),(708,530),(716,470)]),
 ("F4", "Broken fall under the cliff", "falls", [(828,505),(840,515),(848,575),(822,575)]),
 ("F5", "Hazy far falls", "falls", [(556,358),(606,365),(604,420),(560,412)]),
 ("F6", "Small cascade", "falls", [(452,620),(474,624),(487,665),(490,702),(460,702),(455,660)]),
 ("R1", "Ledge and near cliff", "rock", [(90,475),(330,465),(465,485),(486,510),(486,588),(300,560),(200,520)]),
 ("R2", "Cascade boulders", "rock", [(230,610),(360,582),(420,585),(455,625),(500,625),(655,632),(658,697),(455,702),(250,695)]),
 ("R3", "Pool rim", "rock", [(560,733),(700,735),(1010,755),(1060,765),(1100,825),(1340,845),(1475,941),(1400,941),(1300,880),(1130,858),(990,820),(830,790),(760,765)]),
 ("R4", "Plateau cliffs", "rock", [(738,425),(960,415),(1110,455),(1275,460),(1275,690),(1200,640),(1060,595),(870,585),(820,545),(770,500)]),
 ("R5", "Right cliff", "rock", [(1390,440),(1672,440),(1672,800),(1450,840),(1372,710),(1410,590)]),
 ("R6", "Floating islands", "rock", [(312,350),(340,275),(400,268),(483,298),(470,345),(445,370),(402,360),(355,430)]),
 ("R7", "Left boulders", "rock", [(0,695),(45,697),(100,735),(100,745),(0,752)]),
 ("R8", "Mid-left boulders", "rock", [(105,680),(150,668),(200,672),(265,705),(225,735),(110,745)]),
 ("R9", "Front boulders", "rock", [(310,845),(385,840),(485,868),(530,905),(490,915),(400,900)]),
 ("V8", "Wooded valley slopes", "vegetation", [(862,650),(900,635),(1000,620),(1100,625),(1210,660),(1250,700),(1130,690),(1000,700),(900,690)]),
 ("A1", "Near arches", "ruins", [(50,235),(140,228),(185,245),(200,380),(265,390),(265,460),(110,460),(55,360)]),
 ("A2", "Castle", "ruins", [(865,375),(905,332),(1000,335),(1060,275),(1115,203),(1175,255),(1215,265),(1240,300),(1300,315),(1300,345),(1100,345)]),
 ("A3", "Right ruins", "ruins", [(1515,410),(1520,380),(1595,378),(1598,318),(1668,318),(1668,375),(1590,390),(1560,415)]),
 ("M1", "Snow mountain", "mountain", [(750,315),(900,255),(1020,215),(1100,138),(1230,190),(1310,235),(1530,262),(1600,300),(1500,345),(1300,310),(1115,203),(1000,320),(850,345)]),
 ("M2", "Far cliff and foothill", "mountain", [(560,355),(655,345),(715,305),(775,345),(860,350),(850,385),(720,425),(620,430)]),
 ("C1", "Right cumulus", "cloud", [(1200,170),(1300,145),(1395,115),(1450,0),(1672,0),(1672,240),(1400,235),(1300,195)]),
 ("C2", "Cloud behind the mountain", "cloud", [(755,305),(820,248),(950,230),(1010,200),(1050,178),(1020,215),(900,255)]),
 ("C3", "Clouds in front of the slope", "cloud", [(1220,285),(1310,235),(1400,262),(1490,320),(1490,350),(1400,345),(1330,298)]),
 ("C4", "Sunlit bands", "cloud", [(200,215),(480,215),(760,265),(690,325),(490,340),(485,290),(400,262),(320,270),(200,265)]),
 ("C5", "Cloud sea", "cloud", [(490,480),(700,480),(770,540),(960,590),(1000,640),(1100,570),(1190,640),(1290,705),(1370,790),(1672,770),(1672,941),(1475,941),(1340,845),(1100,825),(1010,755),(870,665),(660,680),(570,600)]),
 ("H1", "Mist at right fall", "mist", [(1240,740),(1290,690),(1390,685),(1400,790),(1290,790)]),
 ("H2", "Mist at centre and left falls", "mist", [(690,520),(770,495),(830,560),(950,560),(960,610),(800,610)]),
 ("H3", "Haze below far islands", "mist", [(280,440),(560,430),(720,430),(700,480),(490,480)]),
 ("S1", "Planet (fixed)", "sky", [(1213,90),(1240,35),(1290,3),(1300,60),(1270,150),(1230,150)]),
]
SUN, GLINT = (275, 160), (260, 797)
GLOW = [("G1", "Glow candidate: shaded blue flowers", (0, 530, 62, 575)),
        ("G2", "Glow candidate: near-left violet flowers", (22, 778, 110, 835))]

src = Image.open(ROOT / "assets/source/source.png").convert("RGB")
k = 1.5
im = src.resize((round(1672 * k), round(941 * k)), Image.LANCZOS)
font = ImageFont.load_default(24)
over = Image.new("RGBA", im.size)
d = ImageDraw.Draw(over)
for _, _, g, p in R:
    d.polygon([(x * k, y * k) for x, y in p], fill=C[g] + (38,))
    d.line([(x * k, y * k) for x, y in p + p[:1]], fill=C[g] + (255,), width=3)
for _, _, b in GLOW:
    d.rectangle([v * k for v in b], outline=(0, 255, 220, 255), width=4)


def tag(x, y, s, col):
    b = d.textbbox((x, y), s, font=font, anchor="mm")
    d.rectangle((b[0] - 5, b[1] - 4, b[2] + 5, b[3] + 4), fill=(0, 0, 0, 215))
    d.text((x, y), s, font=font, fill=col, anchor="mm")


for i, _, g, p in R:
    xs, ys = zip(*p)
    x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    if i == "W2":
        y -= 22
    if i == "W1":
        x, y = 560, 820
    if i == "R3":
        x, y = 1230, 850
    tag(x * k, y * k, i, C[g])
for i, _, b in GLOW:
    tag((b[0] + b[2]) / 2 * k, (b[1] + b[3]) / 2 * k, i, (0, 255, 220))
sx, sy = SUN[0] * k, SUN[1] * k
d.ellipse((sx - 38, sy - 38, sx + 38, sy + 38), outline=(255, 120, 0, 255), width=5)
for tx, ty in ((420, 400), (640, 330), (250, 420)):
    d.line((sx, sy, tx * k, ty * k), fill=(255, 120, 0, 230), width=4)
tag(sx, sy, "SUN", (255, 170, 60))
im = Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")
out = ROOT / "renders/preview/phase00/environment-map.png"
im.save(out)
json.dump({"space": "source pixels 1672x941", "note": "guides, not masks", "sun": SUN, "sun_glint": GLINT,
           "regions": [{"id": i, "name": n, "group": g, "polygon": p} for i, n, g, p in R],
           "glow_candidates": [{"id": i, "name": n, "box": b} for i, n, b in GLOW]},
          open(ROOT / "docs/phase00/environment-map.json", "w"), indent=1)
print(out, len(R), "regions")
