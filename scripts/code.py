"""Draws assets/code.svg, the malhar.js box on my profile page. Change LINES and run: python scripts/code.py"""
from html import escape
from pathlib import Path

LINES = [
    ("built", ["Jarvis", "Skillex"]),
    ("web", ["React", "Next.js", "Three.js"]),
    ("code", ["Python", "Java", "C++", "Rust"]),
    ("ai", ["YOLO", "OpenCV", "scikit-learn"]),
    ("hardware", ["ESP32", "KiCad"]),
]
BLUE, WHITE, GREEN, YELLOW = "#5aa2ff", "#f4f1e8", "#35c98e", "#ffc53d"
ROUND, TYPED = 14, 0.75  # seconds for one round, and the part of it spent typing
LETTER, PAUSE = 10, 3  # width of a letter, and the pause after a line counted in letters

rows = [[("const ", BLUE), ("malhar", WHITE), (" = {", WHITE)], [("  from: ", GREEN), ("'Mumbai'", YELLOW), (",", WHITE)]]
rows += [[(f"  {name}: ", GREEN), ("[" + ", ".join(f"'{v}'" for v in values) + "]", YELLOW), (",", WHITE)] for name, values in LINES]
rows += [[("  next: ", GREEN), ("() => ", BLUE), ("'keep building'", YELLOW)], [("};", WHITE)]]
lengths = [sum(len(t) for t, _ in row) for row in rows]
assert max(lengths) <= 42, "A line is too long for the box"

path = Path(__file__).parent.parent / "assets/code.svg"
top = path.read_text(encoding="utf-8").split('<g font-family="Consolas', 1)[0]  # the window with its title
gap = 206 / (len(rows) - 1)
total = sum(lengths) + PAUSE * len(rows)
out, typed = [], 0
for i, row in enumerate(rows):
    y = 70 + gap * i
    start, end = ((typed + PAUSE) / total * TYPED, (typed + PAUSE + lengths[i]) / total * TYPED)
    typed += PAUSE + lengths[i]
    spans = "".join(f'<tspan fill="{colour}">{escape(text, quote=False)}</tspan>' for text, colour in row)
    wide = lengths[i] * LETTER + 14
    out.append(f'<clipPath id="k{i}"><rect x="20" y="{y - 18:.1f}" width="440" height="{gap:.1f}"><animate attributeName="width" dur="{ROUND}s" repeatCount="indefinite" '
               f'values="0;0;{wide};{wide}" keyTimes="0;{start:.4f};{end:.4f};1"/></rect></clipPath><g clip-path="url(#k{i})"><text xml:space="preserve" x="24" y="{y:.1f}">{spans}</text></g>')
path.write_text(top + '<g font-family="Consolas,Menlo,monospace" font-size="16.5">' + "".join(out) + "</g></svg>\n", encoding="utf-8")
