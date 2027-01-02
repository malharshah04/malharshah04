"""Draws assets/banner.svg from my website's map, so both always show the same projects.

pip install fonttools brotli
python scripts/banner.py ../portfolio
"""
import json
import math
import re
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

site = Path(sys.argv[1] if len(sys.argv) > 1 else "../portfolio")
code = (site / "js/site.js").read_text(encoding="utf-8")
words = (site / "js/content.js").read_text(encoding="utf-8")

COLOURS = {"web": "#ff5a4f", "ai": "#35c98e", "hardware": "#ffc53d", "desktop": "#5aa2ff"}
BG, INK, SOFT = "#0c1428", "#f4f1e8", "#aeb9d6"
SPEED, STOP = 300, 2.2  # the same as on the website
TOP = 120  # room for my name above the map

# What the website knows
projects = {}
for block in re.split(r"\n    \{ (?=id: )", words.split("projects: [", 1)[1].split("\n  ],", 1)[0])[1:]:
    get = lambda key: (re.search(rf'\b{key}: "((?:[^"\\]|\\.)*)"', block) or [None, None])[1]
    many = lambda key: json.loads(re.search(rf"\b{key}: (\[[^\]]*\])", block)[1])
    projects[get("id")] = {"name": get("name"), "short": get("short") or get("name"), "line": many("lines")[0], "tools": many("tools")}

tracks = {name: json.loads(points) for name, points in re.findall(r"^    (\w+): (\[\[.*\]\]),$", code.split("const tracks = {", 1)[1].split("};", 1)[0], re.M)}
tour = json.loads(re.search(r"const tour = (\[\[.*\]\]);", code)[1])
stations = []
for kind, id_, rest in re.findall(r'\$\{(stop|below|above)\("([\w-]+)", ([^)]*)\)\}', code):
    a = json.loads(f"[{rest}]")
    x, y = a[:2]
    stations.append((id_, x, y, *((x, y + 42, "middle") if kind == "below" else (x, y - 26, "middle") if kind == "above" else a[2:5])))
keys = [json.loads(f"[{a}]") for a in re.findall(r"\$\{key\(([^)]*)\)\}", code)]
missing = set(projects) - {s[0] for s in stations}
assert not missing, f"No station for {missing}"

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


# When the train reaches each station
way = tour + tour[-2::-1]
legs, found, gone = [], {}, 0
for (x1, y1), (x2, y2) in zip(way, way[1:]):
    long = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / long, (y2 - y1) / long
    for id_, x, y, *_ in stations:
        along, off = (x - x1) * ux + (y - y1) * uy, abs((x - x1) * uy - (y - y1) * ux)
        if id_ not in found and off < 3 and -1 < along < long + 1:
            found[id_] = gone + min(max(along, 0), long)
    gone += long
assert len(found) == len(stations), f"The train misses {set(projects) - set(found)}"
order = sorted(found, key=found.get)
whole = gone / SPEED + STOP * len(order)
points, times, seen = [0], [0], {}
for i, id_ in enumerate(order):
    t = found[id_] / SPEED + STOP * i
    seen[id_] = t / whole, (t + STOP) / whole
    points += [found[id_] / gone] * 2
    times += seen[id_]
points.append(1)
times.append(1)

draw = lambda p: "M" + "L".join(f"{x} {y}" for x, y in p)
body = [f'<path d="{draw(p)}" stroke="{COLOURS[name]}"/>' for name, p in tracks.items()]
parts = ['<g fill="none" stroke-width="13" stroke-linejoin="round" stroke-linecap="round">' + "".join(body) + "</g>"]
for x, y, label, *end in keys:
    parts.append(text(label, x, y, 17, SOFT, anchor="end" if end else "start")[0])
for id_, x, y, lx, ly, anchor in stations:
    parts.append(f'<circle cx="{x}" cy="{y}" r="13" fill="{BG}" stroke="{INK}" stroke-width="5"/>' + text(projects[id_]["short"], lx, ly, 20, anchor=anchor)[0])
join = lambda values: ";".join(f"{v:.5f}".rstrip("0").rstrip(".") for v in values)
parts.append(f'<g class="move"><path fill="{INK}" d="M-36 -10H27Q38 -10 38 0T27 10H-36Z"/><path fill="{BG}" d="M-29 -5h12v6h-12zM-11 -5h12v6h-12zM7 -5h12v6h-12z"/>'
             f'<animateMotion dur="{whole:.2f}s" repeatCount="indefinite" rotate="auto" calcMode="linear" keyPoints="{join(points)}" keyTimes="{join(times)}" path="{draw(way)}"/></g>')
for id_, x, y, *_ in stations:
    p = projects[id_]
    name, w1 = text(p["name"], 18, 32, 23, weight=800)
    tools, w2 = text(", ".join(p["tools"][:4]), 18, 58, 17, SOFT)
    w = max(w1, w2) + 36
    left, top = min(max(x - w / 2, 8), 1192 - w), y - 52 - 74 if y > 200 else y + 54
    a, b = seen[id_]
    when = f'values="hidden;visible;hidden" keyTimes="0;{a:.5f};{b:.5f}"' if a > 0 else f'values="visible;hidden" keyTimes="0;{b:.5f}"'
    parts.append(f'<g class="move" visibility="hidden" transform="translate({left:.1f} {top})"><animate attributeName="visibility" calcMode="discrete" dur="{whole:.2f}s" repeatCount="indefinite" {when}/>'
                 f'<rect width="{w:.1f}" height="74" rx="10" fill="{BG}" stroke="{COLOURS[p["line"]]}" stroke-width="3"/>{name}{tools}</g>')
title = text("Malhar Shah", 42, 74, 54, weight=800)[0] + text("Software, code and design", 1158, 70, 24, SOFT, anchor="end")[0]
defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in shapes.values() if d)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {TOP + 420}" role="img" aria-label="Malhar Shah. Software, code and design. A metro map of {len(projects)} projects, with a train that stops at each one.">'
       f"<style>@media(prefers-reduced-motion:reduce){{.move{{display:none}}}}</style><defs>{defs}</defs>"
       f'<rect width="1200" height="{TOP + 420}" rx="14" fill="{BG}"/>{title}<g transform="translate(0 {TOP})">{"".join(parts)}</g></svg>\n')
(Path(__file__).parent.parent / "assets/banner.svg").write_text(svg, encoding="utf-8")
print(f"{len(projects)} projects, {whole:.0f} seconds a round, {len(svg) // 1024} KB")
