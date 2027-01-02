"""Draws assets/code.svg, the malhar.js box on my profile page. Change CODE and run: python scripts/code.py ../portfolio

The number of stops is counted from the projects on my website.
"""
import json
import re
import sys
from html import escape
from pathlib import Path

site = Path(sys.argv[1] if len(sys.argv) > 1 else "../portfolio")
stops = len(json.loads(re.search(r"const order = (\[.*\]);", (site / "js/site.js").read_text(encoding="utf-8"))[1]))

# k: keyword, f: function, s: text in quotes, o: what the program prints, anything else: plain
CODE = [
    [("f", "jarvis.wake"), ("", "("), ("s", "'Malhar'"), ("", ");")],
    [],
    [("k", "while "), ("", "(mumbai.isAwake) {")],
    [("k", "  const "), ("", "idea = "), ("f", "notice"), ("", "("), ("s", "'a real problem'"), ("", ");")],
    [("k", "  const "), ("", "it = "), ("f", "code"), ("", "(idea)."), ("f", "test"), ("", "()."), ("f", "ship"), ("", "();")],
    [("k", "  if "), ("", "(stuck) "), ("f", "play"), ("", "("), ("s", "'chess'"), ("", ");")],
    [("", "  metro."), ("f", "addStop"), ("", "(it);")],
    [("", "}")],
    [("o", f"> {stops} stops built. Next stop: yours?")],
]
COLOURS = {"k": "#5aa2ff", "f": "#35c98e", "s": "#ffc53d", "o": "#ff8a80", "": "#f4f1e8"}
ROUND, TYPED = 14, 0.7  # seconds for one round, and the part of it spent typing
LETTER, PAUSE = 10, 3  # width of a letter, and the pause after a line counted in letters

lengths = [sum(len(t) for _, t in row) for row in CODE]
assert max(lengths) <= 42, "A line is too long for the box"
path = Path(__file__).parent.parent / "assets/code.svg"
top = path.read_text(encoding="utf-8").split('<g font-family="Consolas', 1)[0]  # the window with its title
top = re.sub(r'aria-label="[^"]*"', f'aria-label="Code being typed: Jarvis wakes Malhar, who turns real problems into projects. {stops} stops built. Next stop: yours?"', top, count=1)
gap = 206 / (len(CODE) - 1)
total = sum(lengths) + PAUSE * len(CODE)
out, typed = [], 0
for i, row in enumerate(CODE):
    y = 70 + gap * i
    start, end = (typed + PAUSE) / total * TYPED, (typed + PAUSE + lengths[i]) / total * TYPED
    typed += PAUSE + lengths[i]
    if not row:
        continue
    spans = "".join(f'<tspan fill="{COLOURS[kind]}">{escape(text, quote=False)}</tspan>' for kind, text in row)
    wide = lengths[i] * LETTER + 14
    out.append(f'<clipPath id="k{i}"><rect x="20" y="{y - 18:.1f}" width="440" height="{gap:.1f}"><animate attributeName="width" dur="{ROUND}s" repeatCount="indefinite" '
               f'values="0;0;{wide};{wide}" keyTimes="0;{start:.4f};{end:.4f};1"/></rect></clipPath><g clip-path="url(#k{i})"><text xml:space="preserve" x="24" y="{y:.1f}">{spans}</text></g>')
path.write_text(top + '<g font-family="Consolas,Menlo,monospace" font-size="16.5">' + "".join(out) + "</g></svg>\n", encoding="utf-8")
