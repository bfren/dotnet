"""Builds the logo files, README banners and preview images. README.md beside this has the rules they follow.

    python artwork/build.py <project> <output folder>

Needs fonttools (pip install fonttools), rsvg-convert (librsvg) and, for JPEGs, ImageMagick.
"""
import subprocess
import sys
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

CREAM, AMBER = "#f4efe6", "#ffb52e"
BLUE, PINK = "#6fa3d8", "#f07f9f"  # Wrap's and Rnd's, which Jeebs borrows, so they must stay the same in all three

# mark: drawn on the 512px tile. art: what the banner shows, placed on its 1280x320.
# preview: how far to move and enlarge the art for the preview image, which is 1280x640.
WRAP = (
    '<g fill="none" stroke-width="62" stroke-linecap="round" stroke-linejoin="round">'
    f'<path stroke="{CREAM}" d="M172 106L82 256L172 406"/><path stroke="{BLUE}" d="M340 106L430 256L340 406"/></g>'
    f'<circle cx="256" cy="256" r="68" fill="{AMBER}"/>'
)
MERLIN = (
    f'<path fill="{CREAM}" d="M160 520C190 460 212 396 204 330C196 270 206 216 262 180C300 156 350 146 412 160L404 252'
    'C384 268 376 290 384 326C396 384 424 440 430 520Z"/>'
    '<path fill="#8f76d6" d="M60 520C64 400 84 330 96 256C112 146 184 84 276 84C340 84 388 112 410 160'
    'C350 150 300 156 262 180C206 216 196 270 204 330C212 396 190 460 170 520Z"/>'
    '<path fill="#2a0a5e" d="M288 236C318 250 346 246 366 232C352 268 340 296 338 344C312 322 294 282 288 236Z"/>'
    f'<path fill="{AMBER}" d="M408 160C446 168 468 200 462 262C450 242 432 238 403 252C390 222 392 188 408 160Z"/>'
    f'<circle cx="326" cy="204" r="42" fill="{AMBER}"/><circle cx="330" cy="204" r="29" fill="#2a0a5e"/>'
    f'<circle cx="341" cy="193" r="8" fill="{CREAM}"/>'
)
RIVER = (  # the dot is the same distance from both banks and the foot, and the ring is as wide as the space round it
    '<path fill="#dcebe7" d="M58 4C58 22 48.5 29 45.5 41C41.5 57 23.25 64 23.25 92H72.75C72.75 66 54 59 54 44'
    'C54 31 67 26 67 4Z"/><circle fill="#123f42" cx="47.48" cy="73.6" r="15.25"/>'
    f'<circle fill="{AMBER}" cx="47.48" cy="73.6" r="12"/>'
)
CONFETTI = (
    f'<circle cx="178" cy="182" r="80" fill="{AMBER}"/>'
    f'<rect x="-85" y="-31" width="170" height="62" rx="31" transform="translate(378 164) rotate(-64)" fill="{CREAM}"/>'
    f'<rect x="-56" y="-56" width="112" height="112" rx="20" transform="translate(330 338) rotate(16)" fill="{PINK}"/>'
    f'<rect x="-74" y="-31" width="148" height="62" rx="31" transform="translate(150 378) rotate(42)" fill="{CREAM}"/>'
)
FALLING = (  # more confetti for Rnd's banner, some of it running off the edges
    f'<rect x="-48" y="-18" width="96" height="36" rx="18" transform="translate(96 30) rotate(-30)" fill="{PINK}"/>'
    f'<rect x="-30" y="-30" width="60" height="60" rx="11" transform="translate(238 2) rotate(20)" fill="{CREAM}"/>'
    f'<rect x="-48" y="-18" width="96" height="36" rx="18" transform="translate(268 312) rotate(-24)" fill="{CREAM}"/>'
    f'<rect x="-28" y="-28" width="56" height="56" rx="10" transform="translate(84 262) rotate(-16)" fill="{PINK}"/>'
)
RUST = "#6b2d0c"
ROWS = (  # the circle in the background colour leaves a gap round the dot
    f'<rect x="82" y="100" width="310" height="76" rx="38" fill="{CREAM}"/>'
    '<rect x="82" y="218" width="310" height="76" rx="38" fill="#e08a5b"/>'
    f'<rect x="82" y="336" width="310" height="76" rx="38" fill="{CREAM}"/>'
    f'<circle cx="350" cy="256" r="117" fill="{RUST}"/><circle cx="350" cy="256" r="95" fill="{AMBER}"/>'
)
ROCKET = (  # built from the other logos: Wrap's chevron, Rnd's pink and strips, and the gap round Rqlite's dot
    '<g transform="translate(12 -8) rotate(45 256 256) translate(0 -2)" stroke-linecap="round" stroke-linejoin="round">'
    f'<path fill="none" stroke="{BLUE}" stroke-width="54" d="M132 166.4L256 92L380 166.4"/>'
    f'<path fill="{PINK}" stroke="{PINK}" stroke-width="20" d="M256 158.5L330 202.9V384H182V202.9Z"/>'
    f'<path fill="none" stroke="{CREAM}" stroke-width="46" d="M128 262L112 362M384 262L400 362"/>'
    f'<circle cx="256" cy="394" r="104" fill="#434220"/><circle cx="256" cy="394" r="84" fill="{AMBER}"/></g>'
)
# What the banners add to the marks, so that each runs off an edge, as Merlin's and Rivendell's art does
OUTER = (  # Wrap: a fainter pair round the first, as one type wraps another
    '<path fill="none" stroke="#1b4a78" stroke-width="35" stroke-linecap="round" stroke-linejoin="round" '
    'd="M227 -76L86 160L227 396M289 -76L430 160L289 396"/>'
)
LONG_ROWS = ROWS.replace('x="82"', 'x="-300"').replace('width="310"', 'width="692"')  # Rqlite: the table carries on
TRAIL = (  # Jeebs: faint streaks that fan out behind the rocket. The outer two are in line with its fins
    '<path fill="none" stroke="#66653a" stroke-width="44" stroke-linecap="round" '
    'd="M97.6 452L25.9 900M197.8 520L176.9 900M314.2 520L335.1 900M414.4 452L486.1 900"/>'
)
def pines(*trees):
    """Rivendell: faint trees on the banks, which make the river a valley. Each is the middle, foot and height."""
    return "".join(
        f'<path fill="#1f5a5c" stroke="#1f5a5c" stroke-width="{h * .07:.0f}" stroke-linejoin="round" '
        f'd="M{x} {y - h}L{x + h * .25:.0f} {y - h * .45:.0f}H{x - h * .25:.0f}Z'
        f'M{x} {y - h * .72:.0f}L{x + h * .34:.0f} {y}H{x - h * .34:.0f}Z"/>' for x, y, h in trees)


RIVER_IN_PREVIEW = f'<g transform="translate(-38 -29.1) scale(7.2728)">{RIVER}</g>'
PROJECTS = {
    # Merlin's logo files are drawn by hand, in its artwork, so there is no mark here
    "merlin": {
        "name": "Merlin", "tagline": "A small web framework for .NET", "label": "Merlin: a small web framework for .NET",
        "background": "#2a0a5e", "title": CREAM, "soft": "#b9a6e6",
        "art": f'<g transform="translate(70 -38) scale(.72)">{MERLIN}</g>', "preview": "translate(-134 128) scale(1.6)",
    },
    "wrap": {
        "name": "Wrap", "tagline": "Functional monads for .NET", "label": "Wrap: functional monads for .NET",
        "background": "#0b2a4a", "title": CREAM, "soft": "#a9c8e8",
        "mark": WRAP, "art": f'{OUTER}<g transform="translate(114 16) scale(.5625)">{WRAP}</g>',
        "preview": "translate(-61 96) scale(1.4)",
        "x": 457.3,  # a W starts closer to its edge than an M or R, so move it to line up
        "kern": {"Wr": -25, "ra": -5},
        "tails": {"p": -140},  # shortens the p, which would touch the tagline
    },
    # Rivendell's river shows the page behind it, so its logos differ for light and dark pages: see river_logos
    "rivendell": {
        "name": "Rivendell", "tagline": "Self-hosted DNS, published safely",
        "label": "Rivendell: self-hosted DNS, published safely",
        "background": "#123f42", "title": "#f4f8f6", "soft": "#a9cfc7",
        "art": f'{pines((28, 330, 110), (102, 332, 160), (398, 330, 88))}'
               f'<g transform="translate(84 -14.55) scale(3.6364)">{RIVER}</g>',
        "preview_art": pines((48, 652, 270), (566, 650, 176), (668, 650, 120)) + RIVER_IN_PREVIEW,
    },
    "rnd": {
        "name": "Rnd", "tagline": "Secure random values for .NET", "label": "Rnd: secure random values for .NET",
        "background": "#5a1136", "title": CREAM, "soft": "#f2b3c4",
        "mark": CONFETTI, "art": f'{FALLING}<g transform="translate(114 16) scale(.5625)">{CONFETTI}</g>',
        "preview": "translate(-212 0) scale(2)",
    },
    "rqlite": {
        "name": "Rqlite", "tagline": "Unofficial rqlite client for .NET",
        "label": "Rqlite: unofficial rqlite client for .NET",
        "background": RUST, "title": CREAM, "soft": "#f0bd9f",
        "mark": ROWS, "art": f'<g transform="translate(110 16) scale(.5625)">{LONG_ROWS}</g>',
        "preview": "translate(-164 48) scale(1.7)",
        "tails": {"q": -140},  # shortens the q, which would touch the tagline
    },
    "jeebs": {
        "name": "Jeebs", "tagline": "Rapid application development for .NET",
        "label": "Jeebs: rapid application development for .NET",
        "background": "#434220", "title": CREAM, "soft": "#d8d6ae",
        "mark": ROCKET, "art": f'<g transform="translate(90 -8) scale(.656)"><g transform="translate(12 -8) rotate(45 256 256) translate(0 -2)">{TRAIL}</g>'
               f'{ROCKET}</g>',
        "preview": "translate(-164 48) scale(1.7)",
        "x": 457.5,  # the J's hook begins before its edge
        "preview_tagline": 36,  # smaller, because it is too long to fit at 42
    },
}


class RaiseTail:
    """Passes a glyph on to another pen, with nothing lower than `lowest`."""

    def __init__(self, pen, lowest):
        self.pen, self.lowest = pen, lowest

    def __getattr__(self, name):
        draw = getattr(self.pen, name)
        return lambda *points: draw(*[(x, max(y, self.lowest)) for x, y in points])


def text(weight, words, x, y, size, track=0, kern={}, tails={}):
    """Turns words into the outline of their letters, so an SVG needs no font. Returns it and where it ends."""
    font = TTFont(Path(__file__).parent / "fonts" / f"Outfit-{weight}.ttf")
    glyphs, names = font.getGlyphSet(), font.getBestCmap()
    scale, path = size / font["head"].unitsPerEm, []
    for i, letter in enumerate(words):
        glyph = names[ord(letter)]
        svg = SVGPathPen(glyphs, ntos=lambda n: f"{n:.1f}".rstrip("0").rstrip("."))
        shape = DecomposingRecordingPen(glyphs)
        glyphs[glyph].draw(shape)
        shape.replay(RaiseTail(TransformPen(svg, (scale, 0, 0, -scale, x, y)), tails.get(letter, -9999)))
        path.append(svg.getCommands())
        x += (font["hmtx"][glyph][0] + track + kern.get(words[i:i + 2], 0)) * scale
    return "".join(path), x


def svg(width, height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="{label}">{body}</svg>\n')


def banner(p):
    title, _ = text("Bold", p["name"], p.get("x", 450), 182, 150, kern=p.get("kern", {}), tails=p.get("tails", {}))
    tagline, _ = text("Regular", p["tagline"], 456, 242, 40)
    return svg(1280, 320, p["label"],
               '<defs><clipPath id="b"><rect width="1280" height="320" rx="32"/></clipPath></defs>'
               f'<g clip-path="url(#b)"><rect width="1280" height="320" fill="{p["background"]}"/>{p["art"]}'
               f'<path fill="{p["title"]}" d="{title}"/><path fill="{p["soft"]}" d="{tagline}"/></g>')


def preview(p):
    art = p.get("preview_art") or f'<g transform="{p["preview"]}">{p["art"]}</g>'
    title, _ = text("Bold", p["name"], 570 + p.get("x", 450) - 450, 342, 150, kern=p.get("kern", {}), tails=p.get("tails", {}))
    tagline, _ = text("Regular", p["tagline"], 576, 404, p.get("preview_tagline", 42))
    return svg(1280, 640, p["label"],
               f'<rect width="1280" height="640" fill="{p["background"]}"/>{art}'
               f'<path fill="{p["title"]}" d="{title}"/><path fill="{p["soft"]}" d="{tagline}"/>')


def logos(p):
    tile = f'<rect width="512" height="512" rx="112" fill="{p["background"]}"/>{p["mark"]}'
    name, end = text("SemiBold", p["name"], 600, 392, 400, track=-8, kern=p.get("kern", {}))
    width = round(end) + 20
    return {
        "logo": svg(512, 512, p["name"], tile),
        "logo-name": svg(width, 512, p["name"], f'{tile}<path fill="{p["background"]}" d="{name}"/>'),
        "logo-name-dark": svg(width, 512, p["name"], f'{tile}<path fill="{CREAM}" d="{name}"/>'),
    }


def river_logos(p):
    """Rivendell's square mark and its logo with the name, in the four versions that it needs."""
    banks = ('<path d="M58 4C58 22 48.5 29 45.5 41C41.5 57 23.25 64 23.25 92A19.25 19.25 0 0 1 4 72.75V23.25'
             'A19.25 19.25 0 0 1 23.25 4Z"/><path d="M67 4C67 26 54 31 54 44C54 59 72.75 66 72.75 92'
             'A19.25 19.25 0 0 0 92 72.75V23.25A19.25 19.25 0 0 0 72.75 4Z"/>')
    name, end = text("SemiBold", p["name"], 600, 392, 400, track=-8)
    files = {}
    # only a light page needs the ring, which keeps the amber off a pale river
    for page, ink, dot, ring in (("light", "#123f42", AMBER, True), ("dark", "#dcebe7", AMBER, False),
                                 ("black", "#111111", "#111111", False), ("white", "#ffffff", "#ffffff", False)):
        gap = '<circle cx="47.48" cy="73.6" r="15.25"/>' if ring else ""
        mark = f'{banks}{gap}<circle fill="{dot}" cx="47.48" cy="73.6" r="12"/>'
        files[f"mark-{page}"] = svg(88, 88, p["name"], f'<g fill="{ink}" transform="translate(-4 -4)">{mark}</g>')
        files[f"logo-{page}"] = svg(round(end) + 20, 512, p["name"],
                                    f'<g fill="{ink}"><g transform="scale({512 / 88:.4f}) translate(-4 -4)">{mark}</g>'
                                    f'<path d="{name}"/></g>')
    return files


def main(project, folder):
    p, out = PROJECTS[project], Path(folder)
    out.mkdir(parents=True, exist_ok=True)

    def png(source, height, name):
        subprocess.run(["rsvg-convert", "-h", str(height), out / f"{source}.svg", "-o", out / f"{name}.png"], check=True)

    files = {"banner": banner(p), "preview": preview(p)} | (logos(p) if "mark" in p else {}) | (river_logos(p) if project == "rivendell" else {})
    for name, content in files.items():
        (out / f"{name}.svg").write_text(content, encoding="utf-8", newline="\n")
    png("banner", 320, "banner")
    png("preview", 640, "preview")
    if "mark" not in p:
        return
    for name, height in {"logo": 540, "logo@2x": 1080, "logo-64x64": 64, "logo-32x32": 32}.items():
        png("logo", height, name)
    for name in ("logo-name", "logo-name-dark"):
        png(name, 447, name)
        png(name, 894, f"{name}@2x")
    for name in ("logo", "logo@2x", "logo-name", "logo-name@2x"):
        subprocess.run(["convert", out / f"{name}.png", "-background", "white", "-flatten", "-quality", "92",
                        out / f"{name}.jpg"], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in PROJECTS:
        sys.exit(f"{__doc__}\nProjects: {', '.join(PROJECTS)}")
    main(*sys.argv[1:])
