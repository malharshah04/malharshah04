"""Draws assets/banner.svg, the train map at the top of my profile page, from the projects on my website.

pip install fonttools brotli pillow
python scripts/banner.py ../portfolio
"""
import base64
import io
import json
import math
import re
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageOps

site = Path(sys.argv[1] if len(sys.argv) > 1 else "../portfolio")
code = (site / "js/site.js").read_text(encoding="utf-8")
words = (site / "js/content.js").read_text(encoding="utf-8")

LINES = {"web": ("#ff5a4f", "Web"), "ai": ("#35c98e", "AI and vision"), "hardware": ("#ffc53d", "Hardware and networks"), "desktop": ("#5aa2ff", "Desktop")}
BG, INK, SOFT = "#0c1428", "#f4f1e8", "#aeb9d6"
WIDE, SIDE, STEP, ROW, TOP = 1000, 100, 160, 140, 200  # the picture, and the space between stations, rows and the heading
PER_ROW = 6
SPEED, STOP = 260, 2.4  # how fast the train runs, and how long it waits
FIRST = "jarvis"  # the project that shows first
PHOTO = 416, 234

# What the website knows
projects = {}
for block in re.split(r"\n    \{ (?=id: )", words.split("projects: [", 1)[1].split("\n  ],", 1)[0])[1:]:
    get = lambda key: (re.search(rf'\b{key}: "((?:[^"\\]|\\.)*)"', block) or [None, None])[1]
    many = lambda key: json.loads(re.search(rf"\b{key}: (\[[^\]]*\])", block)[1])
    projects[get("id")] = {"name": get("name"), "short": get("short") or get("name"), "lines": many("lines"), "tools": many("tools"), "image": get("image")}
order = json.loads(re.search(r"const order = (\[.*\]);", code)[1])
joins = json.loads(re.search(r"const joins = (\{.*\});", code)[1])
assert set(order) == set(projects), f"Not on the phone map: {set(projects) ^ set(order)}"
on = lambda id_: joins.get(id_, projects[id_]["lines"])

# Letters become shapes, because GitHub doesn't load fonts inside pictures
shapes, fonts = {}, {}
for weight in (600, 800):
    font = instantiateVariableFont(TTFont(site / "fonts/figtree.woff2"), {"wght": weight})
    fonts[weight] = font, font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm


def text(value, x, y, size, fill=INK, weight=600, anchor="start"):
    font, glyphs, cmap, em = fonts[weight]
    names = [cmap.get(ord(c), ".notdef") for c in value]
    wide = sum(glyphs[n].width for n in names)
    at, out = 0, []
    for name in names:
        ref = shapes.get((weight, name))
        if ref is None:
            pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.0f}")
            glyphs[name].draw(pen)
            ref = shapes[weight, name] = f"g{len(shapes)}", pen.getCommands()
        if ref[1]:
            out.append(f'<use href="#{ref[0]}" x="{at:.0f}"/>')
        at += glyphs[name].width
    scale = size / em
    left = x - wide * scale * {"start": 0, "middle": 0.5, "end": 1}[anchor]
    return f'<g transform="translate({left:.1f} {y}) scale({scale:.5f} {-scale:.5f})" fill="{fill}">{"".join(out)}</g>', wide * scale



# The track runs along one row, turns, and comes back along the next
rows = math.ceil(len(order) / PER_ROW)
HIGH = TOP + ROW * (rows - 1) + 90
turn = ROW / 2
spot, far, tracks = {}, {}, []
gone = 0
for i, id_ in enumerate(order):
    row, k = divmod(i, PER_ROW)
    x, y = SIDE + STEP * (k if row % 2 == 0 else PER_ROW - 1 - k), TOP + ROW * row
    if i:
        px, py = spot[order[i - 1]]
        gone += STEP if py == y else math.pi * turn
        path = f"L{x} {y}" if py == y else f"A{turn:.0f} {turn:.0f} 0 0 {1 if row % 2 else 0} {x} {y}"
        shared = next(l for l in on(id_) if l in on(order[i - 1]))
        tracks.append((shared, f"M{px} {py}", path))
    spot[id_], far[id_] = (x, y), gone
way = tracks[0][1] + "".join(t[2] for t in tracks)

# When the train reaches each station
whole = gone / SPEED + STOP * len(order)
points, times, seen = [], [], {}
for i, id_ in enumerate(order):
    t = far[id_] / SPEED + STOP * i
    seen[id_] = t / whole, min(1, (t + STOP) / whole)
    points += [far[id_] / gone] * 2
    times += seen[id_]
clock = f'dur="{whole:.2f}s" begin="-{max(0, seen[FIRST][0] * whole - 0.6):.2f}s" repeatCount="indefinite"'
join = lambda values: ";".join(f"{v:.5f}".rstrip("0").rstrip(".") for v in values)

parts = [text("Malhar Shah", 40, 78, 60, weight=800)[0], text("Software, code and design", WIDE - 40, 74, 26, SOFT, anchor="end")[0]]
at = 40
for colour, name in LINES.values():
    label, w = text(name, at + 26, 127, 21, SOFT)
    parts.append(f'<circle cx="{at + 9}" cy="120" r="9" fill="{colour}"/>{label}')
    at += w + 56
parts.append('<g fill="none" stroke-width="16" stroke-linecap="round">' + "".join(f'<path d="{a}{b}" stroke="{LINES[name][0]}"/>' for name, a, b in tracks) + "</g>")
for i, id_ in enumerate(order):
    x, y = spot[id_]
    name = projects[id_]["short"]
    half = text(name, 0, 0, 23)[1] / 2 + 16
    label = text(name, min(max(x, half), WIDE - half), y + (46 if i % 2 == 0 else -30), 23, anchor="middle")[0]
    parts.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{BG}" stroke="{INK}" stroke-width="6"/>{label}')
parts.append(f'<g class="move"><g transform="scale(1.3)"><path fill="{INK}" d="M-36 -10H27Q38 -10 38 0T27 10H-36Z"/><path fill="{BG}" d="M-29 -5h12v6h-12zM-11 -5h12v6h-12zM7 -5h12v6h-12z"/></g>'
             f'<animateMotion {clock} rotate="auto" calcMode="linear" keyPoints="{join(points)}" keyTimes="{join(times)}" path="{way}"/></g>')
for i, id_ in enumerate(order):
    p, (x, y) = projects[id_], spot[id_]
    photo, tall = "", 88
    if p["image"]:
        picture = ImageOps.fit(Image.open(site / f"images/{p['image']}.webp").convert("RGB"), PHOTO, Image.LANCZOS, centering=(0.5, 0))
        data = io.BytesIO()
        picture.save(data, "WEBP", quality=68, method=6)
        photo = f'<image x="10" y="10" width="{PHOTO[0]}" height="{PHOTO[1]}" href="data:image/webp;base64,{base64.b64encode(data.getvalue()).decode()}"/>'
        tall += PHOTO[1] + 6
    tools = p["tools"][:4]
    while text(", ".join(tools), 0, 0, 20)[1] > PHOTO[0] - 16:
        tools = tools[:-1]
    w, base = PHOTO[0] + 20, tall - 88
    left = min(max(x - w / 2, 12), WIDE - 12 - w)
    below = y + 62 + tall < HIGH - 8
    top = y + 62 if below else y - 54 - tall
    a, b = seen[id_]
    steps = [(0, "hidden")] * (a > 0) + [(a, "visible")] + [(b, "hidden")] * (b < 1)
    parts.append(f'<g class="move" visibility="hidden" transform="translate({left:.0f} {top:.0f})"><animate attributeName="visibility" calcMode="discrete" {clock} values="{";".join(v for _, v in steps)}" keyTimes="{join(t for t, _ in steps)}"/>'
                 f'<rect width="{w}" height="{tall}" rx="14" fill="{BG}" stroke="{LINES[p["lines"][0]][0]}" stroke-width="4"/>{photo}{text(p["name"], 18, base + 38, 30, weight=800)[0]}{text(", ".join(tools), 18, base + 70, 20, SOFT)[0]}</g>')
defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in shapes.values() if d)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {HIGH}" role="img" aria-label="Malhar Shah. Software, code and design. A metro map of {len(projects)} projects, with a train that stops at each one and shows its picture.">'
       f"<style>@media(prefers-reduced-motion:reduce){{.move{{display:none}}}}</style><defs>{defs}</defs>"
       f'<rect width="{WIDE}" height="{HIGH}" rx="14" fill="{BG}"/>{"".join(parts)}</svg>\n')
(Path(__file__).parent.parent / "assets/banner.svg").write_text(svg, encoding="utf-8")
print(f"{len(projects)} projects, {whole:.0f} seconds a round, {len(svg) // 1024} KB, {WIDE}x{HIGH}")
