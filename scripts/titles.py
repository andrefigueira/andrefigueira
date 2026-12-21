"""Generate the large type in assets/type, in the same typeface as the banner.

GitHub strips font sizes from READMEs, so anything bigger than a heading has to
be an image. Each line gets a dark and a light version, picked with <picture>.

    uv pip install --target .pylib fonttools uharfbuzz
    PYTHONPATH=.pylib python3 scripts/titles.py
"""

from hero import ROOT, Face

OUT = ROOT / "assets" / "type"
COLORS = {"dark": "#f0f3f6", "light": "#1f2328"}

# file name: (text, size in px)
LINES = {
    "games": ("Games", 48),
    "taken": ("You saw what took her. It saw you.", 34),
    "explore": ("Things to get lost in", 48),
    "history": ("5,000 years on one chart", 34),
    "tools": ("Tools I wanted", 48),
    "open-source": ("Open source", 48),
    "reality": ("What is reality made of?", 74),
    "stack": ("What I build with", 48),
    "off-the-clock": ("Off the clock", 48),
    "hello": ("Say hello", 48),
}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    face = Face("grotesk", wght=700)
    for name, (text, size) in LINES.items():
        d, width = face.path(text, 0, size, size)
        w, h = round(width) + 2, round(size * 1.28)
        for theme, color in COLORS.items():
            (OUT / f"{name}-{theme}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
                f'<title>{text}</title><path d="{d}" fill="{color}"/></svg>\n'
            )
        print(f"{name}: {w}x{h}")


if __name__ == "__main__":
    build()
