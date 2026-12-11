"""Embed the artwork, font and letter code into an offline postcard."""
from base64 import b64encode
from pathlib import Path

here = Path(__file__).resolve().parent
project = here.parent
def encoded(path):
    return b64encode(path.read_bytes()).decode("ascii")

template = (here / "card.html").read_text()
assets = {
    "LIT": encoded(project / "art" / "lit.webp"),
    "DARK": encoded(project / "art" / "dark.webp"),
    "FONT": encoded(here / "letter-font.woff2"),
    "LICENSE": (here / "FONT-LICENSE.txt").read_text(),
    "JS": (here / "card.js").read_text(),
}
for key, content in assets.items():
    marker = f"%%{key}%%"
    assert template.count(marker) == 1, marker
    template = template.replace(marker, content)
(project / "index.html").write_text(template)
