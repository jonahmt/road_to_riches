"""Typeset the A3 contact sheet using the original PNG previews and ReportLab.

Run with Python 3.11+, Ghostscript and Poppler on macOS. The --proof
option allows unfinished worlds in a local proof. No renders are modified.
"""

import json
import math
import re
import sys
from pathlib import Path
from subprocess import run

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
proof = "--proof" in sys.argv
WORK = ROOT / ".runtime/atlas-print"
WORK.mkdir(exist_ok=True, parents=True)
worlds = re.findall(r'\["([\w-]+)", "([^"]+)", "#', (ROOT / "web/src/atlas/catalog.ts").read_text())
scores = json.loads((ROOT / "web/public/atlas/music/scores.json").read_text())
assert len(worlds) == 24 and set(dict(worlds)) == set(scores)
fonts = Path("/System/Library/Fonts/Supplemental")
for alias, filename in [("text", "Georgia"), ("italic", "Georgia Italic"), ("caps", "Arial Bold")]:
    pdfmetrics.registerFont(TTFont(alias, str(fonts / (filename + ".ttf"))))

w, h = A3
doc = canvas.Canvas(str(WORK / "Worlds.pdf"), pagesize=A3, pageCompression=1, invariant=1)
doc.setTitle("Royal Atlas | The worlds and music of Road to Riches")
doc.setAuthor("Road to Riches")
doc.setCreator("Royal Atlas")
doc.setSubject("A guide to the twenty-four worlds and their original scores")
navy, ivory, gold, cream, bronze, ink, rule = [
    HexColor(x)
    for x in ("#101E34", "#FFFAEF", "#EDC179", "#FFF6DE", "#946125", "#334866", "#B68C50")
]


def box(x, y, width, height, clr):
    doc.setFillColor(clr)
    doc.rect(x, h - y - height, width, height, fill=1, stroke=0)


def stroke(x, y, x2, y2, clr=rule, width=0.5):
    doc.setStrokeColor(clr)
    doc.setLineWidth(width)
    doc.line(x, h - y, x2, h - y2)


def label(x, y, value, size=10, font="text", clr=navy, tracking=0, anchor=0, limit=1000):
    width = pdfmetrics.stringWidth(value, font, size) + (len(value) - 1) * tracking
    if width > limit:
        size *= limit / width
        width = limit
    txt = doc.beginText(x - width * anchor, h - y)
    txt.setFont(font, size)
    txt.setFillColor(clr)
    txt.setCharSpace(tracking)
    txt.textOut(value)
    doc.drawText(txt)


def polygon(points, color):
    path = doc.beginPath()
    path.moveTo(points[0][0], h - points[0][1])
    for x, y in points[1:]:
        path.lineTo(x, h - y)
    path.close()
    doc.setFillColor(color)
    doc.drawPath(path, fill=1, stroke=0)


def jewel(x, y, r, color):
    polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], color)


def compass(x, y):
    for r, weight in [(27.5, 0.65), (25, 0.3), (19, 0.65)]:
        doc.setStrokeColor(gold)
        doc.setLineWidth(weight)
        doc.circle(x, h - y, r)

    def point(a, r):
        return (x + math.sin(a) * r, y - math.cos(a) * r)

    for i in range(48):
        a = i * math.pi / 24
        stroke(*point(a, 20 if i % 3 == 0 else 22.2), *point(a, 24), gold, 0.6)
    for i in range(8):
        a = i * math.pi / 4
        tip = point(a, 31 if i % 2 == 0 else 16)
        for sign in (-1, 1):
            polygon([(x, y), tip, point(a + sign * math.pi / 8, 7)], cream if sign == 1 else rule)
    jewel(x, y, 5, navy)
    jewel(x, y, 3.1, gold)


def time(seconds):
    return f"{seconds // 60}:{seconds % 60:02}"


box(0, 0, w, h, ivory)
box(0, 0, w, 111, navy)
stroke(0, 106, w, 106, gold, 0.45)
stroke(0, 111, w, 111, rule, 1.5)
compass(65, 55)
label(115, 37, "ROAD TO RICHES", 10, "caps", gold, 2.8)
label(112, 82, "Royal Atlas", 44, "text", cream)
stroke(367, 57, w - 280, 57, rule, 0.45)
jewel(367, 57, 3.5, gold)
jewel(w - 280, 57, 3.5, gold)
label(w - 32, 47, "24 WORLDS   /   24 SCORES", 11, "caps", gold, 1.55, 1)
label(w - 32, 73, "The illustrated listening guide", 15, "italic", cream, 0, 1)
left = 31
gap = 13
width = (w - 2 * left - gap * 3) / 4
height = width * 0.598
pitch = (h - 130 - 40) / 6
for n, (slug, title) in enumerate(worlds):
    x = left + (n % 4) * (width + gap)
    y = 130 + (n // 4) * pitch
    score = scores[slug]
    source = list(HERE.glob("*/" + slug + ".png"))
    box(x - 0.6, y - 0.6, width + 1.2, height + 1.2, rule)
    if len(source) == 1:
        doc.saveState()
        clip = doc.beginPath()
        clip.rect(x, h - y - height, width, height)
        doc.clipPath(clip, stroke=0)
        # Full-bleed placement, preserving proportions inside a PDF clip.
        with source[0].open("rb") as png:
            native = png.read(24)[16:]
        ratio = int.from_bytes(native[:4], "big") / int.from_bytes(native[4:], "big")
        dw = max(width, height * ratio)
        dh = dw / ratio
        doc.drawImage(str(source[0]), x + (width - dw) / 2, h - y - (height + dh) / 2, dw, dh)
        doc.restoreState()
    elif not proof:
        raise ValueError(slug)
    ty = y + height
    box(x, ty + 7, 23, 29, navy)
    label(x + 11.5, ty + 25.5, f"{n + 1:02}", 10, "caps", gold, 0.4, 0.5)
    label(x + 30, ty + 17.5, title, 13.6, "text", navy, limit=width - 30)
    cue = time(n * 8)
    label(x + 30, ty + 32, score["title"], 9.7, "italic", ink, limit=width - 56)
    label(x + width, ty + 31.8, cue, 8.8, "caps", bronze, 0, 1)
    if n < 20:
        stroke(x, ty + 46, x + width, ty + 46, rule, 0.3)

stroke(left, h - 45, w - left, h - 45, rule, 0.7)
jewel(left, h - 45, 2.8, bronze)
jewel(w - left, h - 45, 2.8, bronze)
label(left, h - 23, "LISTENING REEL", 8.8, "caps", bronze, 1.45)
label(left + 112, h - 23, "Times mark each theme’s entrance in the 3:13 reel.", 10.5, "italic", ink)
label(w - left, h - 23, "ROAD TO RICHES", 8.8, "caps", bronze, 1.5, 1)
doc.showPage()
doc.save()

if not proof:
    # Keep the typography and compass as vectors. Only the placed artwork
    # gets print compression, with full chroma detail in small scenery.
    run(
        [
            "gs",
            "-q",
            "-dSAFER",
            "-dBATCH",
            "-dNOPAUSE",
            "-sDEVICE=pdfwrite",
            "-dCompatibilityLevel=1.6",
            "-dDetectDuplicateImages=false",
            "-dDownsampleColorImages=true",
            "-dColorImageDownsampleType=/Bicubic",
            "-dColorImageResolution=350",
            "-dAutoFilterColorImages=false",
            "-dColorImageFilter=/DCTEncode",
            f"-sOutputFile={HERE / 'Worlds.pdf'}",
            "-c",
            "<< /ColorImageDict << /QFactor 0.20 /Blend 1 /HSamples [1 1 1 1] "
            "/VSamples [1 1 1 1] >> >> setdistillerparams",
            "-f",
            str(WORK / "Worlds.pdf"),
        ],
        check=True,
    )
    run(
        [
            "pdftoppm",
            "-singlefile",
            "-scale-to",
            "2600",
            "-jpeg",
            "-jpegopt",
            "quality=94",
            str(HERE / "Worlds.pdf"),
            str(HERE / "Worlds"),
        ],
        check=True,
    )
