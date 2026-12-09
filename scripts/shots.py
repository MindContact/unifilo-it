#!/usr/bin/env python3
"""Make the images of the "what you get" section from real output of the app.

Usage: UNIFILO_EMAIL=… UNIFILO_PASSWORD=… scripts/shots.py [-n] [-h]

  -n  dry run: asks the app and says what it would write, writes nothing
  -h  show this help

For each language the sample text of texts.json (`code`) is sent to a running
Unifilo API, signed in as a development account, and four images are written
to site/assets/:

  shot-pdf-<lang>.png        first sheet of the document to print, with the title block
  shot-materials-<lang>.png  bill of materials, bill of costs, cable
  shot-circuits-<lang>.png   circuit table
  shot-labels-<lang>.png     label strips

The drawings (schema-<lang>.svg, front-<lang>.svg) are exported too.

The account's workspace is given example firm data and example articles, a
diagram is saved for the time of the run and deleted at the end: use an
account made for this, never a real one.

Configuration, from the environment:
  UNIFILO_API       address of the API (default http://localhost:4312)
  UNIFILO_EMAIL     the development account
  UNIFILO_PASSWORD  its password
  CHROME            the browser that takes the pictures (default google-chrome-stable)

Needs Python 3 with Pillow and a Chrome that runs headless.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent.parent
ASSETS = HERE / "site" / "assets"
API = os.environ.get("UNIFILO_API", "http://localhost:4312").rstrip("/")
CHROME = os.environ.get("CHROME", "google-chrome-stable")
# An A4 landscape sheet less its margins, at 96 px per inch: what the app's print page uses.
SHEET_PX = (1047, 718)
# Pixels of image per pixel of page: sharp on dense screens without heavy files.
SCALE = 1.5

FIRM = {
    "it": {"name": "La tua impresa", "taxId": "P.IVA 00000000000", "address": "Via Esempio 1 · 00100 Città", "phone": "000 0000000", "email": "", "website": ""},
    "en": {"name": "Your firm", "taxId": "VAT 00000000000", "address": "1 Example Street · Town", "phone": "000 0000000", "email": "", "website": ""},
}
PROJECT = {
    "it": {"name": "Quadro generale", "customer": "Committente d’esempio", "site": "Via del Cantiere 3"},
    "en": {"name": "Main board", "customer": "Example customer", "site": "3 Site Road"},
}
# Example articles: which device of the sample text each one is, by what is written on its line.
ARTICLES = [
    (r"\b2P C32\b", "ES-MT32", {"it": "Magnetotermico 2P C32", "en": "Circuit breaker 2P C32"}, 2, 24.90),
    (r"\b2P 40A\b", "ES-DF40", {"it": "Differenziale 2P 40A 30mA A", "en": "RCCB 2P 40A 30mA A"}, 2, 48.00),
    (r"\b2P 25A\b", "ES-DF25", {"it": "Differenziale 2P 25A 30mA F", "en": "RCCB 2P 25A 30mA F"}, 2, 79.00),
    (r"1P\+N C10 30mA", "ES-MTD10", {"it": "Magnetotermico differenziale C10 30mA", "en": "RCBO C10 30mA"}, 2, 61.90),
    (r"1P\+N C16\b", "ES-MT16", {"it": "Magnetotermico 1P+N C16", "en": "Circuit breaker 1P+N C16"}, 2, 12.50),
    (r"1P\+N C10\b", "ES-MT10", {"it": "Magnetotermico 1P+N C10", "en": "Circuit breaker 1P+N C10"}, 2, 12.50),
]


def call(method: str, path: str, token: str | None = None, body: dict | None = None):
    request = urllib.request.Request(
        f"{API}{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"content-type": "application/json", **({"authorization": f"Bearer {token}"} if token else {})},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        return json.loads(raw) if raw and response.headers.get_content_type() == "application/json" else raw.decode()


def with_articles(code: str) -> str:
    """The sample text with an article on every device line an example article matches."""
    lines = []
    for line in code.split("\n"):
        if not line.strip().startswith("#"):
            for pattern, article, *_ in ARTICLES:
                match = re.search(pattern, line)
                if match:
                    line = f"{line[: match.end()]} art:{article}{line[match.end():]}"
                    break
        lines.append(line)
    return "\n".join(lines)


def shoot(html: str, target: Path, size: tuple[int, int], trim: bool) -> None:
    """A picture of a page of HTML; with `trim`, cut to what is drawn plus a little air."""
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        shot = Path(tmp) / "shot.png"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--force-device-scale-factor={SCALE}",
             f"--window-size={size[0]},{size[1]}", f"--screenshot={shot}", page.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        image = Image.open(shot).convert("RGB")
        if trim:
            box = ImageChops.difference(image, Image.new("RGB", image.size, "#ffffff")).getbbox()
            if box:
                pad = round(12 * SCALE)
                image = image.crop((0, 0, image.width, min(image.height, box[3] + pad)))
        image.save(target, optimize=True)


def fragment(css: str, body: str, lang: str) -> str:
    """Part of one of the app's printable pages on a clean white sheet."""
    clean = ".bar { display: none !important; } html { background: #fff !important; } .sheet { margin: 0 !important; box-shadow: none !important; }"
    return f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>{css}{clean}</style></head><body>{body}</body></html>'


def main() -> None:
    if "-h" in sys.argv[1:]:
        print(__doc__.strip())
        return
    dry = "-n" in sys.argv[1:]
    email, password = os.environ.get("UNIFILO_EMAIL"), os.environ.get("UNIFILO_PASSWORD")
    if not email or not password:
        sys.exit("UNIFILO_EMAIL and UNIFILO_PASSWORD are needed: see -h.")
    texts = json.loads((HERE / "texts.json").read_text(encoding="utf-8"))
    token = call("POST", "/auth/login", body={"email": email, "password": password})["access_token"]

    for lang in ("it", "en"):
        source = with_articles(texts[lang]["code"])
        call("PUT", "/company", token, FIRM[lang])
        rows = "\n".join(f"{code};{'Esempio' if lang == 'it' else 'Example'};{names[lang]};{modules};{price}" for _, code, names, modules, price in ARTICLES)
        call("POST", "/catalog/import", token, {"text": rows})
        project = call("POST", "/projects", token, {**PROJECT[lang], "source": source})
        try:
            printed = call("POST", "/panel/print", token, {"source": source, "lang": lang, "projectId": project["id"]})["html"]
            labels = call("POST", "/panel/labels", token, {"source": source, "lang": lang})["html"]
            drawings = {view: call("POST", "/panel/export", token, {"source": texts[lang]["code"], "lang": lang, "view": view}) for view in ("diagram", "front")}
        finally:
            call("DELETE", f"/projects/{project['id']}", token)
            call("DELETE", f"/projects/{project['id']}/forever", token)

        css = re.search(r"<style>(.*?)</style>", printed, re.S).group(1)
        sheets = re.findall(r'<section class="sheet.*?</section>', printed, re.S)
        tables = re.findall(r'<table class="list">.*?</table>(?:<p class="note">.*?</p>)?', sheets[2], re.S)
        wide = f'<div style="width:{SHEET_PX[0]}px;padding:16px 16px 0">'
        shots = {
            "pdf": (fragment(css, sheets[0], lang), SHEET_PX, False),
            # Devices, costs and cable; the circuit table has its own picture.
            "materials": (fragment(css, f"{wide}{''.join(tables[:-1])}</div>", lang), (SHEET_PX[0] + 32, 1400), True),
            "circuits": (fragment(css, f"{wide}{tables[-1]}</div>", lang), (SHEET_PX[0] + 32, 1400), True),
            "labels": (re.sub(r"</style>", ".bar { display: none !important; } html { background: #fff !important; } .sheet { margin: 0 !important; box-shadow: none !important; }</style>", labels, count=1), (SHEET_PX[0] + 48, 1000), True),
        }
        for name, (html, size, trim) in shots.items():
            target = ASSETS / f"shot-{name}-{lang}.png"
            print(("would write " if dry else "wrote ") + str(target.relative_to(HERE)))
            if not dry:
                shoot(html, target, size, trim)
        for view, svg in drawings.items():
            target = ASSETS / f"{'schema' if view == 'diagram' else 'front'}-{lang}.svg"
            print(("would write " if dry else "wrote ") + str(target.relative_to(HERE)))
            if not dry:
                target.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
