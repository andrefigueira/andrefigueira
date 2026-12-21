"""Generate the profile banner: assets/hero.svg, and hero-still.svg for reduced motion.

The scene is footage of the black hole in 3D Solar System, with the Milky Way
passing behind it and bending into a ring. It sits inside the SVG, so the type
on top stays sharp at any size. Text is converted to vector paths because
GitHub serves SVGs as images, which can't load web fonts.

    uv pip install --target .pylib fonttools uharfbuzz
    PYTHONPATH=.pylib python3 scripts/hero.py

To shoot the footage again, open this at 2016x600 and record the canvas:

    https://3dsolarsystem.online/viewer/?mode=screensaver&show=blackhole&start=blackhole-galaxy&drift=50&hold=20

Keep the left 1440 pixels, cross-fade the end into the start and encode it as an
AVIF sequence at scripts/footage/black-hole.avif, with a keyframe every 10
frames. Safari decodes from the last keyframe for every frame it shows, so with
fewer of them the footage plays in slow motion there. black-hole.webp is a single
frame, shown when a browser can't play the sequence or motion is turned off.
"""

import base64
import urllib.request
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".fonts"
FOOTAGE = ROOT / "scripts" / "footage"
OUT = ROOT / "assets" / "hero.svg"
STILL = ROOT / "assets" / "hero-still.svg"

FONTS = {
    "grotesk": "https://github.com/google/fonts/raw/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf",
}

NAME = "André Figueira"
GREETING = "Hey, I'm"
ROLES = [
    "Principal engineer",
    "Game developer",
    "Independent researcher",
    "Music producer",
    "Founder of Voidmode Studios",
]

W, H = 1200, 500
TEXT_X = 64
TEXT = "#f0f3f6"
WARM = "#ffb46b"
ROLE_SECONDS = 3.2


def font_path(key):
    CACHE.mkdir(exist_ok=True)
    path = CACHE / f"{key}.ttf"
    if not path.exists():
        urllib.request.urlretrieve(FONTS[key], path)
    return path


class Face:
    """A font we can shape with HarfBuzz and draw with fontTools."""

    def __init__(self, key, wght=None):
        path = font_path(key)
        self.tt = TTFont(path)
        if wght is not None:
            self.tt = instantiateVariableFont(self.tt, {"wght": wght})
            blob = hb.Blob(self._bytes())
        else:
            blob = hb.Blob.from_file_path(str(path))
        self.hb_font = hb.Font(hb.Face(blob))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()

    def _bytes(self):
        buf = BytesIO()
        self.tt.save(buf)
        return buf.getvalue()

    def path(self, text, x, baseline, size):
        """Return (svg path data, advance width in px) for a line of text."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, {"kern": True, "liga": True})
        scale = size / self.upem
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        cursor = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.order[info.codepoint]
            gx = x + (cursor + pos.x_offset) * scale
            gy = baseline - pos.y_offset * scale
            self.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, gx, gy)))
            cursor += pos.x_advance
        return pen.getCommands(), cursor * scale


def data_uri(name, mime):
    return f"data:{mime};base64,{base64.b64encode((FOOTAGE / name).read_bytes()).decode()}"


def build(moving):
    bold = Face("grotesk", wght=700)
    medium = Face("grotesk", wght=500)

    greeting, _ = medium.path(GREETING, TEXT_X + 4, 208, 34)
    lines = [bold.path(word, TEXT_X, 304 + i * 96, 104) for i, word in enumerate(NAME.split())]
    name = "".join(d for d, _ in lines)
    name_w = max(w for _, w in lines)
    loop = ROLE_SECONDS * len(ROLES)
    share = 100 / len(ROLES)
    role_paths = [medium.path(role, TEXT_X + 4, 456, 32)[0] for role in ROLES]

    if moving:
        roles = "\n    ".join(
            f'<path class="role" style="animation-delay:{i * ROLE_SECONDS - loop:.1f}s" d="{d}"/>'
            for i, d in enumerate(role_paths)
        )
        style = f"""
  <style>
    .role {{ opacity: 0; animation: role {loop:.1f}s infinite; }}
    @keyframes role {{
      0% {{ opacity: 0; }}
      {share * 0.12:.2f}%, {share * 0.88:.2f}% {{ opacity: 1; }}
      {share:.2f}%, 100% {{ opacity: 0; }}
    }}
  </style>"""
        footage = f"""
  <image href="{data_uri("black-hole.avif", "image/avif")}" width="{W}" height="{H}"/>

  <!-- a small saucer that drifts across every so often, for the UFO people -->
  <g opacity="0">
    <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.6;0.62;0.97;0.99;1" dur="34s" repeatCount="indefinite"/>
    <animateMotion dur="34s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;0.6;0.99;1" calcMode="linear"
      path="M-60,90 C200,46 420,120 640,66 S1040,34 1260,82"/>
    <g transform="scale(1.7)">
      <path d="M-8,1 C-7,-7 7,-7 8,1 Z" fill="#6d7a8c"/>
      <ellipse cy="3" rx="17" ry="4.4" fill="#2b313b"/>
      <path d="M-17,3 A17,4.4 0 0 1 17,3 Z" fill="#4a5463"/>
      <circle cx="-9" cy="4.6" r="1.5" fill="#fff3df"/>
      <circle cy="5.9" r="1.5" fill="#fff3df"/>
      <circle cx="9" cy="4.6" r="1.5" fill="#fff3df"/>
    </g>
  </g>"""
    else:
        style = footage = ""
        roles = f'<path d="{role_paths[0]}"/>'

    out = OUT if moving else STILL
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
  <title id="t">André Figueira</title>
  <desc id="d">Principal engineer, game developer, independent researcher, music producer and founder of Voidmode Studios. Behind the name, the Milky Way passes behind a black hole.</desc>{style}
  <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="#020204"/>
  <image href="{data_uri("black-hole.webp", "image/webp")}" width="{W}" height="{H}"/>{footage}

  <path d="{greeting}" fill="{TEXT}"/>
  <path d="{name}" fill="{TEXT}"/>
  <g fill="{WARM}">
    {roles}
  </g>
  </g>
</svg>
"""
    out.write_text(svg)
    print(f"wrote {out} ({len(svg) / 1024:.0f} KB), name ends at x={TEXT_X + name_w:.0f}")


if __name__ == "__main__":
    build(moving=True)
    build(moving=False)
