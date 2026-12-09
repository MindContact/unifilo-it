#!/usr/bin/env python3
"""Build the landing pages from page.html and texts.json.

Usage: python3 build.py

Writes site/index.html (Italian) and site/en/index.html
(English). Both are generated: edit page.html or texts.json and run this
again, never the output. Needs only the Python standard library.
"""

import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
SITE = HERE / "site"

# Line icons of the feature cards, drawn on a 24x24 grid.
ICONS = {
    "text": "M4 6h16M4 12h10M8 18h12",
    "tree": "M12 3v6M5 21v-6h14v6M12 9v6",
    "alert": "M12 4 3 20h18zM12 10v5M12 17.5v.5",
    "help": "M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17v.5M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18",
    "theme": "M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9",
    "file": "M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5",
    "send": "M4 12 20 4l-5 16-3.5-6.5zM11.5 13.5 20 4",
    "folder": "M3 7h6l2 2h10v10H3zM3 11h18",
}

# The pictures of the "what you get" list, in the order of `outputs` in texts.json.
# The drawings come from the app as SVG, the rest from scripts/shots.py.
OUTPUT_IMAGES = [
    "schema-{lang}.svg",
    "front-{lang}.svg",
    "shot-materials-{lang}.png",
    "shot-circuits-{lang}.png",
    "shot-pdf-{lang}.png",
    "shot-labels-{lang}.png",
]


def image_size(path: Path) -> tuple[int, int]:
    """Width and height of an SVG or PNG, read from the file: the page reserves the room before it loads."""
    if path.suffix == ".png":
        header = path.read_bytes()[16:24]
        return int.from_bytes(header[:4], "big"), int.from_bytes(header[4:], "big")
    size = re.search(r'<svg[^>]*\swidth="([\d.]+)"[^>]*\sheight="([\d.]+)"', path.read_text(encoding="utf-8"))
    return round(float(size.group(1))), round(float(size.group(2)))


def image_tag(name: str, base: str, index: int) -> str:
    width, height = image_size(SITE / "assets" / name)
    # Only the first is shown at the start: the page script swaps them.
    hidden = "" if index == 0 else " hidden"
    return f'<img data-output-image="{index}" src="{base}assets/{name}" width="{width}" height="{height}" alt="" loading="lazy"{hidden}>'


KEYWORDS = "quadro|panel|guide|rails"
TYPES = "sezionatore|sez|switch|isolator|magnetotermico|mt|mcb|differenziale|diff|rccb|rcd|mtd|rcbo|scaricatore|spd|modulo|module"
TOKEN = re.compile(r'(#.*$)|("[^"]*")|(->)|(\S+)')


def highlight(code: str) -> str:
    """Colour the sample the way the editor does: by position in the line."""
    out = []
    for line in code.split("\n"):
        index = 0
        parts = []
        last = 0
        for m in TOKEN.finditer(line):
            parts.append(html.escape(line[last : m.start()]))
            last = m.end()
            text = html.escape(m.group(0))
            if m.group(1):
                parts.append(f'<span class="c">{text}</span>')
            elif m.group(2):
                parts.append(f'<span class="s">{text}</span>')
            elif m.group(3):
                parts.append(f'<span class="c">{text}</span>')
            else:
                if index == 0:
                    css = "k" if re.fullmatch(KEYWORDS, m.group(0)) else "t"
                elif index == 1 and re.fullmatch(TYPES, m.group(0)):
                    css = "k"
                else:
                    css = "n" if re.search(r"\d", m.group(0)) else ""
                parts.append(f'<span class="{css}">{text}</span>' if css else text)
                index += 1
        out.append("".join(parts))
    return "\n".join(out)


def render(template: str, lang: str, texts: dict) -> str:
    values = {k: v for k, v in texts.items() if isinstance(v, str)}
    values["name"] = "Unifilo"
    values["lang"] = lang
    values["base"] = "" if lang == "it" else "../"
    values["lang_switch"] = (
        '<strong>IT</strong><a href="en/" hreflang="en" lang="en">EN</a>'
        if lang == "it"
        else '<a href="../" hreflang="it" lang="it">IT</a><strong>EN</strong>'
    )
    values["code"] = highlight(texts["code"])
    # The headline is the first claim; the page script rotates the others in.
    values["h1"] = texts["claims"][0]
    values["claims"] = html.escape(json.dumps(texts["claims"], ensure_ascii=False))
    for key in ("eyebrow", "description", "demo_alt"):
        values[key] = html.escape(texts[key])
    values["steps"] = "\n".join(
        f"          <li><b>{i}</b><h3>{title}</h3><p>{text}</p></li>"
        for i, (title, text) in enumerate(texts["steps"], 1)
    )
    # Each document of the list with its picture: real output of the app for the sample text.
    images = [image_tag(name.format(lang=lang), values["base"], index) for index, name in enumerate(OUTPUT_IMAGES)]
    values["outputs"] = "\n".join(
        f'          <li><button type="button" data-output="{index}" aria-pressed="{"true" if index == 0 else "false"}">'
        f"<h3>{title}</h3><p>{text}</p></button></li>"
        for index, (title, text) in enumerate(texts["outputs"])
    )
    values["output_images"] = "\n".join(f"              {image}" for image in images)
    values["output_title"] = html.escape(texts["outputs"][0][0])
    # A group of features: an icon, a verb, and what it means in a few lines.
    values["groups"] = "\n".join(
        f'          <li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[icon]}"/></svg>'
        f"<h3>{title}</h3><ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul></li>"
        for icon, title, items in texts["groups"]
    )

    def fill(match: re.Match) -> str:
        return values[match.group(1)]  # A missing text must stop the build.

    return re.sub(r"\{\{(\w+)\}\}", fill, template)


def main() -> None:
    template = (HERE / "page.html").read_text(encoding="utf-8")
    texts = json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    for lang, target in (("it", SITE / "index.html"), ("en", SITE / "en" / "index.html")):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(template, lang, texts[lang]), encoding="utf-8")
        print(f"wrote {target.relative_to(HERE)}")


if __name__ == "__main__":
    main()
