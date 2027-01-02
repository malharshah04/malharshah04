"""Copies my website onto my profile page: map, projects, tools, headline, photo and the malhar.js box.

pip install fonttools brotli pillow
python scripts/sync.py ../portfolio

.github/workflows/sync.yml runs this by itself when the website changes.
"""
import json
import re
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw

site = Path(sys.argv[1] if len(sys.argv) > 1 else "../portfolio").resolve()
home = Path(__file__).resolve().parent.parent
# The website's content file is JavaScript, so Node reads it
site_data = json.loads(subprocess.run(
    ["node", "-e", "const fs=require('fs');process.stdout.write(JSON.stringify(new Function(fs.readFileSync(process.argv[1],'utf8')+';return SITE')()))", str(site / "js/content.js")],
    capture_output=True, text=True, encoding="utf-8", check=True).stdout)

# Pictures
for name in ("banner", "code"):
    subprocess.run([sys.executable, str(home / f"scripts/{name}.py"), str(site)], check=True)
size, ring = 1600, 34
face = Image.open(site / "images/malhar.webp").convert("RGB").resize((size, size), Image.LANCZOS)
for theme, colour in (("dark", "#f4f1e8"), ("light", "#101a33")):
    photo, mask = Image.new("RGBA", (size, size)), Image.new("L", (size, size))
    ImageDraw.Draw(photo).ellipse((0, 0, size - 1, size - 1), fill=colour)
    ImageDraw.Draw(mask).ellipse((ring, ring, size - ring - 1, size - ring - 1), fill=255)
    photo.paste(face, (0, 0), mask)
    photo.resize((500, 500), Image.LANCZOS).save(home / f"assets/malhar-{theme}.webp", quality=90)

# Text
headline = re.search(r"<h1>Hi, I'm Malhar Shah\. (.*?)</h1>", (site / "index.html").read_text(encoding="utf-8"), re.S)[1].strip()
tools = ['<table align="center">']
for group, items in site_data["tools"].items():
    cells = []
    for item in items:
        name, _, file = item.partition(":")
        file = file or name.lower()
        shutil.copy(site / f"images/icons/{file}.svg", home / f"assets/icons/{file}.svg")
        cells.append(f'<img src="assets/icons/{file}.svg" height="40" alt="{escape(name)}" title="{escape(name)}">')
    tools.append(f"  <tr>\n    <td><b>{escape(group)}</b></td>\n    <td>{' '.join(cells)}</td>\n  </tr>")
tools.append("</table>")
projects = ["<table>", '  <tr>\n    <th align="left">Project</th>\n    <th align="left">What it does</th>\n    <th align="left">Built with</th>\n  </tr>']
for p in site_data["projects"]:
    live = f' <a href="{escape(p["live"])}">Open it</a>' if p.get("live") else ""
    projects.append(f'  <tr>\n    <td><a href="https://github.com/malharshah04/{p["code"]}"><b>{escape(p["name"])}</b></a></td>\n'
                    f'    <td>{escape(p["about"], quote=False)}{live}</td>\n    <td>{escape(", ".join(p["tools"]), quote=False)}</td>\n  </tr>')
projects.append("</table>")

page = home / "README.md"
text = page.read_text(encoding="utf-8")
for name, new in (("headline", f"### {headline} From Mumbai, India."), ("tools", "\n".join(tools)), ("projects", "\n".join(projects))):
    text, found = re.subn(rf"(<!-- {name} -->\n).*?(\n<!-- /{name} -->)", lambda m: m[1] + new + m[2], text, flags=re.S)
    assert found == 1, f"README.md has no place for {name}"
page.write_text(text, encoding="utf-8")
print(f"{len(site_data['projects'])} projects and {sum(map(len, site_data['tools'].values()))} tools copied")
